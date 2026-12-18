from collections import defaultdict
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models import Item, ItemCorrection, Folder, FolderItem, Plate, PlateItemLink, Defect
from app.services.identity import normalize_code, is_product_code, pair_code_for


def _is_operational_code(code: str) -> bool:
    """Compatibility marker for the common 37 prefix, not the item's identity."""
    return is_product_code(code)


def folder_payloads(db: Session, folders: list[Folder]):
    if not folders:
        return []
    folder_ids = [f.id for f in folders]
    item_rows = db.execute(
        select(FolderItem.folder_id, Item)
        .join(Item, Item.id == FolderItem.item_id)
        .where(FolderItem.folder_id.in_(folder_ids))
        .order_by(Item.code)
    ).all()
    codes_by_folder = {}
    item_id_by_code = {}
    for folder_id, item in item_rows:
        item_id_by_code[item.code] = item.id
        op_code = item.code if _is_operational_code(item.code) else None
        codes_by_folder.setdefault(folder_id, []).append({
            "code": item.code,
            "side": item.side,
            "external_location": item.external_location,
            "machine_location": None,
            "display_location": item.external_location or next(f.address for f in folders if f.id == folder_id),
            "item_code": item.code,
            "is_item_code": True,
            "is_product_code": _is_operational_code(item.code),
            "product_code": item.code if _is_operational_code(item.code) else None,
            "is_operational_code": _is_operational_code(item.code),
            "operational_code": op_code,
            "cut_code": item.cut_code,
            "print_code": item.print_code,
            "gar": item.gar,
            "previous_code": item.previous_code,
            "project_code": item.project_code,
        })

    item_ids = list({item.id for _, item in item_rows})
    machine_rows = db.execute(
        select(ItemCorrection.item_id, ItemCorrection.override_value).where(
            ItemCorrection.item_id.in_(item_ids),
            ItemCorrection.field_name == "machine_location",
        )
    ).all() if item_ids else []
    machine_by_item = {item_id: value for item_id, value in machine_rows}
    for folder_codes in codes_by_folder.values():
        for item_code in folder_codes:
            item_code["machine_location"] = machine_by_item.get(item_id_by_code[item_code["code"]])

    plate_rows = db.execute(
        select(Plate.folder_id, Plate.availability, Plate.custody, func.count(Plate.id))
        .where(Plate.folder_id.in_(folder_ids), Plate.active.is_(True))
        .group_by(Plate.folder_id, Plate.availability, Plate.custody)
    ).all()
    stats = {}
    for folder_id, availability, custody, count in plate_rows:
        bucket = stats.setdefault(folder_id, {"plate_count": 0, "available_count": 0, "damaged_count": 0, "with_clicheria_count": 0, "unverified_count": 0})
        bucket["plate_count"] += count
        if availability == "unverified": bucket["unverified_count"] += count
        if availability == "available": bucket["available_count"] += count
        if availability == "damaged": bucket["damaged_count"] += count
        if custody == "with_clicheria": bucket["with_clicheria_count"] += count

    return [{
        "id": f.id,
        "sequence_number": f.sequence_number,
        "cabinet": f.cabinet,
        "drawer": f.drawer,
        "address": f.address,
        "active": f.active,
        "notes": f.notes,
        "physical_verified": f.physical_verified,
        "codes": codes_by_folder.get(f.id, []),
        **stats.get(f.id, {"plate_count": 0, "available_count": 0, "damaged_count": 0, "with_clicheria_count": 0, "unverified_count": 0}),
    } for f in folders]


def folder_payload(db: Session, folder: Folder):
    payload = folder_payloads(db, [folder])[0]
    link_rows = db.execute(
        select(PlateItemLink.plate_id, Item.code)
        .join(Item, Item.id == PlateItemLink.item_id)
        .join(FolderItem, FolderItem.item_id == Item.id)
        .join(Plate, Plate.id == PlateItemLink.plate_id)
        .where(
            FolderItem.folder_id == folder.id,
            PlateItemLink.is_current.is_(True),
            Plate.active.is_(True),
        )
    ).all()
    codes_by_plate = defaultdict(set)
    for plate_id, code in link_rows:
        codes_by_plate[plate_id].add(code)
    plates = db.scalars(select(Plate).where(Plate.id.in_(codes_by_plate))).all() if codes_by_plate else []
    plate_payload_by_id = {item["id"]: item for item in plate_payloads(db, plates)}
    payload["technical_plates"] = [
        {**plate_payload_by_id[plate_id], "used_by_codes": sorted(codes)}
        for plate_id, codes in sorted(
            codes_by_plate.items(),
            key=lambda entry: plate_payload_by_id[entry[0]]["plate_code"],
        )
    ]
    return payload


def plate_payloads(db: Session, plates: list[Plate]):
    if not plates:
        return []
    plate_ids = [p.id for p in plates]
    links_by_plate = {}
    link_rows = db.execute(
        select(PlateItemLink, Item)
        .join(Item, Item.id == PlateItemLink.item_id)
        .where(PlateItemLink.plate_id.in_(plate_ids), PlateItemLink.is_current.is_(True))
        .order_by(Item.code)
    ).all()
    for link, item in link_rows:
        op_code = item.code if _is_operational_code(item.code) else None
        links_by_plate.setdefault(link.plate_id, []).append({
            "code": item.code,
            "side": item.side,
            "position": link.position,
            "color": link.color_snapshot,
            "pantone": link.pantone_snapshot,
            "external_location": item.external_location,
            "item_code": item.code,
            "is_item_code": True,
            "is_product_code": _is_operational_code(item.code),
            "product_code": item.code if _is_operational_code(item.code) else None,
            "is_operational_code": _is_operational_code(item.code),
            "operational_code": op_code,
            "cut_code": item.cut_code,
            "print_code": item.print_code,
            "gar": item.gar,
            "previous_code": item.previous_code,
            "project_code": item.project_code,
        })

    folder_ids = {p.folder_id for p in plates if p.folder_id is not None}
    folders = {f.id: f for f in db.scalars(select(Folder).where(Folder.id.in_(folder_ids))).all()} if folder_ids else {}
    defect_rows = db.execute(
        select(Defect.plate_id, func.count(Defect.id))
        .where(Defect.plate_id.in_(plate_ids), Defect.status == "open")
        .group_by(Defect.plate_id)
    ).all()
    defects = dict(defect_rows)

    results = []
    for plate in plates:
        folder = folders.get(plate.folder_id)
        physical_location = plate.external_partner if plate.custody == "external" else (
            "Clicheria" if plate.custody == "with_clicheria" else (
                folder.address if folder and plate.custody == "in_folder" else None
            )
        )
        results.append({
            "id": plate.id,
            "plate_code": plate.plate_code,
            "color": plate.color or "Cor pendente",
            "review_required": plate.review_required,
            "review_note": plate.review_note,
            "pantone": plate.pantone,
            "folder_id": plate.folder_id,
            "folder_address": physical_location,
            "game_folder_address": folder.address if folder else None,
            "custody": plate.custody,
            "external_partner": plate.external_partner,
            "availability": plate.availability,
            "physical_verified": plate.physical_verified,
            "is_available": plate.availability == "available" and plate.physical_verified,
            "version_root": plate.version_root,
            "predecessor_id": plate.predecessor_id,
            "open_defects": defects.get(plate.id, 0),
            "items": links_by_plate.get(plate.id, []),
        })
    return results


def plate_payload(db: Session, plate: Plate):
    return plate_payloads(db, [plate])[0]

def next_version_code(old_code: str) -> str:
    parts = old_code.split(".")
    if len(parts) >= 2 and parts[-1].isdigit():
        parts[-1] = str(int(parts[-1]) + 1).zfill(len(parts[-1]))
        return ".".join(parts)
    return old_code + ".02"

def get_item_or_404(db: Session, code: str) -> Item:
    normalized = normalize_code(code) or str(code).strip().upper()
    item = db.scalar(select(Item).where(Item.code == normalized, Item.active.is_(True)))
    if not item:
        raise HTTPException(404, f"Código {code} não encontrado. Importe/atualize o cadastro DBFTP antes de vincular.")
    return item


def resolve_folder_item_group(db: Session, codes: list[str]) -> tuple[list[Item], list[dict]]:
    items_by_id = {}
    for code in dict.fromkeys(codes):
        item = get_item_or_404(db, code)
        items_by_id[item.id] = item

    while True:
        pair_codes = {
            paired_code for item in items_by_id.values()
            if (paired_code := pair_code_for(item.code))
        }
        if pair_codes:
            for item in db.scalars(select(Item).where(Item.code.in_(pair_codes))).all():
                items_by_id.setdefault(item.id, item)

        item_ids = list(items_by_id)
        plate_rows = db.execute(
            select(PlateItemLink.item_id, PlateItemLink.plate_id)
            .join(Plate, Plate.id == PlateItemLink.plate_id)
            .where(
                PlateItemLink.item_id.in_(item_ids),
                PlateItemLink.is_current.is_(True),
                Plate.active.is_(True),
            )
        ).all()
        plate_ids_by_item = defaultdict(set)
        for item_id, plate_id in plate_rows:
            plate_ids_by_item[item_id].add(plate_id)
        complete_plate_sets = {
            frozenset(plate_ids)
            for plate_ids in plate_ids_by_item.values()
            if plate_ids
        }
        plate_ids = set().union(*complete_plate_sets) if complete_plate_sets else set()
        if not plate_ids:
            break

        candidates = db.scalars(
            select(Item)
            .join(PlateItemLink, PlateItemLink.item_id == Item.id)
            .join(Plate, Plate.id == PlateItemLink.plate_id)
            .where(
                PlateItemLink.plate_id.in_(plate_ids),
                PlateItemLink.is_current.is_(True),
                Plate.active.is_(True),
                Item.active.is_(True),
            )
            .distinct()
        ).all()
        candidate_ids = [item.id for item in candidates]
        candidate_plate_rows = db.execute(
            select(PlateItemLink.item_id, PlateItemLink.plate_id)
            .join(Plate, Plate.id == PlateItemLink.plate_id)
            .where(
                PlateItemLink.item_id.in_(candidate_ids),
                PlateItemLink.is_current.is_(True),
                Plate.active.is_(True),
            )
        ).all() if candidate_ids else []
        candidate_plate_sets = defaultdict(set)
        for item_id, plate_id in candidate_plate_rows:
            candidate_plate_sets[item_id].add(plate_id)
        matching_items = [
            item for item in candidates
            if frozenset(candidate_plate_sets[item.id]) in complete_plate_sets
            and item.id not in items_by_id
        ]
        if not matching_items:
            break
        for item in matching_items:
            items_by_id[item.id] = item

    final_plate_rows = db.execute(
        select(PlateItemLink.item_id, PlateItemLink.plate_id)
        .join(Plate, Plate.id == PlateItemLink.plate_id)
        .where(
            PlateItemLink.item_id.in_(list(items_by_id)),
            PlateItemLink.is_current.is_(True),
            Plate.active.is_(True),
        )
    ).all()
    final_plate_ids_by_item = defaultdict(set)
    for item_id, plate_id in final_plate_rows:
        final_plate_ids_by_item[item_id].add(plate_id)
    final_plate_sets = defaultdict(set)
    for item_id, plate_ids in final_plate_ids_by_item.items():
        if plate_ids:
            final_plate_sets[frozenset(plate_ids)].add(item_id)
    shared_plate_ids = set().union(*final_plate_sets) if final_plate_sets else set()
    shared_plates = {
        plate.id: plate
        for plate in db.scalars(select(Plate).where(Plate.id.in_(shared_plate_ids))).all()
    } if shared_plate_ids else {}
    shared_plate_groups = [
        {
            "codes": sorted(items_by_id[item_id].code for item_id in item_ids),
            "plates": [
                {
                    "plate_code": shared_plates[plate_id].plate_code,
                    "color": shared_plates[plate_id].color,
                }
                for plate_id in sorted(
                    plate_set,
                    key=lambda value: shared_plates[value].plate_code,
                )
            ],
        }
        for plate_set, item_ids in final_plate_sets.items()
        if len(item_ids) > 1
    ]
    shared_plate_groups.sort(key=lambda group: group["codes"])
    return list(items_by_id.values()), shared_plate_groups
