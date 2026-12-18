from __future__ import annotations
import json, re, zipfile, hashlib, hmac
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func, or_, desc, cast, String, case
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import current_user, require_roles, verify_password, issue_session, hash_password
from app.core.config import settings
from app.models import User, Item, ItemCorrection, ITEM_DBFTP_FIELDS, Folder, FolderItem, Plate, PlateItemLink, MovementBatch, Movement, ItemMovementEvent, Defect, PlateVersion, AuditLog, SequenceCounter, ImportBatch, ImportIssue, SourceRecord, TechnicalReference, UserPreference
from app.models.preferences import LEGACY_THEME_ALIASES
from app.schemas.base import LoginIn, FolderCreate, FolderPatch, ItemCorrectionPatch, PlatePatch, LinkPlateIn, MovementIn, ItemMovementIn, DamageIn, ReplacePlateIn, UserCreate, UserUpdate, SequenceAdjustIn, PreferencesIn
from app.services.audit import write_audit
from app.services.inventory import folder_payload, folder_payloads, plate_payload, plate_payloads, get_item_or_404, next_version_code, resolve_folder_item_group
from app.services.dbftp import import_dbftp, import_cliches_sequence, build_dbftp_copy, preview_dbftp_import
from app.services.identity import pair_code_for, code_side, normalize_code, is_product_code

api = APIRouter(prefix="/api")
admin = require_roles("admin")
operator = require_roles("operator")


def _item_code_search_variants(value: str) -> list[str]:
    """Return raw and normalized forms so searches work with/without dots."""
    raw = str(value or "").strip().upper()
    normalized = normalize_code(raw) or raw
    return list(dict.fromkeys(x for x in (raw, normalized) if x))

def _item_identity_match(value: str):
    patterns = [f"%{variant}%" for variant in _item_code_search_variants(value)]
    return or_(*(
        field.ilike(pattern)
        for field in (Item.code, Item.cut_code, Item.print_code, Item.previous_code, Item.project_code)
        for pattern in patterns
    ))


def _is_operational_code(code: str) -> bool:
    """Compatibility marker for the common 37 prefix, not the item's identity."""
    return is_product_code(code)


def _item_code_match_order(value: str):
    normalized = normalize_code(value) or str(value or "").strip().upper()
    return case(
        (Item.code == normalized, 0),
        (Item.cut_code == normalized, 1),
        else_=2,
    )

def _item_override_payload(db: Session, item_id: int) -> list[dict]:
    return [
        {
            "field": row.field_name,
            "source_value": row.source_value,
            "override_value": row.override_value,
            "reason": row.reason,
            "source_tracked": row.field_name in ITEM_DBFTP_FIELDS,
        }
        for row in db.scalars(
            select(ItemCorrection).where(ItemCorrection.item_id == item_id).order_by(ItemCorrection.field_name)
        ).all()
    ]

def _item_machine_location(db: Session, item_id: int) -> str | None:
    return _item_machine_locations(db, [item_id]).get(item_id)

def _item_machine_locations(db: Session, item_ids: list[int]) -> dict[int, str]:
    if not item_ids:
        return {}
    rows = db.execute(
        select(ItemCorrection.item_id, ItemCorrection.override_value).where(
            ItemCorrection.item_id.in_(item_ids),
            ItemCorrection.field_name == "machine_location",
        )
    ).all()
    return {item_id: value for item_id, value in rows}

def _positive_integer(value) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation:
        return None
    if not number.is_finite() or number <= 0 or number != number.to_integral_value():
        return None
    return int(number)

def _reserved_folder_sequences(db: Session) -> set[int]:
    """Read sequence reservations from folders and immutable DBFTP/audit history."""
    reserved = set(db.scalars(select(Folder.sequence_number)).all())
    address_rows = db.scalars(
        select(SourceRecord.raw_json).where(SourceRecord.source_sheet == "ENDEREÇO")
    ).all()
    for raw_json in address_rows:
        try:
            cells = json.loads(raw_json)
        except json.JSONDecodeError as exc:
            raise RuntimeError("Registro histórico ENDEREÇO contém JSON inválido; sequência não será alocada.") from exc
        if not isinstance(cells, list):
            raise RuntimeError("Registro histórico ENDEREÇO possui formato inválido; sequência não será alocada.")
        for cell in cells:
            if not isinstance(cell, dict):
                continue
            header = re.sub(r"\s+", " ", str(cell.get("header") or "")).strip().upper()
            if header == "SEQ.":
                number = _positive_integer(cell.get("value"))
                if number is not None:
                    reserved.add(number)

    creation_audits = db.scalars(
        select(AuditLog.details_json).where(AuditLog.action == "create_folder")
    ).all()
    for details_json in creation_audits:
        try:
            details = json.loads(details_json or "{}")
        except json.JSONDecodeError as exc:
            raise RuntimeError("Auditoria de pasta contém JSON inválido; sequência não será alocada.") from exc
        if not isinstance(details, dict):
            raise RuntimeError("Auditoria de pasta possui formato inválido; sequência não será alocada.")
        number = _positive_integer(details.get("sequence"))
        if number is not None:
            reserved.add(number)
    return reserved

def _next_available_folder_sequence(db: Session, start: int) -> int:
    candidate = max(1, start)
    reserved = _reserved_folder_sequences(db)
    while candidate in reserved:
        candidate += 1
    return candidate

def _latest_item_movement_states(db: Session, item_ids: list[int]) -> dict[int, str]:
    if not item_ids:
        return {}
    latest = (
        select(
            ItemMovementEvent.item_id.label("item_id"),
            func.max(ItemMovementEvent.id).label("event_id"),
        )
        .where(ItemMovementEvent.item_id.in_(item_ids))
        .group_by(ItemMovementEvent.item_id)
        .subquery()
    )
    rows = db.execute(
        select(ItemMovementEvent.item_id, ItemMovementEvent.new_state)
        .join(latest, latest.c.event_id == ItemMovementEvent.id)
    ).all()
    return {item_id: state for item_id, state in rows}


def _display_item_code(value: str) -> str:
    code = str(value or "").upper()
    if re.fullmatch(r"\d{6}A?", code):
        return f"{code[:2]}.{code[2:5]}.{code[5:6]}{code[6:]}"
    return code


def _lock_sequence_counter(db: Session, name: str, *, with_created: bool = False):
    dialect = db.get_bind().dialect.name
    values = {"name": name, "next_value": 1}
    created = False
    if dialect == "sqlite":
        from sqlalchemy.dialects.sqlite import insert
    elif dialect == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        counter = db.scalar(select(SequenceCounter).where(SequenceCounter.name == name).with_for_update()
                             .execution_options(populate_existing=True))
        if counter is None:
            counter = SequenceCounter(**values)
            db.add(counter)
            db.flush()
            created = True
        return (counter, created) if with_created else counter

    result = db.execute(insert(SequenceCounter).values(**values).on_conflict_do_nothing(
        index_elements=[SequenceCounter.name]
    ))
    created = result.rowcount == 1
    counter = db.scalar(select(SequenceCounter).where(SequenceCounter.name == name).with_for_update()
                         .execution_options(populate_existing=True))
    if counter is None:
        raise RuntimeError(f"Não foi possível bloquear o contador de sequência {name}.")
    return (counter, created) if with_created else counter


def _reserve_next_plate_sequence_number(db: Session) -> tuple[int, int]:
    if db.scalar(select(SequenceCounter.id).where(SequenceCounter.name == "plate")) is None:
        raise HTTPException(409, "Importe primeiro a sequência da planilha Cliches.xlsx.")
    counter = _lock_sequence_counter(db, "plate")
    reserved = counter.next_value
    counter.next_value += 1
    return reserved, counter.next_value


def _csrf_cookie(request: Request):
    return request.cookies.get("ccn_csrf")

def _user_safe(user):
    return {"id": user.id, "username": user.username, "full_name": user.full_name, "role": user.role, "active": user.active}

def _preferences_payload(pref: UserPreference | None) -> dict:
    """Serializa preferências visuais, devolvendo defaults quando não há linha salva."""
    if pref is None:
        return {
            "theme": UserPreference.theme.default.arg,
            "animation_intensity": UserPreference.animation_intensity.default.arg,
            "glass_effects": UserPreference.glass_effects.default.arg,
            "accent_color": UserPreference.accent_color.default.arg,
            "primary_color": UserPreference.primary_color.default.arg,
            "density": UserPreference.density.default.arg,
            "visual_intensity": UserPreference.visual_intensity.default.arg,
            "gradients": UserPreference.gradients.default.arg,
            "motion_flair": UserPreference.motion_flair.default.arg,
            "background_effects": UserPreference.background_effects.default.arg,
            "updated_at": None,
        }
    return {
        "theme": LEGACY_THEME_ALIASES.get(pref.theme, pref.theme),
        "animation_intensity": pref.animation_intensity,
        "glass_effects": bool(pref.glass_effects),
        "accent_color": pref.accent_color,
        "primary_color": pref.primary_color,
        "density": pref.density,
        "visual_intensity": pref.visual_intensity,
        "gradients": bool(pref.gradients),
        "motion_flair": bool(pref.motion_flair),
        "background_effects": bool(pref.background_effects),
        "updated_at": _iso_utc(pref.updated_at),
    }

def _iso_utc(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()

@api.get("/csrf")
def csrf(request: Request):
    from fastapi.responses import JSONResponse
    import secrets
    value = request.cookies.get("ccn_csrf") or secrets.token_urlsafe(24)
    response = JSONResponse({"csrf": value})
    if not request.cookies.get("ccn_csrf"):
        response.set_cookie("ccn_csrf", value, httponly=False, secure=settings.cookie_secure, samesite="lax", max_age=settings.session_max_age_hours*3600, path="/")
    return response

@api.post("/auth/login")
def login(payload: LoginIn, request: Request, db: Session = Depends(get_db)):
    username = payload.username.strip().lower()
    user = db.scalar(select(User).where(func.lower(User.username) == username))
    if not user or not user.active or not verify_password(payload.password, user.password_hash):
        # Generic failure avoids username enumeration.
        raise HTTPException(401, "Usuário ou senha inválidos.")
    user.last_login_at = datetime.now(timezone.utc)
    write_audit(db, user=user, action="login", entity_type="user", entity_id=user.id, request=request)
    db.commit()
    from fastapi.responses import JSONResponse
    import secrets
    preferences = _preferences_payload(db.get(UserPreference, user.id))
    csrf_token = secrets.token_urlsafe(24)
    response = JSONResponse({"user": _user_safe(user), "preferences": preferences})
    response.set_cookie("ccn_session", issue_session(user), httponly=True, secure=settings.cookie_secure, samesite="lax", max_age=settings.session_max_age_hours*3600, path="/")
    response.set_cookie("ccn_csrf", csrf_token, httponly=False, secure=settings.cookie_secure, samesite="lax", max_age=settings.session_max_age_hours*3600, path="/")
    return response

@api.post("/auth/logout")
def logout(request: Request, user: User = Depends(current_user)):
    from fastapi.responses import JSONResponse
    response = JSONResponse({"ok": True})
    response.delete_cookie("ccn_session", path="/")
    response.delete_cookie("ccn_csrf", path="/")
    return response

@api.get("/auth/me")
def me(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return {"user": _user_safe(user), "preferences": _preferences_payload(db.get(UserPreference, user.id))}

@api.get("/me/preferences")
def get_preferences(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return _preferences_payload(db.get(UserPreference, user.id))

@api.put("/me/preferences")
def save_preferences(payload: PreferencesIn, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Persiste apenas as preferências do próprio usuário autenticado.

    O endpoint não aceita identificador de usuário: a origem é sempre a sessão,
    o que impede alterar preferências de terceiros. A validação Pydantic
    (`extra="forbid"`, temas/estados enumerados e cor hexadecimal) garante que
    nenhum CSS arbitrário seja armazenado.
    """
    pref = db.get(UserPreference, user.id)
    if pref is None:
        pref = UserPreference(user_id=user.id)
        db.add(pref)
    pref.theme = payload.theme
    pref.animation_intensity = payload.animation_intensity
    pref.glass_effects = payload.glass_effects
    pref.accent_color = payload.accent_color
    pref.primary_color = payload.primary_color
    pref.density = payload.density
    pref.visual_intensity = payload.visual_intensity
    pref.gradients = payload.gradients
    pref.motion_flair = payload.motion_flair
    pref.background_effects = payload.background_effects
    pref.updated_at = datetime.now(timezone.utc)
    write_audit(db, user=user, action="update_preferences", entity_type="user", entity_id=user.id, details={
        "theme": pref.theme,
        "animation_intensity": pref.animation_intensity,
        "glass_effects": pref.glass_effects,
        "accent_color": pref.accent_color,
        "primary_color": pref.primary_color,
        "density": pref.density,
        "visual_intensity": pref.visual_intensity,
        "gradients": pref.gradients,
        "motion_flair": pref.motion_flair,
        "background_effects": pref.background_effects,
    }, request=request)
    db.commit()
    db.refresh(pref)
    return _preferences_payload(pref)

@api.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)):
    active_items = db.scalar(select(func.count(Item.id)).where(Item.active.is_(True))) or 0
    distinct_cobols = db.scalar(select(func.count(func.distinct(Item.cut_code))).where(
        Item.active.is_(True), Item.cut_code.is_not(None), func.trim(Item.cut_code) != ""
    )) or 0
    total_plates = db.scalar(select(func.count(Plate.id)).where(Plate.active.is_(True))) or 0
    available = db.scalar(select(func.count(Plate.id)).where(Plate.active.is_(True), Plate.availability == "available")) or 0
    damaged = db.scalar(select(func.count(Plate.id)).where(Plate.availability == "damaged")) or 0
    in_folder = db.scalar(select(func.count(Plate.id)).where(Plate.active.is_(True), Plate.custody == "in_folder")) or 0
    with_clicheria = db.scalar(select(func.count(Plate.id)).where(Plate.active.is_(True), Plate.custody == "with_clicheria")) or 0
    folder_count = db.scalar(select(func.count(Folder.id)).where(Folder.active.is_(True))) or 0
    open_defects = db.scalar(select(func.count(Defect.id)).where(Defect.status == "open")) or 0
    review_plates = db.scalar(select(func.count(Plate.id)).where(Plate.review_required.is_(True), Plate.active.is_(True))) or 0
    unverified_plates = db.scalar(select(func.count(Plate.id)).where(Plate.physical_verified.is_(False), Plate.active.is_(True))) or 0
    recent = db.execute(
        select(Movement, Plate, User.full_name, MovementBatch.op_number)
        .join(Plate, Plate.id == Movement.plate_id)
        .join(MovementBatch, MovementBatch.id == Movement.batch_id)
        .outerjoin(User, User.id == Movement.user_id)
        .order_by(desc(Movement.created_at))
        .limit(8)
    ).all()
    latest_item_events = (
        select(
            ItemMovementEvent.item_id.label("item_id"),
            func.max(ItemMovementEvent.id).label("event_id"),
        )
        .join(Item, Item.id == ItemMovementEvent.item_id)
        .where(Item.active.is_(True))
        .group_by(ItemMovementEvent.item_id)
        .subquery()
    )
    item_states = db.execute(
        select(ItemMovementEvent.new_state, func.count())
        .join(latest_item_events, latest_item_events.c.event_id == ItemMovementEvent.id)
        .group_by(ItemMovementEvent.new_state)
    ).all()
    recent_item_events = db.execute(
        select(ItemMovementEvent, Item.code, User.full_name)
        .join(Item, Item.id == ItemMovementEvent.item_id)
        .join(User, User.id == ItemMovementEvent.user_id)
        .where(Item.active.is_(True))
        .order_by(desc(ItemMovementEvent.created_at), desc(ItemMovementEvent.id))
        .limit(8)
    ).all()
    return {
        "totals": {"items": active_items, "cobols": distinct_cobols,
                   "plates": total_plates, "available": available, "damaged": damaged, "in_folder": in_folder,
                   "with_clicheria": with_clicheria, "folders": folder_count, "open_defects": open_defects,
                   "review_plates": review_plates, "unverified_plates": unverified_plates,
                   "item_states": {state: count for state, count in item_states}},
        "recent_movements": [{"id": m.id, "plate_code": p.plate_code, "action": m.to_custody, "event_type": m.event_type, "from": m.from_custody, "to": m.to_custody, "op_number": op_number, "created_at": _iso_utc(m.created_at), "actor": actor_name or "—"} for m, p, actor_name, op_number in recent],
        "recent_item_movements": [{
            "id": event.id,
            "item_code": item_code,
            "new_state": event.new_state,
            "folder_address": event.folder_address_snapshot,
            "op_number": event.op_number,
            "created_at": _iso_utc(event.created_at),
            "actor": actor_name,
        } for event, item_code, actor_name in recent_item_events],
        "role": user.role,
    }

@api.get("/items")
def list_items(q: str = "", limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db), user: User = Depends(current_user)):
    stmt = select(Item)
    if q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(_item_identity_match(q), Item.gar.ilike(term), Item.description.ilike(term)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    order = [_item_code_match_order(q)] if q.strip() else []
    rows = db.scalars(stmt.order_by(*order, Item.code).offset(offset).limit(limit)).all()
    states = _latest_item_movement_states(db, [item.id for item in rows])
    item_ids = [item.id for item in rows]
    folders_by_item = {}
    for item_id, folder in db.execute(
        select(FolderItem.item_id, Folder)
        .join(Folder, Folder.id == FolderItem.folder_id)
        .where(FolderItem.item_id.in_(item_ids), Folder.active.is_(True))
        .order_by(Folder.id.desc())
    ).all() if item_ids else []:
        folders_by_item.setdefault(item_id, folder)
    machine_by_item = _item_machine_locations(db, item_ids)
    locations = {}
    for item in rows:
        folder = folders_by_item.get(item.id)
        machine = machine_by_item.get(item.id)
        locations[item.id] = item.external_location or (
            f"PP Print · {machine} · {folder.address}" if machine and folder
            else f"PP Print · {machine}" if machine
            else folder.address if folder else "Sem localização cadastrada"
        )
    items = [{"id": i.id, "code": i.code, "cut_code": i.cut_code, "gar": i.gar,
            "print_code": i.print_code, "previous_code": i.previous_code, "project_code": i.project_code,
            "item_type": i.item_type, "description": i.description, "client": i.client, "supplier": i.supplier,
            "source_status": i.source_status, "source_situation": i.source_situation,
            "source_conflict": i.source_conflict, "side": i.side, "external_location": i.external_location,
            "machine_location": machine_by_item.get(i.id),
            "display_location": locations[i.id],
            "current_state": states.get(i.id),
            "item_code": i.code,
            "is_item_code": True,
            "is_product_code": _is_operational_code(i.code),
            "product_code": i.code if _is_operational_code(i.code) else None,
            "is_operational_code": _is_operational_code(i.code),
            "operational_code": i.code if _is_operational_code(i.code) else None} for i in rows]
    return {"total": total, "items": items}


@api.get("/catalog/lookup")
def catalog_lookup(q: str = Query("", min_length=0), limit: int = Query(100, ge=1, le=300),
                   offset: int = Query(0, ge=0), db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Consulta o DBFTP junto da localização cadastrada no Clichê Control."""
    stmt = select(Item, Folder).outerjoin(FolderItem, FolderItem.item_id == Item.id).outerjoin(
        Folder, Folder.id == FolderItem.folder_id
    )
    term = q.strip()
    if term:
        pat = f"%{term}%"
        stmt = stmt.where(or_(
            _item_identity_match(term), Item.description.ilike(pat),
            Item.gar.ilike(pat), Folder.cabinet.ilike(pat), Folder.drawer.ilike(pat),
            cast(Folder.sequence_number, String).ilike(pat),
        ))
    total_stmt = select(func.count(func.distinct(Item.id))).select_from(Item).outerjoin(
        FolderItem, FolderItem.item_id == Item.id
    ).outerjoin(Folder, Folder.id == FolderItem.folder_id)
    if term:
        pat = f"%{term}%"
        total_stmt = total_stmt.where(or_(
            _item_identity_match(term), Item.description.ilike(pat),
            Item.gar.ilike(pat), Folder.cabinet.ilike(pat), Folder.drawer.ilike(pat),
            cast(Folder.sequence_number, String).ilike(pat),
        ))
    total = db.scalar(total_stmt) or 0
    order = [_item_code_match_order(term)] if term else []
    rows = db.execute(stmt.order_by(*order, Item.code).offset(offset).limit(limit)).all()
    states = _latest_item_movement_states(db, list({item.id for item, _ in rows}))
    machine_by_item = _item_machine_locations(db, list({item.id for item, _ in rows}))
    result = []
    for item, folder in rows:
        local_address = folder.address if folder and folder.active else None
        machine_location = machine_by_item.get(item.id)
        internal_location = (
            f"PP Print · {machine_location} · {local_address}" if machine_location and local_address
            else f"PP Print · {machine_location}" if machine_location
            else local_address
        )
        shown_location = item.external_location or internal_location or "Sem localização cadastrada"
        result.append({
            "id": item.id, "code": item.code, "display_code": _display_item_code(item.code), "description": item.description,
            "cut_code": item.cut_code, "client": item.client, "supplier": item.supplier,
            "gar": item.gar, "print_code": item.print_code, "previous_code": item.previous_code,
            "project_code": item.project_code, "item_type": item.item_type,
            "side": item.side, "source_conflict": item.source_conflict,
            "source_review_note": item.source_review_note,
            "external_location": item.external_location,
            "machine_location": machine_location,
            "display_location": shown_location,
            "folder_id": folder.id if folder and folder.active else None,
            "folder_sequence": folder.sequence_number if folder and folder.active else None,
            "cabinet": folder.cabinet if folder and folder.active else None,
            "drawer": folder.drawer if folder and folder.active else None,
            "folder_address": local_address,
            "folder_physical_verified": bool(folder.physical_verified) if folder and folder.active else False,
            "display_location": shown_location,
            "current_state": states.get(item.id),
            "item_code": item.code, "is_item_code": True,
            "is_product_code": _is_operational_code(item.code),
            "product_code": item.code if _is_operational_code(item.code) else None,
            "is_operational_code": _is_operational_code(item.code),
            "operational_code": item.code if _is_operational_code(item.code) else None,
        })
    return {"total": total, "limit": limit, "offset": offset, "items": result}

@api.patch("/items/{code}")
def correct_item(code: str, payload: ItemCorrectionPatch, request: Request,
                 db: Session = Depends(get_db), user: User = Depends(admin)):
    item = get_item_or_404(db, code)
    fields = payload.model_fields_set & set(payload.__class__.model_fields)
    fields -= {"reason", "clear_fields"}
    dbftp_fields = fields & set(ITEM_DBFTP_FIELDS)
    if item.source_conflict and dbftp_fields:
        raise HTTPException(409, "Este código tem conflito no DBFTP. Resolva a origem antes de aplicar uma correção.")
    clear_fields = set(payload.clear_fields)
    if not fields and not clear_fields:
        raise HTTPException(422, "Informe ao menos um campo para corrigir ou reverter.")
    overlap = fields & clear_fields
    if overlap:
        raise HTTPException(422, "Um campo não pode ser corrigido e revertido na mesma operação.")

    corrections = {
        row.field_name: row
        for row in db.scalars(select(ItemCorrection).where(ItemCorrection.item_id == item.id)).all()
    }
    missing_corrections = clear_fields - corrections.keys()
    if missing_corrections:
        raise HTTPException(409, "Não há correção manual para reverter em: " + ", ".join(sorted(missing_corrections)) + ".")

    submitted = payload.model_dump(exclude_unset=True)
    before_after = {}
    restored = []
    cleared_manual = []
    for field_name in sorted(dbftp_fields):
        value = submitted[field_name]
        correction = corrections.get(field_name)
        previous = getattr(item, field_name)
        if correction and value == correction.source_value:
            setattr(item, field_name, correction.source_value)
            db.delete(correction)
            restored.append(field_name)
            before_after[field_name] = {"before": previous, "after": correction.source_value}
            continue
        if not correction and value == previous:
            continue
        if correction:
            correction.override_value = value
            correction.reason = payload.reason
            correction.updated_by_id = user.id
        else:
            correction = ItemCorrection(
                item_id=item.id,
                field_name=field_name,
                source_value=previous,
                override_value=value,
                reason=payload.reason,
                updated_by_id=user.id,
            )
            db.add(correction)
        setattr(item, field_name, value)
        before_after[field_name] = {"before": previous, "after": value}

    for field_name in sorted(fields - dbftp_fields):
        correction = corrections.get(field_name)
        previous = correction.override_value if correction else None
        value = submitted[field_name]
        if previous == value:
            continue
        if value is None:
            if correction:
                db.delete(correction)
            before_after[field_name] = {"before": previous, "after": None}
            cleared_manual.append(field_name)
            continue
        if correction:
            correction.override_value = value
            correction.reason = payload.reason
            correction.updated_by_id = user.id
        else:
            db.add(ItemCorrection(
                item_id=item.id,
                field_name=field_name,
                source_value=None,
                override_value=value,
                reason=payload.reason,
                updated_by_id=user.id,
            ))
        before_after[field_name] = {"before": previous, "after": value}

    for field_name in sorted(clear_fields):
        correction = corrections[field_name]
        previous = getattr(item, field_name) if field_name in dbftp_fields else correction.override_value
        if field_name in ITEM_DBFTP_FIELDS:
            setattr(item, field_name, correction.source_value)
            restored.append(field_name)
        else:
            cleared_manual.append(field_name)
        db.delete(correction)
        before_after[field_name] = {"before": previous, "after": correction.source_value}

    if not before_after:
        raise HTTPException(422, "Os valores informados não alteram o cadastro.")
    write_audit(
        db, user=user, action="correct_item", entity_type="item", entity_id=item.id,
        details={
            "code": item.code, "changes": before_after, "restored_from_dbftp": restored,
            "cleared_manual_fields": cleared_manual, "reason": payload.reason,
        },
        request=request,
    )
    db.commit()
    remaining = db.scalars(select(ItemCorrection).where(ItemCorrection.item_id == item.id)).all()
    return {
        "ok": True,
        "code": item.code,
        "updated_fields": sorted(before_after),
        "manual_overrides": [
            {
                "field": row.field_name, "source_value": row.source_value,
                "override_value": row.override_value, "reason": row.reason,
                "source_tracked": row.field_name in ITEM_DBFTP_FIELDS,
            }
            for row in remaining
        ],
    }

@api.get("/items/{code}/movements")
def item_movement_history(
    code: str,
    limit: int = Query(100, ge=1, le=300),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    item = get_item_or_404(db, code)
    rows = db.execute(
        select(ItemMovementEvent, User.full_name)
        .join(User, User.id == ItemMovementEvent.user_id)
        .where(ItemMovementEvent.item_id == item.id)
        .order_by(desc(ItemMovementEvent.id))
        .limit(limit)
    ).all()
    events = [
        {
            "id": event.id,
            "item_code": event.item_code_snapshot,
            "previous_state": event.previous_state,
            "new_state": event.new_state,
            "folder_id": event.folder_id,
            "folder_address": event.folder_address_snapshot,
            "location": event.location_snapshot,
            "op_number": event.op_number,
            "notes": event.notes,
            "actor": actor,
            "created_at": _iso_utc(event.created_at),
        }
        for event, actor in rows
    ]
    return {
        "item_code": item.code,
        "current_state": events[0]["new_state"] if events else None,
        "events": events,
    }


@api.post("/items/{code}/movements", status_code=201)
def register_item_movement(
    code: str,
    payload: ItemMovementIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(operator),
):
    if db.get_bind().dialect.name == "sqlite":
        db.connection().exec_driver_sql("BEGIN IMMEDIATE")
    item = get_item_or_404(db, code)
    if db.get_bind().dialect.name == "postgresql":
        db.scalar(select(Item).where(Item.id == item.id).with_for_update())
    folder_query = (
        select(Folder)
        .join(FolderItem, FolderItem.folder_id == Folder.id)
        .where(FolderItem.item_id == item.id, Folder.active.is_(True))
        .order_by(desc(Folder.id))
    )
    folder = db.scalars(folder_query).first()
    if payload.folder_id is not None:
        selected_folder = db.scalar(
            folder_query.where(Folder.id == payload.folder_id)
        )
        if selected_folder is None:
            raise HTTPException(409, "A pasta informada não está vinculada a este item.")
        folder = selected_folder

    previous_state = db.scalar(
        select(ItemMovementEvent.new_state)
        .where(ItemMovementEvent.item_id == item.id)
        .order_by(desc(ItemMovementEvent.id))
        .limit(1)
    )
    location = item.external_location or (folder.address if folder else None)
    event = ItemMovementEvent(
        item_id=item.id,
        item_code_snapshot=item.code,
        previous_state=previous_state,
        new_state=payload.new_state,
        folder_id=folder.id if folder else None,
        folder_address_snapshot=folder.address if folder else None,
        location_snapshot=location,
        op_number=payload.op_number,
        notes=payload.notes,
        user_id=user.id,
    )
    db.add(event)
    db.flush()
    write_audit(
        db,
        user=user,
        action="item_movement",
        entity_type="item_movement_event",
        entity_id=event.id,
        details={
            "item_code": item.code,
            "previous_state": previous_state,
            "new_state": payload.new_state,
            "folder_address": event.folder_address_snapshot,
            "op_number": payload.op_number,
        },
        request=request,
    )
    db.commit()
    return {
        "id": event.id,
        "item_code": event.item_code_snapshot,
        "previous_state": event.previous_state,
        "new_state": event.new_state,
        "folder_id": event.folder_id,
        "folder_address": event.folder_address_snapshot,
        "location": event.location_snapshot,
        "op_number": event.op_number,
        "notes": event.notes,
        "actor": user.full_name,
        "created_at": _iso_utc(event.created_at),
    }


@api.get("/items/{code}/relationships")
def item_relationships(code: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Detailed view of front/reverse pairing and physical plates shared by item codes."""
    item = get_item_or_404(db, code)

    def folders_for_items(item_ids: list[int]) -> dict[int, Folder]:
        if not item_ids:
            return {}
        rows = db.execute(
            select(FolderItem.item_id, Folder)
            .join(Folder, Folder.id == FolderItem.folder_id)
            .where(FolderItem.item_id.in_(item_ids), Folder.active.is_(True))
            .order_by(Folder.id.desc())
        ).all()
        mapping: dict[int, Folder] = {}
        for iid, folder in rows:
            mapping.setdefault(iid, folder)
        return mapping

    def item_location(target: Item | None, folder_map: dict[int, Folder]):
        if target is None:
            return None
        folder = folder_map.get(target.id)
        machine_location = _item_machine_location(db, target.id)
        if target.external_location:
            location = target.external_location
        elif folder:
            location = f"PP Print · {machine_location} · {folder.address}" if machine_location else folder.address
        else:
            location = f"PP Print · {machine_location} · Sem localização cadastrada" if machine_location else "Sem localização cadastrada"
        return {
            "id": target.id, "code": target.code, "display_code": _display_item_code(target.code),
            "description": target.description,
            "cut_code": target.cut_code,
            "print_code": target.print_code,
            "gar": target.gar,
            "previous_code": target.previous_code,
            "project_code": target.project_code,
            "side": target.side,
            "external_location": target.external_location,
            "folder_id": folder.id if folder else None,
            "folder_address": folder.address if folder else None,
            "location": location,
            "source_conflict": bool(target.source_conflict),
            "source_review_note": target.source_review_note,
            "manual_overrides": _item_override_payload(db, target.id),
            "machine_location": machine_location,
            "item_code": target.code,
            "is_item_code": True,
            "is_product_code": _is_operational_code(target.code),
            "product_code": target.code if _is_operational_code(target.code) else None,
            "is_operational_code": _is_operational_code(target.code),
            "operational_code": target.code if _is_operational_code(target.code) else None,
        }

    pair_code = pair_code_for(item.code)
    pair_item = db.scalar(select(Item).where(Item.code == pair_code)) if pair_code else None
    pair_items = [x for x in (item, pair_item) if x is not None]
    pair_folders = folders_for_items([x.id for x in pair_items])
    pair_payload = [item_location(x, pair_folders) for x in pair_items]
    front = next((x for x in pair_payload if x["side"] == "frente"), None)
    reverse = next((x for x in pair_payload if x["side"] == "verso"), None)
    same_folder = bool(front and reverse and front["folder_id"] and front["folder_id"] == reverse["folder_id"])
    external_exception = bool(front and front["external_location"] in {"Ethos", "KromiaLabel"})

    # A plate can have multiple technical positions for the same item; deduplicate physical plates.
    plate_rows = db.scalars(
        select(Plate).join(PlateItemLink, PlateItemLink.plate_id == Plate.id)
        .where(PlateItemLink.item_id == item.id, PlateItemLink.is_current.is_(True), Plate.active.is_(True))
        .distinct()
        .order_by(Plate.plate_code)
    ).all()
    plate_details = []
    shared_counts: dict[str, int] = {}
    related_meta: dict[str, dict] = {}
    shared_total = 0
    exclusive_total = 0
    for plate_data in plate_payloads(db, plate_rows):
        # A plate can have more than one technical position for the same item;
        # count distinct item codes, not rows, when calculating sharing.
        unique_links = {}
        for link in plate_data.get("items", []):
            unique_links[link["code"]] = link
        linked_items = list(unique_links.values())
        other_items = [x for x in linked_items if x["code"] != item.code]
        is_shared = bool(other_items)
        if is_shared:
            shared_total += 1
        else:
            exclusive_total += 1
        for other in other_items:
            shared_counts[other["code"]] = shared_counts.get(other["code"], 0) + 1
            related_meta[other["code"]] = other
        plate_details.append({
            "id": plate_data["id"], "plate_code": plate_data["plate_code"],
            "color": plate_data["color"], "pantone": plate_data["pantone"],
            "availability": plate_data["availability"], "custody": plate_data["custody"],
            "physical_verified": plate_data["physical_verified"],
            "location": plate_data["folder_address"] or plate_data["game_folder_address"] or plate_data["external_partner"] or "Local não confirmado",
            "folder_address": plate_data["game_folder_address"],
            "external_partner": plate_data["external_partner"],
            "review_required": plate_data["review_required"],
            "is_shared": is_shared,
            "linked_items": [{
                "code": x["code"], "display_code": _display_item_code(x["code"]),
                "side": x.get("side"), "external_location": x.get("external_location"),
                "item_code": x.get("item_code", x["code"]),
                "is_item_code": x.get("is_item_code", True),
                "is_operational_code": x.get("is_operational_code", False),
                "operational_code": x.get("operational_code"),
            } for x in linked_items],
            "shared_with": [{
                "code": x["code"], "display_code": _display_item_code(x["code"]),
                "side": x.get("side"), "external_location": x.get("external_location"),
                "item_code": x.get("item_code", x["code"]),
                "is_item_code": x.get("is_item_code", True),
                "is_operational_code": x.get("is_operational_code", False),
                "operational_code": x.get("operational_code"),
            } for x in other_items],
        })

    all_related = db.scalars(select(Item).where(Item.code.in_(list(shared_counts.keys())))).all() if shared_counts else []
    related_folders = folders_for_items([r.id for r in all_related])
    related_items = []
    for related in sorted(all_related, key=lambda x: x.code):
        related_info = item_location(related, related_folders)
        related_info["shared_plate_count"] = shared_counts.get(related.code, 0)
        related_items.append(related_info)

    current_info = item_location(item, pair_folders)
    current_info["current_state"] = _latest_item_movement_states(db, [item.id]).get(item.id)
    return {
        "item": current_info,
        "pair": {"front": front, "reverse": reverse, "same_folder": same_folder,
                 "external_exception": external_exception,
                 "label": "Frente externa / verso PP Print" if external_exception else ("Mesmo endereço" if same_folder else "Par relacionado")},
        "plates": plate_details,
        "related_items": related_items,
        "summary": {"total_plates": len(plate_details), "shared_plates": shared_total,
                    "exclusive_plates": exclusive_total, "related_item_count": len(related_items)},
    }


def _locator_item_data(db: Session, item: Item):
    folder = db.scalar(select(Folder).join(FolderItem, FolderItem.folder_id == Folder.id).where(
        FolderItem.item_id == item.id, Folder.active.is_(True)
    ).order_by(Folder.id.desc()).limit(1))
    source = db.scalar(select(SourceRecord).where(
        SourceRecord.item_id == item.id, SourceRecord.source_sheet == "DBFTP"
    ).order_by(desc(SourceRecord.id)).limit(1))
    technical = []
    if source:
        refs = db.scalars(select(TechnicalReference).where(
            TechnicalReference.source_record_id == source.id
        ).order_by(TechnicalReference.position).limit(10)).all()
        technical = [{
            "position": ref.position, "color": ref.color or "",
            "pantone": ref.pantone or "", "plate_number": ref.reference_raw or "",
        } for ref in refs]

    location = folder.address if folder else None
    location_label = item.external_location or location or "A confirmar"
    if item.source_conflict:
        location_label = f"REVISAR DBFTP · {location_label}"
    return {
        "code": item.code,
        "display_code": (f"{item.code[:2]}.{item.code[2:5]}.{item.code[5:]}" if re.fullmatch(r"\d{6}", item.code.upper()) else item.code),
        "product_code": _display_item_code(item.code) if is_product_code(item.code) else None,
        "item_code": _display_item_code(item.code),
        "is_item_code": True,
        "cut_code": _display_item_code(item.cut_code) if item.cut_code else None,
        "print_code": item.print_code,
        "side": item.side,
        "description": item.description or "Descrição não informada",
        "technical": technical,
        "location": location_label,
        "source_conflict": bool(item.source_conflict),
    }


def _build_locator_pdf(items: list[dict]):
    """Gera localizadores A4 paisagem preservando a grade da aba IDENTIFICADOR."""
    try:
        from reportlab.lib.colors import HexColor, black, white
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.pdfbase.pdfmetrics import stringWidth
        from reportlab.pdfgen import canvas
        from reportlab.lib.utils import simpleSplit
    except ImportError as exc:  # pragma: no cover - deployment guard
        raise HTTPException(503, "A impressão do Localizador precisa da dependência reportlab. Execute a atualização do sistema.") from exc

    buffer = BytesIO()
    page_w, page_h = landscape(A4)
    pdf = canvas.Canvas(buffer, pagesize=(page_w, page_h), pageCompression=1)
    pdf.setTitle("Localizadores · PP Print")
    scale = 0.71
    excel_cols = [36.453125, 29.54296875, 15.90625, 8.43, 7.08984375, 5.453125, 8.43, 82.453125]
    widths = [(w * 7 + 5) * 0.75 * scale for w in excel_cols]
    left = 0.511811 * 72
    top = page_h - 0.787402 * 72
    row_excel = {1: 61.5, 2: 13, 3: 13.25, 4: 13.25, 5: 13.25, 6: 13.25, 7: 13.25,
                 8: 13.25, 9: 51, 10: 11.25, 11: 44.5}
    for row_number in range(12, 21): row_excel[row_number] = 38.5
    for row_number in range(21, 25): row_excel[row_number] = 12.5
    row_excel[25] = 61.5
    heights = {row_number: value * scale for row_number, value in row_excel.items()}
    x = [left]
    for width in widths: x.append(x[-1] + width)
    y_top = {}
    y = top
    for row_number in range(1, 26):
        y_top[row_number] = y
        y -= heights[row_number]

    def cell(x0, top0, width, height, fill=white, stroke=black, line=0.6):
        pdf.setLineWidth(line); pdf.setStrokeColor(stroke)
        if fill is not None: pdf.setFillColor(fill)
        pdf.rect(x0, top0 - height, width, height, stroke=1, fill=1 if fill is not None else 0)

    def label(x0, top0, width, height, value, size=18, bold=True, fill=white, align="center", color=black, pad=6):
        cell(x0, top0, width, height, fill=fill)
        font = "Helvetica-Bold" if bold else "Helvetica"
        value = str(value or "")
        max_width = max(8, width - 2 * pad)
        font_size = size
        while font_size > 8 and stringWidth(value, font, font_size) > max_width:
            font_size -= 0.5
        pdf.setFont(font, font_size); pdf.setFillColor(color)
        tx = x0 + width / 2 if align == "center" else x0 + pad if align == "left" else x0 + width - pad
        ty = top0 - height / 2 - font_size * 0.34
        if align == "center": pdf.drawCentredString(tx, ty, value)
        elif align == "left": pdf.drawString(tx, ty, value)
        else: pdf.drawRightString(tx, ty, value)

    yellow = HexColor("#FFFF00")
    for item in items:
        label(x[0], y_top[1], x[7] - x[0], heights[1], "Código", size=25.5, fill=white)
        label(x[7], y_top[1], x[8] - x[7], heights[1], item["display_code"], size=34, fill=yellow)
        cell(x[0], y_top[2], x[8] - x[0], heights[2], fill=white)
        desc_top = y_top[3]; desc_h = sum(heights[row_number] for row_number in range(3, 10))
        cell(x[0], desc_top, x[8] - x[0], desc_h, fill=white)
        description = str(item.get("description") or "Descrição não informada")
        font_size = 25.5
        lines = simpleSplit(description, "Helvetica-Bold", font_size, x[8] - x[0] - 24)
        while len(lines) > 3 and font_size > 15:
            font_size -= 1
            lines = simpleSplit(description, "Helvetica-Bold", font_size, x[8] - x[0] - 24)
        leading = font_size * 1.12
        baseline = desc_top - desc_h / 2 + len(lines) * leading / 2 - font_size * 0.80
        pdf.setFont("Helvetica-Bold", font_size); pdf.setFillColor(black)
        for line in lines[:4]:
            pdf.drawCentredString((x[0] + x[8]) / 2, baseline, line)
            baseline -= leading
        cell(x[0], y_top[10], x[8] - x[0], heights[10], fill=white)
        technical = item.get("technical") or []
        for position in range(10):
            row_number = 11 + position; row_height = heights[row_number]; row_top = y_top[row_number]
            reference = technical[position] if position < len(technical) else {}
            label(x[0], row_top, widths[0], row_height, f"Placa {position + 1} -", size=20, fill=white, pad=3)
            label(x[1], row_top, x[4] - x[1], row_height, reference.get("color", ""), size=20, fill=white)
            label(x[5], row_top, x[8] - x[5], row_height, reference.get("plate_number", ""), size=20, fill=white)
        label(x[0], y_top[25], x[3] - x[0], heights[25], "Localização", size=25.5, fill=white)
        label(x[3], y_top[25], x[8] - x[3], heights[25], item.get("location") or "A confirmar", size=30, fill=yellow)
        if item.get("source_conflict"):
            pdf.setFont("Helvetica-Bold", 9); pdf.setFillColor(HexColor("#B00020"))
            pdf.drawRightString(page_w - 22, 14, "ATENÇÃO: DADOS DBFTP EM REVISÃO")
        pdf.showPage()
    pdf.save(); buffer.seek(0)
    return buffer


@api.post("/localizador/pdf")
def print_localizers(payload: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    raw_codes = payload.get("codes") or []
    if not isinstance(raw_codes, list):
        raise HTTPException(422, "Envie uma lista de códigos para impressão.")
    codes = list(dict.fromkeys((normalize_code(str(value)) or str(value).strip().upper()) for value in raw_codes if str(value).strip()))
    if not codes or len(codes) > 100:
        raise HTTPException(422, "Selecione de 1 a 100 códigos por impressão.")
    rows = db.scalars(select(Item).where(Item.code.in_(codes))).all()
    by_code = {row.code: row for row in rows}
    missing = [code for code in codes if code not in by_code]
    if missing:
        raise HTTPException(404, "Código(s) não encontrado(s) no DBFTP: " + ", ".join(missing[:10]))
    data = [_locator_item_data(db, by_code[code]) for code in codes]
    pdf_buffer = _build_locator_pdf(data)
    for code in codes:
        write_audit(db, user=user, action="localizador_print", entity_type="item", entity_id=by_code[code].id,
                    details={"code": code, "location": next((x["location"] for x in data if x["code"] == code), None)}, request=request)
    db.commit()
    safe_code = re.sub(r"[^A-Za-z0-9._-]", "_", codes[0]) if len(codes) == 1 else "lote"
    filename = f"localizador_{safe_code}.pdf"
    return StreamingResponse(pdf_buffer, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{filename}"'})

@api.patch("/items/{code}/external-location")
def set_external_location(code: str, payload: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    item = get_item_or_404(db, code)
    if item.side != "frente":
        raise HTTPException(422, "Local externo só pode ser atribuído a um código de frente válido (seis dígitos, sem A).")
    raw_value = payload.get("external_location")
    if raw_value is None or str(raw_value).strip() == "":
        value = None
    else:
        normalized = str(raw_value).strip().upper().replace(" ", "")
        if normalized == "ETHOS": value = "Ethos"
        elif normalized in {"KROMIALABEL", "KROMIA_LABEL"}: value = "KromiaLabel"
        else: raise HTTPException(422, "Local externo deve ser Ethos ou KromiaLabel.")
    pair = pair_code_for(item.code)
    paired_reverse = db.scalar(select(Item).where(Item.code == pair)) if pair else None
    front_links = db.scalars(select(PlateItemLink).where(PlateItemLink.item_id == item.id, PlateItemLink.is_current.is_(True))).all()
    changed_plates = set()
    for link in front_links:
        plate = db.scalar(select(Plate).where(Plate.id == link.plate_id).with_for_update())
        if not plate or not plate.active: continue
        other_items = db.scalars(
            select(Item)
            .join(PlateItemLink, PlateItemLink.item_id == Item.id)
            .where(PlateItemLink.plate_id == plate.id, PlateItemLink.is_current.is_(True), Item.id != item.id)
        ).all()
        if value:
            if paired_reverse and any(other.id == paired_reverse.id for other in other_items):
                raise HTTPException(409, f"A placa {plate.plate_code} também está vinculada ao código de verso {paired_reverse.code}. Não é possível dar duas localizações físicas à mesma placa.")
            conflicting = [other for other in other_items if other.external_location and other.external_location != value]
            if conflicting:
                raise HTTPException(409, f"A placa {plate.plate_code} também está vinculada ao código {conflicting[0].code} ({conflicting[0].external_location}).")
            plate.custody = "external"; plate.external_partner = value
        elif plate.custody == "external" and plate.external_partner == item.external_location:
            remaining_partner = next((other.external_location for other in other_items if other.external_location), None)
            if remaining_partner:
                plate.custody = "external"; plate.external_partner = remaining_partner
            else:
                plate.custody = "unknown"; plate.external_partner = None
                plate.availability = "unverified"; plate.physical_verified = False
        changed_plates.add(plate.id)
    item.external_location = value
    write_audit(db, user=user, action="set_external_location", entity_type="item", entity_id=item.id,
                details={"code": item.code, "external_location": value, "front_plates_affected": len(changed_plates)}, request=request)
    db.commit()
    return {"ok": True, "code": item.code, "external_location": value}

@api.get("/folders")
def list_folders(q: str = "", limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0), db: Session = Depends(get_db), user: User = Depends(current_user)):
    filters = [Folder.active.is_(True)]
    if q.strip():
        term = f"%{q.strip()}%"
        code_match = select(FolderItem.id).join(Item, Item.id == FolderItem.item_id).where(
            FolderItem.folder_id == Folder.id, _item_identity_match(q)
        ).exists()
        filters.append(or_(cast(Folder.sequence_number, String).ilike(term), Folder.cabinet.ilike(term), Folder.drawer.ilike(term), code_match))
    total = db.scalar(select(func.count(Folder.id)).where(*filters)) or 0
    rows = db.scalars(select(Folder).where(*filters).order_by(Folder.sequence_number.desc()).offset(offset).limit(limit)).all()
    return {"total": total, "limit": limit, "offset": offset, "folders": folder_payloads(db, rows)}

@api.get("/folders/{folder_id}")
def get_folder(folder_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    folder = db.get(Folder, folder_id)
    if not folder or not folder.active: raise HTTPException(404, "Pasta não encontrada.")
    return folder_payload(db, folder)

@api.post("/folders/resolve-codes")
def resolve_folder_codes(payload: dict, db: Session = Depends(get_db), user: User = Depends(admin)):
    raw_codes = payload.get("codes") or []
    if not isinstance(raw_codes, list):
        raise HTTPException(422, "Informe uma lista de códigos.")
    codes = list(dict.fromkeys(str(value).strip() for value in raw_codes if str(value).strip()))
    if not codes or len(codes) > 100:
        raise HTTPException(422, "Informe de 1 a 100 códigos para consultar os vínculos.")
    items, shared_plate_groups = resolve_folder_item_group(db, codes)
    requested_codes = {
        normalize_code(code) or code.strip().upper()
        for code in codes
    }
    return {
        "items": [
            {
                "code": item.code,
                "display_code": _display_item_code(item.code),
                "description": item.description,
                "gar": item.gar,
                "cut_code": item.cut_code,
                "side": item.side,
                "requested": item.code in requested_codes,
                "source_conflict": bool(item.source_conflict),
            }
            for item in sorted(items, key=lambda value: value.code)
        ],
        "shared_plate_groups": shared_plate_groups,
        "physical_presence_verified": False,
    }

@api.post("/folders", status_code=201)
def create_folder(payload: FolderCreate, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    counter_configured = db.scalar(select(SequenceCounter.id).where(SequenceCounter.name == "folder")) is not None
    if not counter_configured and payload.sequence_number is None:
        raise HTTPException(409, "A sequência de pastas não está configurada. Um administrador deve defini-la antes do cadastro.")
    counter = _lock_sequence_counter(db, "folder")
    suggested_sequence = _next_available_folder_sequence(db, counter.next_value)
    sequence_number = payload.sequence_number if payload.sequence_number is not None else suggested_sequence
    if sequence_number in _reserved_folder_sequences(db):
        raise HTTPException(409, f"O número {sequence_number} já está usado ou reservado no histórico e não pode ser reutilizado.")
    counter.next_value = max(counter.next_value, sequence_number + 1)
    resolved_items, _ = resolve_folder_item_group(db, payload.item_codes)
    items_by_code = {item.code: item for item in resolved_items}
    for item in items_by_code.values():
        if item.source_conflict:
            raise HTTPException(409, f"O código {item.code} possui conflito no DBFTP e precisa ser revisado antes de criar a pasta.")
    items = list(items_by_code.values())
    for item in items:
        existing_folder = db.scalar(select(Folder.sequence_number).join(FolderItem, FolderItem.folder_id == Folder.id)
                                    .where(FolderItem.item_id == item.id, Folder.active.is_(True)))
        if existing_folder is not None:
            raise HTTPException(409, f"O código {item.code} já está vinculado à pasta {existing_folder}. Revise o jogo antes de criar outro endereço.")
    folder = Folder(sequence_number=sequence_number, cabinet=payload.cabinet.strip().upper(), drawer=payload.drawer.strip(), notes=payload.notes, physical_verified=False)
    db.add(folder); db.flush()
    for item in items: db.add(FolderItem(folder_id=folder.id, item_id=item.id))
    write_audit(db, user=user, action="create_folder", entity_type="folder", entity_id=folder.id,
                details={
                    "sequence": folder.sequence_number,
                    "sequence_mode": "manual" if payload.sequence_number is not None else "automatic",
                    "suggested_sequence": suggested_sequence,
                    "codes": [i.code for i in items],
                }, request=request)
    db.commit(); db.refresh(folder)
    return folder_payload(db, folder)

@api.patch("/folders/{folder_id}")
def update_folder(folder_id: int, payload: FolderPatch, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    folder = db.get(Folder, folder_id)
    if not folder or not folder.active: raise HTTPException(404, "Pasta não encontrada.")
    changes = payload.model_dump(exclude_unset=True)
    if any(field in changes and changes[field] is None for field in ("cabinet", "drawer", "active")):
        raise HTTPException(422, "Armário, gaveta e situação da pasta não podem ser nulos.")
    if changes.get("active") is False:
        active_plates = db.scalar(select(func.count(Plate.id)).where(Plate.folder_id == folder.id, Plate.active.is_(True))) or 0
        if active_plates:
            raise HTTPException(409, "Não é possível desativar uma pasta que ainda possui placas ativas.")
    old_address = folder.address
    for field, value in changes.items():
        if field == "cabinet" and value is not None:
            setattr(folder, field, value.strip().upper())
        elif field == "drawer" and value is not None:
            setattr(folder, field, value.strip())
        else:
            setattr(folder, field, value)
    new_address = folder.address
    # Editing observations does NOT confirm the address. Changing address invalidates previous confirmation.
    address_changed = "cabinet" in changes or "drawer" in changes
    if address_changed and new_address != old_address:
        folder.physical_verified = False
        plates = db.scalars(select(Plate).where(Plate.folder_id == folder.id, Plate.active.is_(True)).with_for_update()).all()
        batch = MovementBatch(folder_id=folder.id, action="address_change", selection_mode="all", plate_count=len(plates), notes=f"Endereço alterado: {old_address} → {new_address}", user_id=user.id)
        db.add(batch); db.flush()
        for plate in plates:
            db.add(Movement(batch_id=batch.id, plate_id=plate.id, plate_code_snapshot=plate.plate_code, event_type="address_change", from_custody=plate.custody, to_custody=plate.custody, user_id=user.id, note=f"Endereço da pasta: {old_address} → {new_address}"))
    write_audit(db, user=user, action="update_folder", entity_type="folder", entity_id=folder.id, details={"before": old_address, "after": new_address, **changes}, request=request)
    db.commit(); db.refresh(folder)
    return folder_payload(db, folder)


@api.post("/admin/folders/{folder_id}/confirm-physical")
def confirm_folder_physical(folder_id: int, payload: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    """ADM confirms the physical address of a folder. Does not confirm plates."""
    folder = db.get(Folder, folder_id)
    if not folder or not folder.active:
        raise HTTPException(404, "Pasta não encontrada.")
    if folder.physical_verified:
        return {"ok": True, "folder": folder_payload(db, folder), "message": "Endereço já estava confirmado."}
    justification = str(payload.get("justification", "")).strip()
    if len(justification) < 5:
        raise HTTPException(422, "Informe uma justificativa de pelo menos cinco caracteres.")
    if not folder.cabinet or not folder.drawer:
        raise HTTPException(422, "Pasta precisa ter armário e gaveta definidos para confirmar endereço.")
    folder.physical_verified = True
    write_audit(db, user=user, action="confirm_folder_physical", entity_type="folder", entity_id=folder.id,
                details={"sequence": folder.sequence_number, "address": folder.address,
                         "justification": justification, "plates_physically_verified": False},
                request=request)
    db.commit(); db.refresh(folder)
    return {"ok": True, "folder": folder_payload(db, folder), "plates_physically_verified": False}


@api.post("/folders/{folder_id}/items", status_code=201)
def add_folder_item(folder_id: int, payload: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    folder = db.get(Folder, folder_id)
    if not folder or not folder.active: raise HTTPException(404, "Pasta não encontrada.")
    items, _ = resolve_folder_item_group(db, [str(payload.get("code", ""))])
    items_to_link = {item.code: item for item in items}
    for linked_item in items_to_link.values():
        if linked_item.source_conflict:
            raise HTTPException(409, f"O código {linked_item.code} possui conflito no DBFTP e precisa ser revisado antes de vincular.")
        existing_folder = db.scalar(select(Folder.sequence_number).join(FolderItem, FolderItem.folder_id == Folder.id)
                                    .where(FolderItem.item_id == linked_item.id, Folder.active.is_(True)))
        if existing_folder is not None and existing_folder != folder.sequence_number:
            raise HTTPException(409, f"O código {linked_item.code} já pertence à pasta {existing_folder}.")
        if not db.scalar(select(FolderItem.id).where(FolderItem.folder_id == folder_id, FolderItem.item_id == linked_item.id)):
            db.add(FolderItem(folder_id=folder_id, item_id=linked_item.id))
    write_audit(db, user=user, action="link_item_folder", entity_type="folder", entity_id=folder_id,
                details={"codes": sorted(items_to_link)}, request=request)
    db.commit()
    return {"ok": True, "folder": folder_payload(db, folder)}


@api.post("/folders/{folder_id}/items/batch", status_code=201)
def add_folder_items_batch(folder_id: int, payload: dict, request: Request,
                           db: Session = Depends(get_db), user: User = Depends(admin)):
    """Vincula vários códigos a uma pasta em uma única transação."""
    folder = db.get(Folder, folder_id)
    if not folder or not folder.active:
        raise HTTPException(404, "Pasta não encontrada ou inativa.")
    raw_codes = payload.get("codes") or []
    if not isinstance(raw_codes, list):
        raise HTTPException(422, "Informe uma lista de códigos.")
    codes = list(dict.fromkeys(str(value).strip().upper() for value in raw_codes if str(value).strip()))
    if not codes or len(codes) > 100:
        raise HTTPException(422, "Informe de 1 a 100 códigos por cadastro.")
    resolved_items, _ = resolve_folder_item_group(db, codes)
    items_by_code = {item.code: item for item in resolved_items}
    for item in items_by_code.values():
        if item.source_conflict:
            raise HTTPException(409, f"O código {item.code} possui conflito no DBFTP e precisa ser revisado antes do cadastro.")
    already_elsewhere = []
    for item in items_by_code.values():
        current = db.scalar(select(Folder.sequence_number).join(FolderItem, FolderItem.folder_id == Folder.id).where(
            FolderItem.item_id == item.id, Folder.active.is_(True)
        ))
        if current is not None and current != folder.sequence_number:
            already_elsewhere.append(f"{item.code} (pasta {current})")
    if already_elsewhere:
        raise HTTPException(409, "Estes códigos já estão em outra pasta: " + ", ".join(already_elsewhere) + ". Edite o endereço da pasta atual ou revise o vínculo antes de mover.")
    inserted = []
    for item in items_by_code.values():
        exists = db.scalar(select(FolderItem.id).where(FolderItem.folder_id == folder.id, FolderItem.item_id == item.id))
        if not exists:
            db.add(FolderItem(folder_id=folder.id, item_id=item.id))
            inserted.append(item.code)
    write_audit(db, user=user, action="link_items_folder_batch", entity_type="folder", entity_id=folder.id,
                details={"requested_codes": codes, "linked_codes": sorted(items_by_code), "inserted_codes": sorted(inserted)}, request=request)
    db.commit(); db.refresh(folder)
    return {"ok": True, "inserted_count": len(inserted), "linked_codes": sorted(items_by_code), "folder": folder_payload(db, folder)}

@api.delete("/folders/{folder_id}/items")
def unlink_folder_item(folder_id: int, payload: dict, request: Request,
                       db: Session = Depends(get_db), user: User = Depends(admin)):
    folder = db.get(Folder, folder_id)
    if not folder or not folder.active:
        raise HTTPException(404, "Pasta não encontrada ou inativa.")
    code = normalize_code(str(payload.get("code", "")))
    if not code:
        raise HTTPException(422, "Informe o código do item a desvincular.")
    item = get_item_or_404(db, code)
    link = db.scalar(select(FolderItem).where(
        FolderItem.folder_id == folder.id,
        FolderItem.item_id == item.id,
    ))
    if not link:
        raise HTTPException(404, f"O código {item.code} não está vinculado a esta pasta.")
    item_count = db.scalar(select(func.count(FolderItem.id)).where(FolderItem.folder_id == folder.id)) or 0
    if item_count <= 1:
        raise HTTPException(409, "A pasta precisa manter pelo menos um código vinculado.")
    db.delete(link)
    write_audit(
        db, user=user, action="unlink_item_folder", entity_type="folder", entity_id=folder.id,
        details={"code": item.code, "item_id": item.id, "physical_plates_unchanged": True},
        request=request,
    )
    db.commit()
    return {"ok": True, "removed_code": item.code, "folder": folder_payload(db, folder)}

@api.get("/plates")
def list_plates(q: str = "", availability: str = "", custody: str = "", folder_id: int | None = None,
                limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
                db: Session = Depends(get_db), user: User = Depends(current_user)):
    stmt = select(Plate)
    if availability == "discarded":
        stmt = stmt.where(Plate.availability == "discarded")
    else:
        stmt = stmt.where(Plate.active.is_(True))
        if availability in {"available", "damaged", "unverified"}:
            stmt = stmt.where(Plate.availability == availability)
    if custody in {"in_folder", "with_clicheria", "external", "unknown"}: stmt = stmt.where(Plate.custody == custody)
    if folder_id is not None: stmt = stmt.where(Plate.folder_id == folder_id)
    if q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Plate.plate_code.ilike(term), Plate.color.ilike(term), Plate.pantone.ilike(term)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(Plate.plate_code).offset(offset).limit(limit)).all()
    return {"total": total, "limit": limit, "offset": offset, "plates": plate_payloads(db, rows)}

@api.patch("/plates/{plate_id}")
def update_plate_metadata(plate_id: int, payload: PlatePatch, request: Request,
                          db: Session = Depends(get_db), user: User = Depends(admin)):
    plate = db.get(Plate, plate_id)
    if not plate or not plate.active:
        raise HTTPException(404, "Placa não encontrada ou inativa.")
    changes = payload.model_dump(exclude_unset=True)
    reason = changes.pop("reason")
    if not changes:
        raise HTTPException(422, "Informe ao menos um campo da placa para corrigir.")
    if "color" in changes and not changes["color"]:
        raise HTTPException(422, "A cor da placa não pode ficar vazia.")
    before_after = {}
    for field_name, value in changes.items():
        previous = getattr(plate, field_name)
        if previous == value:
            continue
        setattr(plate, field_name, value)
        before_after[field_name] = {"before": previous, "after": value}
    if not before_after:
        raise HTTPException(422, "Os valores informados não alteram a placa.")
    linked_codes = db.scalars(
        select(Item.code).join(PlateItemLink, PlateItemLink.item_id == Item.id)
        .where(PlateItemLink.plate_id == plate.id, PlateItemLink.is_current.is_(True))
        .order_by(Item.code)
    ).all()
    write_audit(
        db, user=user, action="update_plate_metadata", entity_type="plate", entity_id=plate.id,
        details={"plate_code": plate.plate_code, "changes": before_after, "linked_codes": linked_codes, "reason": reason},
        request=request,
    )
    db.commit()
    return {"ok": True, "plate": plate_payload(db, plate)}

@api.post("/folders/{folder_id}/plates", status_code=201)
def link_plate(folder_id: int, payload: LinkPlateIn, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    """Manually confirm a physical plate and link it to its technical item references."""
    folder = db.get(Folder, folder_id)
    if not folder or not folder.active: raise HTTPException(404, "Pasta não encontrada ou inativa.")
    if payload.folder_id != folder_id: raise HTTPException(422, "Pasta do corpo e da URL não coincidem.")
    items_by_id = {}
    for code in payload.item_codes:
        item = get_item_or_404(db, code)
        items_by_id[item.id] = item
    items = list(items_by_id.values())
    # Folder/game pairing is handled by FolderItem. A physical plate link must
    # remain on the exact code(s) explicitly selected by the ADM: front and
    # reverse can use different physical plates and, for Ethos/KromiaLabel,
    # are held at different locations.
    for item in items:
        if item.source_conflict:
            raise HTTPException(409, f"O código {item.code} possui conflito no DBFTP.")
    for item in items:
        existing_folder = db.scalar(select(Folder.sequence_number).join(FolderItem, FolderItem.folder_id == Folder.id)
                                    .where(FolderItem.item_id == item.id, Folder.active.is_(True)))
        if existing_folder is not None and existing_folder != folder.sequence_number:
            raise HTTPException(409, f"O código {item.code} pertence à pasta {existing_folder}; não é possível misturar jogos.")
    plate_code = payload.plate_code.strip().upper()
    plate = db.scalar(select(Plate).where(Plate.plate_code == plate_code).with_for_update())
    if plate and (not plate.active or plate.availability == "discarded"):
        raise HTTPException(409, f"A identificação {plate_code} pertence a uma placa já descartada.")
    if plate and plate.color and plate.color.casefold() != payload.color.strip().casefold():
        raise HTTPException(409, f"O clichê {plate_code} já existe com outra cor ({plate.color}). Confira antes de vincular.")
    if plate and plate.folder_id not in (None, folder_id):
        raise HTTPException(409, f"O clichê {plate_code} já está vinculado à pasta de outro jogo.")
    requested_partner = None
    if payload.external_partner:
        requested_partner = "Ethos" if payload.external_partner == "ETHOS" else "KromiaLabel"
    existing_items = {}
    if plate is not None:
        existing_items = {linked_item.id: linked_item for linked_item in db.scalars(
            select(Item).join(PlateItemLink, PlateItemLink.item_id == Item.id)
            .where(PlateItemLink.plate_id == plate.id, PlateItemLink.is_current.is_(True))
        ).all()}
    effective_partner = requested_partner
    if plate is not None and plate.custody == "external":
        effective_partner = requested_partner or plate.external_partner
        if not effective_partner:
            raise HTTPException(409, "A placa já está marcada como externa sem empresa definida. Corrija o local externo antes de vincular novos códigos.")
    if effective_partner:
        if any(item.side != "frente" for item in items):
            raise HTTPException(422, "Local externo só pode ser aplicado a códigos de frente.")
        if plate is not None and requested_partner and plate.external_partner and plate.external_partner != requested_partner:
            raise HTTPException(409, f"A placa {plate_code} já está vinculada à empresa externa {plate.external_partner}.")
        conflicting_items = [item for item in items if item.external_location and item.external_location != effective_partner]
        if conflicting_items:
            raise HTTPException(409, f"O código {conflicting_items[0].code} possui localização externa diferente ({conflicting_items[0].external_location}).")
        incompatible_existing = [item for item in existing_items.values() if item.side != "frente"]
        if incompatible_existing:
            raise HTTPException(409, f"A placa {plate_code} já está vinculada ao código de verso {incompatible_existing[0].code} e não pode ser externa.")
        conflicting_existing = [item for item in existing_items.values() if item.external_location and item.external_location != effective_partner]
        if conflicting_existing:
            raise HTTPException(409, f"A placa {plate_code} já está vinculada ao código {conflicting_existing[0].code} com localização externa diferente ({conflicting_existing[0].external_location}).")
    elif any(item.external_location for item in items):
        ext_item = next(item for item in items if item.external_location)
        raise HTTPException(409, f"O código {ext_item.code} possui localização externa ({ext_item.external_location}). Informe a empresa externa ao vincular a placa.")
    if plate is None:
        parts = plate_code.split(".")
        root = ".".join(parts[:-1]) if len(parts) >= 3 else plate_code
        plate = Plate(plate_code=plate_code, color=payload.color.strip(), pantone=payload.pantone,
                      folder_id=folder_id, custody="external" if effective_partner else "in_folder",
                      external_partner=effective_partner, availability="unverified", physical_verified=False,
                      version_root=root)
        db.add(plate); db.flush()
    else:
        if not plate.color: plate.color = payload.color.strip()
        if not plate.pantone and payload.pantone: plate.pantone = payload.pantone
        plate.folder_id = folder_id
        if effective_partner:
            plate.custody = "external"; plate.external_partner = effective_partner
            for linked_item in existing_items.values():
                linked_item.external_location = effective_partner
            for item in items:
                item.external_location = effective_partner
        else:
            plate.external_partner = None
            # Do not auto-confirm physical verification or availability; keep current state
            # Do not auto-clear reviews; they must be resolved explicitly by ADM
    for item in items:
        if effective_partner:
            item.external_location = effective_partner
        if not db.scalar(select(FolderItem.id).where(FolderItem.folder_id == folder_id, FolderItem.item_id == item.id)):
            db.add(FolderItem(folder_id=folder_id, item_id=item.id))
        side = "reverse" if item.side == "verso" else "front" if item.side == "frente" else "unknown"
        link = db.scalar(select(PlateItemLink).where(PlateItemLink.plate_id == plate.id,
                                 PlateItemLink.item_id == item.id, PlateItemLink.position == payload.position))
        if link:
            link.is_current = True; link.side = side
            link.color_snapshot = payload.color.strip(); link.pantone_snapshot = payload.pantone
        else:
            db.add(PlateItemLink(plate_id=plate.id, item_id=item.id, position=payload.position, side=side,
                                 color_snapshot=payload.color.strip(), pantone_snapshot=payload.pantone, is_current=True))
    write_audit(db, user=user, action="link_plate", entity_type="plate", entity_id=plate.id,
                details={"plate_code": plate_code, "folder_id": folder_id, "codes": [i.code for i in items],
                         "external_partner": effective_partner, "physical_confirmed": False}, request=request)
    db.commit(); db.refresh(plate)
    return plate_payload(db, plate)

@api.post("/operations/batch", status_code=201)
def register_batch(payload: MovementIn, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    idempotency_key = (payload.idempotency_key or "").strip() or None
    if idempotency_key:
        prior = db.scalar(select(MovementBatch).where(
            MovementBatch.user_id == user.id, MovementBatch.idempotency_key == idempotency_key
        ))
        if prior:
            return {
                "batch_id": prior.id,
                "moved_count": prior.plate_count,
                "excluded_count": 0,
                "new_custody": "with_clicheria" if prior.action == "withdrawal" else "in_folder",
                "op_number": prior.op_number,
                "replayed": True,
            }
    folder = db.get(Folder, payload.folder_id)
    if not folder or not folder.active: raise HTTPException(404, "Pasta não encontrada.")
    if payload.selection_mode == "all":
        plates = db.scalars(select(Plate).where(Plate.folder_id == folder.id, Plate.active.is_(True)).with_for_update()).all()
    else:
        if not payload.plate_ids: raise HTTPException(422, "Selecione ao menos uma placa.")
        plates = db.scalars(select(Plate).where(Plate.id.in_(payload.plate_ids), Plate.folder_id == folder.id, Plate.active.is_(True)).with_for_update()).all()
        if len(plates) != len(set(payload.plate_ids)): raise HTTPException(422, "Uma ou mais placas não pertencem à pasta selecionada.")
    expected = "in_folder" if payload.action == "withdrawal" else "with_clicheria"
    target = "with_clicheria" if payload.action == "withdrawal" else "in_folder"
    eligible = [p for p in plates if p.availability == "available" and p.custody == expected]
    excluded = len(plates) - len(eligible)
    if not eligible: raise HTTPException(409, "Nenhuma placa elegível para essa movimentação.")
    batch = MovementBatch(folder_id=folder.id, action=payload.action, op_number=payload.op_number,
                          selection_mode=payload.selection_mode, plate_count=len(eligible),
                          notes=payload.notes, user_id=user.id, idempotency_key=idempotency_key)
    db.add(batch); db.flush()
    for plate in eligible:
        before = plate.custody; plate.custody = target
        db.add(Movement(batch_id=batch.id, plate_id=plate.id, plate_code_snapshot=plate.plate_code, event_type=payload.action, from_custody=before, to_custody=target, user_id=user.id, note=payload.notes))
    write_audit(db, user=user, action=f"movement_{payload.action}", entity_type="movement_batch", entity_id=batch.id, details={"folder": folder.address, "plate_ids": [p.id for p in eligible], "excluded": excluded}, request=request)
    db.commit()
    return {
        "batch_id": batch.id,
        "moved_count": len(eligible),
        "excluded_count": excluded,
        "new_custody": target,
        "op_number": batch.op_number,
    }

@api.post("/plates/{plate_id}/damage", status_code=201)
def report_damage(plate_id: int, payload: DamageIn, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    plate = db.scalar(select(Plate).where(Plate.id == plate_id).with_for_update())
    if not plate or not plate.active: raise HTTPException(404, "Placa não encontrada.")
    if plate.availability == "discarded": raise HTTPException(409, "Placa descartada não pode receber nova ocorrência.")
    if plate.availability == "damaged": raise HTTPException(409, "Esta placa já está marcada como danificada.")
    plate.availability = "damaged"
    issue = Defect(plate_id=plate.id, description=payload.description.strip(), reported_by_id=user.id)
    db.add(issue)
    write_audit(db, user=user, action="report_damage", entity_type="plate", entity_id=plate.id, details={"plate_code": plate.plate_code, "description": payload.description}, request=request)
    db.commit(); db.refresh(issue)
    return {"ok": True, "defect_id": issue.id, "plate": plate_payload(db, plate)}

@api.post("/plates/{plate_id}/replace", status_code=201)
def replace_plate(plate_id: int, payload: ReplacePlateIn, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    """Record the physical arrival/replacement after the fiche has already been updated externally."""
    old = db.scalar(select(Plate).where(Plate.id == plate_id).with_for_update())
    if not old or not old.active: raise HTTPException(404, "Placa não encontrada.")
    if old.availability != "damaged": raise HTTPException(409, "Somente uma placa danificada pode ser substituída.")
    new_code = (payload.new_plate_code or next_version_code(old.plate_code)).strip().upper()
    if not new_code: raise HTTPException(422, "Informe a identificação da nova placa.")
    if new_code == old.plate_code: raise HTTPException(422, "A nova versão precisa ter uma identificação diferente da placa danificada.")
    new_plate = db.scalar(select(Plate).where(Plate.plate_code == new_code).with_for_update())
    if new_plate and (not new_plate.active or new_plate.availability == "discarded"):
        raise HTTPException(409, f"A identificação {new_code} pertence a uma placa já descartada e não pode ser reutilizada.")
    if new_plate and new_plate.active and (new_plate.physical_verified or new_plate.availability in {"available", "damaged"}):
        raise HTTPException(409, f"A identificação {new_code} já está vinculada a uma placa física ativa.")
    if new_plate and new_plate.folder_id not in (None, old.folder_id):
        raise HTTPException(409, "A nova identificação já está vinculada a outro endereço físico.")
    if new_plate is None:
        new_plate = Plate(plate_code=new_code, color=old.color, pantone=old.pantone, folder_id=old.folder_id,
                          custody=old.custody if old.custody not in {"discarded", "unknown"} else "unknown",
                          external_partner=old.external_partner, availability="unverified", physical_verified=False,
                          version_root=old.version_root, predecessor_id=old.id)
        db.add(new_plate); db.flush()
    else:
        if not new_plate.color: new_plate.color = old.color
        if not new_plate.pantone: new_plate.pantone = old.pantone
        new_plate.folder_id = old.folder_id
        new_plate.version_root = old.version_root
        new_plate.predecessor_id = old.id
    old_links = db.scalars(select(PlateItemLink).where(PlateItemLink.plate_id == old.id, PlateItemLink.is_current.is_(True))).all()
    new_link_map = {(link.item_id, link.position): link for link in db.scalars(select(PlateItemLink).where(PlateItemLink.plate_id == new_plate.id)).all()}
    transferred = 0
    for link in old_links:
        link.is_current = False
        existing = new_link_map.get((link.item_id, link.position))
        if existing:
            existing.is_current = True
            existing.side = link.side
            existing.color_snapshot = existing.color_snapshot or link.color_snapshot
            existing.pantone_snapshot = existing.pantone_snapshot or link.pantone_snapshot
        else:
            db.add(PlateItemLink(plate_id=new_plate.id, item_id=link.item_id, position=link.position,
                                 side=link.side, color_snapshot=link.color_snapshot,
                                 pantone_snapshot=link.pantone_snapshot, is_current=True))
        transferred += 1
    # A replacement action is performed only after the new physical plate has returned
    # and been placed where the old one was. The new plate starts unverified;
    # physical confirmation is a separate ADM action.
    new_plate.active = True
    new_plate.availability = "unverified"
    new_plate.physical_verified = False
    # Do not auto-clear reviews; they must be resolved explicitly by ADM
    if old.custody == "external":
        new_plate.custody = "external"; new_plate.external_partner = old.external_partner
    elif old.custody == "with_clicheria":
        new_plate.custody = "with_clicheria"; new_plate.external_partner = None
    else:
        new_plate.custody = "in_folder" if old.folder_id else "unknown"
        new_plate.external_partner = None
    old.availability = "discarded"; old.custody = "discarded"; old.active = False; old.folder_id = None
    old.external_partner = None
    old.physical_verified = False
    db.add(PlateVersion(old_plate_id=old.id, new_plate_id=new_plate.id, reason="reengraving", notes=payload.notes, created_by_id=user.id))
    open_defects = db.scalars(select(Defect).where(Defect.plate_id == old.id, Defect.status == "open")).all()
    for issue in open_defects:
        issue.status = "resolved"; issue.resolved_by_id = user.id
        issue.resolution_note = f"Placa descartada e substituída por {new_code}"; issue.resolved_at = datetime.now(timezone.utc)
    write_audit(db, user=user, action="replace_plate_version", entity_type="plate", entity_id=new_plate.id,
                details={"old": old.plate_code, "new": new_code, "transferred_item_links": transferred,
                         "fiche_updated_before_arrival": True}, request=request)
    db.commit(); db.refresh(new_plate)
    return {"old": plate_payload(db, old), "new": plate_payload(db, new_plate)}

@api.get("/plates/{plate_id}/history")
def plate_history(plate_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    plate = db.get(Plate, plate_id)
    if not plate: raise HTTPException(404, "Placa não encontrada.")
    events = db.execute(
        select(Movement, MovementBatch.op_number)
        .join(MovementBatch, MovementBatch.id == Movement.batch_id)
        .where(Movement.plate_id == plate.id)
        .order_by(desc(Movement.created_at)).limit(250)
    ).all()
    defects = db.scalars(select(Defect).where(Defect.plate_id == plate.id).order_by(desc(Defect.created_at))).all()
    versions = db.scalars(select(PlateVersion).where(or_(PlateVersion.old_plate_id == plate.id, PlateVersion.new_plate_id == plate.id)).order_by(desc(PlateVersion.created_at))).all()
    version_rows = []
    if versions:
        ref_plate_ids = {v.old_plate_id for v in versions} | {v.new_plate_id for v in versions}
        ref_user_ids = {v.created_by_id for v in versions if v.created_by_id}
        ref_plates = {p.id: p for p in db.scalars(select(Plate).where(Plate.id.in_(ref_plate_ids))).all()}
        ref_users = {u.id: u for u in db.scalars(select(User).where(User.id.in_(ref_user_ids))).all()} if ref_user_ids else {}
        for v in versions:
            old_plate = ref_plates.get(v.old_plate_id)
            new_plate = ref_plates.get(v.new_plate_id)
            actor = ref_users.get(v.created_by_id)
            version_rows.append({"old_code": old_plate.plate_code if old_plate else None,
                                 "new_code": new_plate.plate_code if new_plate else None,
                                 "reason": v.reason, "notes": v.notes,
                                 "actor": actor.full_name if actor else "—", "created_at": _iso_utc(v.created_at)})
    return {
        "plate_code": plate.plate_code,
        "movements": [{"id": e.id, "event_type": e.event_type, "from": e.from_custody, "to": e.to_custody,
                       "op_number": op_number, "created_at": _iso_utc(e.created_at), "note": e.note}
                      for e, op_number in events],
        "defects": [{"id": d.id, "description": d.description, "status": d.status,
                     "created_at": _iso_utc(d.created_at), "resolved_at": _iso_utc(d.resolved_at),
                     "resolution_note": d.resolution_note} for d in defects],
        "versions": version_rows,
    }

@api.get("/history")
def history(limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db), user: User = Depends(current_user)):
    events = db.execute(
        select(Movement, Plate, User, MovementBatch.op_number)
        .join(Plate, Plate.id == Movement.plate_id)
        .join(User, User.id == Movement.user_id)
        .join(MovementBatch, MovementBatch.id == Movement.batch_id)
        .order_by(desc(Movement.created_at)).limit(limit)
    ).all()
    return {"events": [{"id": m.id, "plate_code": m.plate_code_snapshot, "event_type": m.event_type,
                        "from": m.from_custody, "to": m.to_custody, "actor": u.full_name,
                        "op_number": op_number, "created_at": _iso_utc(m.created_at),
                        "note": m.note, "batch_id": m.batch_id}
                       for m, p, u, op_number in events]}


@api.get("/admin/reviews")
def review_queue(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
                 db: Session = Depends(get_db), user: User = Depends(admin)):
    stmt = select(Plate).where(Plate.review_required.is_(True), Plate.active.is_(True))
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(stmt.order_by(Plate.plate_code).offset(offset).limit(limit)).all()
    return {"total": total, "returned": len(rows), "limit": limit, "offset": offset,
            "plates": plate_payloads(db, rows)}

@api.post("/admin/plates/{plate_id}/confirm-review")
def confirm_plate_review(plate_id: int, payload: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    plate = db.get(Plate, plate_id)
    if not plate or not plate.active: raise HTTPException(404, "Placa não encontrada.")

    # A location conflict is resolved only after an ADM identifies the one
    # physical folder that was actually checked. This does not verify the plate.
    if payload.get("folder_sequence") is not None:
        if "localizações físicas diferentes" not in (plate.review_note or "").lower():
            raise HTTPException(409, "Esta placa não possui pendência de localização desse tipo.")
        try:
            folder_sequence = int(payload.get("folder_sequence"))
        except (TypeError, ValueError):
            raise HTTPException(422, "Informe o número sequencial da pasta conferida.")
        folder = db.scalar(select(Folder).where(Folder.sequence_number == folder_sequence, Folder.active.is_(True)))
        if not folder:
            raise HTTPException(422, "Pasta ativa não encontrada. Confira o número informado.")
        resolution_note = str(payload.get("resolution_note", "")).strip()
        if len(resolution_note) < 5:
            raise HTTPException(422, "Registre uma justificativa de pelo menos cinco caracteres.")
        old_folder = db.get(Folder, plate.folder_id) if plate.folder_id else None
        plate.folder_id = folder.id
        plate.review_required = False
        plate.review_note = None
        write_audit(db, user=user, action="resolve_plate_location_conflict", entity_type="plate", entity_id=plate.id,
                    details={"plate_code": plate.plate_code, "old_folder": old_folder.sequence_number if old_folder else None,
                             "confirmed_folder": folder.sequence_number, "resolution_note": resolution_note,
                             "physical_verification_still_required": True}, request=request)
        db.commit()
        return {"ok": True, "plate": plate_payload(db, plate), "physical_verified": plate.physical_verified}

    color = str(payload.get("color", "")).strip()
    if len(color) < 2: raise HTTPException(422, "Informe a cor conferida fisicamente.")
    pantone_raw = payload.get("pantone")
    pantone = (str(pantone_raw).strip() or None) if pantone_raw is not None else None
    pantone_required = "pantones divergentes" in (plate.review_note or "").lower()
    if pantone_required and (not pantone or len(pantone) < 2):
        raise HTTPException(422, "Esta pendência exige confirmar também o Pantone. Informe o código ou 'Sem Pantone'.")
    plate.color = color
    if pantone is not None:
        plate.pantone = pantone
    # Only clear review if no location conflict is pending
    has_location_conflict = "localizações físicas diferentes" in (plate.review_note or "").lower()
    if not has_location_conflict:
        plate.review_required = False
        plate.review_note = None
    else:
        # Update review_note to reflect that color/pantone was confirmed but location still pending
        plate.review_note = "Cor/Pantone conferidos. " + plate.review_note
    for link in db.scalars(select(PlateItemLink).where(PlateItemLink.plate_id == plate.id, PlateItemLink.is_current.is_(True))).all():
        link.color_snapshot = color
        if pantone is not None:
            link.pantone_snapshot = pantone
    write_audit(db, user=user, action="confirm_plate_review", entity_type="plate", entity_id=plate.id,
                details={"plate_code": plate.plate_code, "confirmed_color": color,
                         "confirmed_pantone": pantone, "pantone_was_required": pantone_required}, request=request)
    db.commit()
    return {"ok": True, "plate": plate_payload(db, plate), "physical_verified": plate.physical_verified}

@api.post("/admin/plates/{plate_id}/confirm-physical")
def confirm_plate_physical(plate_id: int, payload: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    plate = db.scalar(select(Plate).where(Plate.id == plate_id).with_for_update())
    if not plate or not plate.active: raise HTTPException(404, "Placa não encontrada.")
    if plate.availability in {"damaged", "discarded"}: raise HTTPException(409, "Resolva o dano ou descarte antes de confirmar disponibilidade.")
    if plate.review_required: raise HTTPException(409, "Resolva primeiro a pendência técnica da placa (cor/Pantone/identificação).")
    custody = str(payload.get("custody", "in_folder")).strip().lower()
    if custody == "in_folder":
        linked_external = db.execute(select(Item).join(PlateItemLink, PlateItemLink.item_id == Item.id)
                                     .where(PlateItemLink.plate_id == plate.id, PlateItemLink.is_current.is_(True), Item.external_location.is_not(None))).scalars().all()
        if linked_external:
            raise HTTPException(409, "Esta placa está vinculada a um código de frente com localização externa. Confirme a empresa externa ou corrija o vínculo primeiro.")
        folder_id = payload.get("folder_id") or plate.folder_id
        folder = db.get(Folder, int(folder_id)) if folder_id else None
        if not folder or not folder.active: raise HTTPException(422, "Selecione uma pasta ativa para a placa.")
        if plate.folder_id not in (None, folder.id): raise HTTPException(409, "A placa já está vinculada a outro jogo/pasta.")
        plate.folder_id = folder.id; plate.custody = "in_folder"; plate.external_partner = None
    elif custody == "with_clicheria":
        folder_id = payload.get("folder_id") or plate.folder_id
        folder = db.get(Folder, int(folder_id)) if folder_id else None
        if not folder or not folder.active:
            raise HTTPException(422, "A placa precisa ter uma pasta de origem ativa antes de ser marcada fora da pasta.")
        if plate.folder_id not in (None, folder.id):
            raise HTTPException(409, "A placa já está vinculada a outro jogo/pasta.")
        plate.folder_id = folder.id
        plate.custody = "with_clicheria"; plate.external_partner = None
    elif custody == "external":
        partner_raw = str(payload.get("external_partner", "")).strip().upper().replace(" ", "")
        if partner_raw == "ETHOS": partner = "Ethos"
        elif partner_raw in {"KROMIALABEL", "KROMIA_LABEL"}: partner = "KromiaLabel"
        else: raise HTTPException(422, "Informe Ethos ou KromiaLabel.")
        links = db.execute(select(PlateItemLink, Item).join(Item, Item.id == PlateItemLink.item_id)
                           .where(PlateItemLink.plate_id == plate.id, PlateItemLink.is_current.is_(True))).all()
        if not links or any(item.side != "frente" for link, item in links):
            raise HTTPException(409, "Local externo só pode ser confirmado quando todos os vínculos atuais são de frente.")
        if any(item.external_location and item.external_location != partner for link, item in links):
            raise HTTPException(409, "A placa possui códigos vinculados com parceiros externos diferentes.")
        plate.custody = "external"; plate.external_partner = partner
        for _link, linked_item in links:
            linked_item.external_location = partner
    else:
        raise HTTPException(422, "Custódia deve ser in_folder, with_clicheria ou external.")
    plate.physical_verified = True; plate.availability = "available"
    write_audit(db, user=user, action="confirm_physical_plate", entity_type="plate", entity_id=plate.id,
                details={"plate_code": plate.plate_code, "custody": plate.custody, "folder_id": plate.folder_id,
                         "external_partner": plate.external_partner}, request=request)
    db.commit(); db.refresh(plate)
    return {"ok": True, "plate": plate_payload(db, plate)}


@api.get("/admin/users")
def list_users(db: Session = Depends(get_db), user: User = Depends(admin)):
    rows = db.scalars(select(User).order_by(User.full_name)).all()
    return {"users": [{**_user_safe(u), "created_at": _iso_utc(u.created_at), "last_login_at": _iso_utc(u.last_login_at)} for u in rows]}

@api.post("/admin/users", status_code=201)
def create_user(payload: UserCreate, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    username = payload.username.strip().lower()
    if db.scalar(select(User.id).where(func.lower(User.username) == username)): raise HTTPException(409, "Esse usuário já existe.")
    obj = User(username=username, full_name=payload.full_name.strip(), password_hash=hash_password(payload.password), role=payload.role)
    db.add(obj); db.flush()
    write_audit(db, user=user, action="create_user", entity_type="user", entity_id=obj.id, details={"username": obj.username, "role": obj.role}, request=request)
    db.commit(); db.refresh(obj)
    return _user_safe(obj)

@api.patch("/admin/users/{user_id}")
def update_user(user_id: int, payload: UserUpdate, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    obj = db.get(User, user_id)
    if not obj: raise HTTPException(404, "Usuário não encontrado.")
    changes = payload.model_dump(exclude_unset=True)
    if any(field in changes and changes[field] is None for field in ("active", "role", "full_name")):
        raise HTTPException(422, "Ativo, perfil e nome completo não podem ser nulos.")
    if obj.id == user.id and changes.get("active") is False: raise HTTPException(409, "Não é possível desativar a própria conta ativa.")
    if obj.id == user.id and changes.get("role") and changes["role"] != "admin": raise HTTPException(409, "Não é possível rebaixar o perfil da própria conta ADM.")
    if obj.role == "admin" and obj.active and (changes.get("active") is False or (changes.get("role") and changes["role"] != "admin")):
        other_admins = db.scalar(select(func.count(User.id)).where(User.role == "admin", User.active.is_(True), User.id != obj.id)) or 0
        if other_admins == 0:
            raise HTTPException(409, "Mantenha pelo menos um usuário ADM ativo no sistema.")
    for field, value in changes.items(): setattr(obj, field, value.strip() if isinstance(value, str) else value)
    if "active" in changes or "role" in changes: obj.session_version += 1
    write_audit(db, user=user, action="update_user", entity_type="user", entity_id=obj.id, details=changes, request=request)
    db.commit()
    return _user_safe(obj)

@api.post("/admin/users/{user_id}/reset-password")
def reset_user_password(user_id: int, payload: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    target = db.get(User, user_id)
    if not target: raise HTTPException(404, "Usuário não encontrado.")
    password = str(payload.get("password", ""))
    try: target.password_hash = hash_password(password)
    except ValueError as exc: raise HTTPException(422, str(exc)) from exc
    target.session_version += 1
    write_audit(db, user=user, action="reset_password", entity_type="user", entity_id=target.id, request=request)
    db.commit()
    return {"ok": True}

@api.get("/admin/audit")
def audit(limit: int = Query(200, ge=1, le=1000), db: Session = Depends(get_db), user: User = Depends(admin)):
    rows = db.scalars(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(limit)).all()
    return {"events": [{"id": r.id, "actor": r.actor_username, "action": r.action, "entity_type": r.entity_type, "entity_id": r.entity_id, "details": json.loads(r.details_json or "{}"), "created_at": _iso_utc(r.created_at)} for r in rows]}

@api.get("/admin/sequence/folder")
def next_folder_sequence(db: Session = Depends(get_db), user: User = Depends(admin)):
    maximum = db.scalar(select(func.max(Folder.sequence_number))) or 0
    counter = db.scalar(select(SequenceCounter).where(SequenceCounter.name == "folder"))
    if counter is None:
        return {"configured": False, "next_value": None, "current_max": maximum,
                "counter_value": None, "source": "contador persistente não configurado"}
    suggested = _next_available_folder_sequence(db, counter.next_value)
    return {"configured": True, "next_value": suggested, "current_max": maximum,
            "counter_value": counter.next_value,
            "source": "contador persistente; ignora números já reservados sem avançar pelo maior registro"}


@api.post("/admin/sequence/folder/adjust")
def adjust_folder_sequence(payload: SequenceAdjustIn, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    """Ajusta manualmente o contador de sequência de pastas.
    
    Apenas avança o contador; valores presentes no catálogo ou histórico são reservados.
    """
    counter, created = _lock_sequence_counter(db, "folder", with_created=True)
    old_value = None if created else counter.next_value
    if not created and payload.next_value <= counter.next_value:
        raise HTTPException(422, f"O novo valor ({payload.next_value}) deve avançar o contador atual ({counter.next_value}); retrocessos não são permitidos.")
    if payload.next_value in _reserved_folder_sequences(db):
        raise HTTPException(422, f"O número {payload.next_value} já está registrado ou reservado no histórico e não pode ser reutilizado.")
    counter.next_value = payload.next_value
    
    write_audit(db, user=user, action="adjust_folder_sequence", entity_type="sequence", 
                details={"sequence_name": "folder", "old_next_value": old_value,
                         "new_next_value": payload.next_value, "reason": payload.reason}, 
                request=request)
    db.commit()
    
    return {"ok": True, "sequence_name": "folder", "old_next_value": old_value, "new_next_value": payload.next_value}


@api.post("/admin/sequence/plate/adjust")
def adjust_plate_sequence(payload: SequenceAdjustIn, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    """Ajusta manualmente o contador de sequência de clichês."""
    if db.scalar(select(SequenceCounter.id).where(SequenceCounter.name == "plate")) is None:
        raise HTTPException(409, "Importe primeiro a sequência de Cliches.xlsx; a identidade pontuada da placa não informa o próximo NÚMERO.")
    counter = _lock_sequence_counter(db, "plate")
    old_value = counter.next_value
    if payload.next_value <= old_value:
        raise HTTPException(422, f"O novo valor ({payload.next_value}) deve avançar o contador atual ({old_value}); retrocessos ou reutilizações não são permitidos.")
    counter.next_value = payload.next_value
    
    write_audit(db, user=user, action="adjust_plate_sequence", entity_type="sequence", 
                details={"sequence_name": "plate", "old_next_value": old_value, 
                         "new_next_value": payload.next_value, "reason": payload.reason}, 
                request=request)
    db.commit()
    
    return {"ok": True, "sequence_name": "plate", "old_next_value": old_value, "new_next_value": payload.next_value}


@api.get("/admin/sequence/plate")
def get_plate_sequence(db: Session = Depends(get_db), user: User = Depends(admin)):
    counter = db.scalar(select(SequenceCounter).where(SequenceCounter.name == "plate"))
    return {"configured": bool(counter), "next_value": counter.next_value if counter else None,
            "note": "Sequência simples importada de Cliches.xlsx; não monta a identidade completa pontuada da ficha."}

@api.post("/admin/sequence/plate/reserve")
def reserve_plate_sequence(request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    reserved, next_value = _reserve_next_plate_sequence_number(db)
    write_audit(db, user=user, action="reserve_plate_sequence", entity_type="sequence", details={"reserved": reserved, "next_value": next_value}, request=request)
    db.commit()
    return {"reserved_number": reserved, "next_value": next_value}

@api.post("/integrations/cliches/import")
async def import_cliches(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(admin)):
    raw = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(raw) > settings.max_upload_mb * 1024 * 1024: raise HTTPException(413, "Arquivo excede o limite permitido.")
    return import_cliches_sequence(db, raw, file.filename or "Cliches.xlsx", user, request)


@api.post("/admin/sequence/import")
async def import_sequence_legacy(user: User = Depends(admin)):
    raise HTTPException(410, "Importação genérica descontinuada. Use a integração específica de Cliches.xlsx.")


@api.get("/admin/imports")
def list_import_batches(limit: int = Query(100, ge=1, le=500), source_kind: str = Query("", max_length=30), db: Session = Depends(get_db), user: User = Depends(admin)):
    if source_kind and source_kind not in {"dbftp", "cliches"}:
        raise HTTPException(422, "Tipo de importação inválido.")
    stmt = select(ImportBatch)
    if source_kind:
        stmt = stmt.where(ImportBatch.source_kind == source_kind)
    rows = db.scalars(stmt.order_by(desc(ImportBatch.created_at), desc(ImportBatch.id)).limit(limit)).all()
    return {"imports": [{"id": r.id, "source_kind": r.source_kind, "filename": r.filename, "sha256": r.sha256,
                         "row_count": r.row_count, "imported_count": r.imported_count, "conflict_count": r.conflict_count,
                         "summary": json.loads(r.summary_json or "{}"), "created_at": _iso_utc(r.created_at)} for r in rows]}


@api.get("/admin/import-issues")
def list_import_issues(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
                       severity: str = "", resolved: bool = False,
                       db: Session = Depends(get_db), user: User = Depends(admin)):
    stmt = select(ImportIssue).where(ImportIssue.resolved_at.is_(None) if not resolved else ImportIssue.resolved_at.is_not(None))
    if severity in {"info", "warning", "error"}: stmt = stmt.where(ImportIssue.severity == severity)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(stmt.order_by(desc(ImportIssue.created_at), desc(ImportIssue.id)).offset(offset).limit(limit)).all()
    batch_ids = {issue.import_batch_id for issue in rows}
    source_ids = {issue.source_record_id for issue in rows if issue.source_record_id}
    batches = {b.id: b for b in db.scalars(select(ImportBatch).where(ImportBatch.id.in_(batch_ids))).all()} if batch_ids else {}
    sources = {s.id: s for s in db.scalars(select(SourceRecord).where(SourceRecord.id.in_(source_ids))).all()} if source_ids else {}
    results = []
    for issue in rows:
        batch = batches.get(issue.import_batch_id)
        source = sources.get(issue.source_record_id) if issue.source_record_id else None
        results.append({"id": issue.id, "batch_id": issue.import_batch_id, "source_kind": batch.source_kind if batch else None,
                        "filename": batch.filename if batch else None, "source_sheet": source.source_sheet if source else None,
                        "source_row_number": source.source_row_number if source else None, "issue_type": issue.issue_type,
                        "severity": issue.severity, "message": issue.message, "details": json.loads(issue.details_json or "{}"),
                        "resolved_at": _iso_utc(issue.resolved_at),
                        "resolution_note": issue.resolution_note, "created_at": _iso_utc(issue.created_at)})
    return {"total": total, "returned": len(results), "limit": limit, "offset": offset, "issues": results}


@api.post("/admin/import-issues/{issue_id}/resolve")
def resolve_import_issue(issue_id: int, payload: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin)):
    issue = db.get(ImportIssue, issue_id)
    if not issue: raise HTTPException(404, "Pendência de importação não encontrada.")
    note = str(payload.get("resolution_note", "")).strip()
    if len(note) < 5: raise HTTPException(422, "Informe uma justificativa de pelo menos cinco caracteres.")
    issue.resolved_at = datetime.now(timezone.utc); issue.resolved_by_id = user.id; issue.resolution_note = note
    write_audit(db, user=user, action="resolve_import_issue", entity_type="import_issue", entity_id=issue.id,
                details={"issue_type": issue.issue_type, "resolution_note": note}, request=request)
    db.commit()
    return {"ok": True, "issue_id": issue.id, "resolved_at": _iso_utc(issue.resolved_at)}

@api.post("/integrations/dbftp/preview")
async def preview_catalog_import(file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(admin)):
    raw = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(raw) > settings.max_upload_mb * 1024 * 1024: raise HTTPException(413, "Arquivo excede o limite permitido.")
    return preview_dbftp_import(db, raw, file.filename or "DBFTP.xlsx")

@api.post("/integrations/dbftp/import")
async def import_catalog(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(admin)):
    raw = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(raw) > settings.max_upload_mb * 1024 * 1024: raise HTTPException(413, "Arquivo excede o limite permitido.")
    actual_hash = hashlib.sha256(raw).hexdigest()
    approved_hash = request.headers.get("x-sync-approved-sha256", "")
    if not approved_hash or not hmac.compare_digest(actual_hash, approved_hash):
        raise HTTPException(409, "Importação bloqueada: faça a prévia do arquivo e autorize a aplicação antes de importar.")
    return import_dbftp(db, raw, file.filename or "DBFTP.xlsx", user, request)

@api.post("/integrations/dbftp/export-preview")
async def preview_dbftp_export(file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(admin)):
    raw = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(raw) > settings.max_upload_mb * 1024 * 1024: raise HTTPException(413, "Arquivo excede o limite permitido.")
    _, summary = build_dbftp_copy(db, raw)
    return {"sha256": hashlib.sha256(raw).hexdigest(), "filename": file.filename or "DBFTP.xlsx",
            **summary, "note": "Prévia somente leitura. O original não foi alterado."}

@api.post("/integrations/dbftp/export-copy")
async def export_dbftp_copy(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(admin)):
    raw = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(raw) > settings.max_upload_mb * 1024 * 1024: raise HTTPException(413, "Arquivo excede o limite permitido.")
    actual_hash = hashlib.sha256(raw).hexdigest()
    approved_hash = request.headers.get("x-sync-approved-sha256", "")
    if not approved_hash or not hmac.compare_digest(actual_hash, approved_hash):
        raise HTTPException(409, "Exportação bloqueada: faça a prévia do DBFTP e autorize a geração da cópia.")
    data, summary = build_dbftp_copy(db, raw)
    write_audit(db, user=user, action="dbftp_export_copy", entity_type="integration", details=summary, request=request)
    db.commit()
    raw_stem = (file.filename or "DBFTP.xlsx").rsplit(".", 1)[0]
    utf8_filename = f"{raw_stem}_ATUALIZADO_CLICHE_CONTROL.xlsx".replace('"', "")
    ascii_stem = re.sub(r"[^A-Za-z0-9._-]", "_", raw_stem) or "DBFTP"
    ascii_filename = f"{ascii_stem}_ATUALIZADO_CLICHE_CONTROL.xlsx"
    ambiguous_count = int(summary.get("ambiguous_rows_count", 0))
    disposition = f"attachment; filename=\"{ascii_filename}\"; filename*=UTF-8''{quote(utf8_filename)}"
    return StreamingResponse(BytesIO(data), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": disposition, "X-DBFTP-Updated-Rows": str(summary["updated_rows"]), "X-DBFTP-Ambiguous-Rows": str(ambiguous_count)})
