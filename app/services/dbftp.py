from __future__ import annotations

import hashlib
import json
import re
import posixpath
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape as xml_escape
from collections import defaultdict, Counter
from datetime import date, datetime
from pathlib import Path
from io import BytesIO
from typing import Any

from fastapi import HTTPException
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from sqlalchemy import select, func, insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import (
    Item, ItemCorrection, ITEM_DBFTP_FIELDS, Plate, PlateItemLink, Folder, FolderItem, SequenceCounter,
    ImportBatch, SourceRecord, TechnicalReference, ImportIssue, Movement, MovementBatch,
)
from app.services.audit import write_audit
from app.services.identity import normalize_code, pair_code_for, code_side, is_product_code, is_cut_code


def _clean(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        text = str(int(value))
    else:
        text = str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        text = text[:-2]
    return text or None


def _apply_dbftp_item_values(item: Item, data: dict, corrections: dict[tuple[int, str], ItemCorrection]) -> None:
    for field_name in ITEM_DBFTP_FIELDS:
        value = data.get(field_name)
        correction = corrections.get((item.id, field_name))
        if correction:
            correction.source_value = value
            setattr(item, field_name, correction.override_value)
        else:
            setattr(item, field_name, value)


def _json_value(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def _row_payload(headers: list[str], values: tuple[Any, ...]) -> str:
    cells = []
    for idx, value in enumerate(values):
        if value is None:
            continue
        cells.append({
            "column": get_column_letter(idx + 1),
            "header": headers[idx] if idx < len(headers) else None,
            "value": _json_value(value),
        })
    return json.dumps(cells, ensure_ascii=False, separators=(",", ":"))


def _header_indexes(ws) -> dict[str, int]:
    result = {}
    first_row = next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ())
    for idx, value in enumerate(first_row, start=1):
        if value is not None:
            key = re.sub(r"\s+", " ", str(value).strip()).upper()
            # Repeated headings (e.g. Nº PANTONE x10) are accessed positionally.
            result.setdefault(key, idx)
    if "CÓDIGO" not in result:
        raise HTTPException(422, "A aba DBFTP precisa conter a coluna CÓDIGO.")
    return result


def _reference_class(value: str | None) -> str:
    raw = (value or "").strip()
    normalized = raw.upper().replace(" ", "")
    if not raw or normalized in {"-", "N/A", "NA", "S/N", "SN", "N.D.", "ND"}:
        return "placeholder"
    if "ROLO APLICADOR" in raw.upper():
        return "component"
    if "/" in raw or "\\" in raw:
        return "composite"
    # These forms are observed as plate identifiers in the DBFTP: P.123,
    # P.123.01.01, 123, 123.01 and 123.01.01. Other text is kept as a reference.
    if re.fullmatch(r"(?:P\.)?\d+(?:\.\d+)*", normalized):
        return "plate_candidate"
    return "unclassified"


def _partner(value: str | None) -> str | None:
    text = (value or "").strip().upper()
    if "KROMIALABEL" in text:
        return "KromiaLabel"
    if "ETHOS" in text:
        return "Ethos"
    return None


def _parse_inventory_location(value: str | None) -> tuple[str, str, str, str] | None:
    """Parse only location formats observed in INVENTÁRIO CLICHÊ."""
    partner = _partner(value)
    if partner:
        return ("external", partner, "", "")
    text = re.sub(r"\s+", " ", (value or "").strip())
    match = re.fullmatch(r"(\d+)\s*-\s*([A-Za-z]+)\s*(\d+)(?:\s*\([^)]*\))?", text)
    if not match:
        return None
    sequence, cabinet, drawer = match.groups()
    return ("internal", str(int(sequence)), cabinet.upper(), str(int(drawer)))


def _inventory_location_index(rows_by_code: dict[str, list[tuple[str | None, int]]]):
    locations_by_code = {}
    code_conflicts = []
    for code, rows in rows_by_code.items():
        candidates = [(location, row_number) for value, row_number in rows
                      if (location := _parse_inventory_location(value)) is not None]
        unique_locations = {location for location, _ in candidates}
        if len(unique_locations) > 1:
            code_conflicts.append({
                "code": code,
                "rows": [row_number for _, row_number in candidates],
                "locations": [list(location) for location in sorted(unique_locations)],
            })
        elif unique_locations:
            locations_by_code[code] = next(iter(unique_locations))

    locations_by_sequence = defaultdict(set)
    codes_by_sequence = defaultdict(set)
    for code, location in locations_by_code.items():
        if location[0] == "internal":
            locations_by_sequence[location[1]].add((location[2], location[3]))
            codes_by_sequence[location[1]].add(code)

    conflicting_sequences = {
        sequence: sorted(locations)
        for sequence, locations in locations_by_sequence.items()
        if len(locations) > 1
    }
    blocked_codes = {conflict["code"] for conflict in code_conflicts}
    sequence_conflicts = []
    for sequence, locations in sorted(conflicting_sequences.items(), key=lambda entry: int(entry[0])):
        codes = sorted(codes_by_sequence[sequence])
        blocked_codes.update(codes)
        sequence_conflicts.append({
            "sequence": sequence,
            "locations": [list(location) for location in locations],
            "codes": codes,
        })

    resolved = {
        code: location for code, location in locations_by_code.items()
        if code not in blocked_codes
    }
    return resolved, blocked_codes, code_conflicts, sequence_conflicts


def _invalidate_item_plate_locations(db: Session, item_id: int) -> None:
    plates = db.scalars(
        select(Plate).join(PlateItemLink, PlateItemLink.plate_id == Plate.id)
        .where(
            PlateItemLink.item_id == item_id,
            PlateItemLink.is_current.is_(True),
            Plate.active.is_(True),
        ).distinct()
    ).all()
    for plate in plates:
        plate.custody = "unknown"
        plate.external_partner = None
        plate.availability = "unverified"
        plate.physical_verified = False


def _add_issue(db: Session, batch_id: int, issue_type: str, message: str,
               source_record_id: int | None = None, severity: str = "warning",
               details: dict | None = None):
    db.add(ImportIssue(
        import_batch_id=batch_id,
        source_record_id=source_record_id,
        issue_type=issue_type,
        severity=severity,
        message=message,
        details_json=json.dumps(details or {}, ensure_ascii=False, default=str),
    ))


def _load_xlsx(raw: bytes):
    try:
        # Formulas and original cell values are retained in snapshots. Columns used
        # for identifiers and technical references are source values, not formulas.
        return load_workbook(BytesIO(raw), read_only=True, data_only=True)
    except Exception as exc:
        raise HTTPException(400, "Arquivo XLSX inválido ou não suportado.") from exc


def _iter_nonempty_rows(ws, min_row: int, max_col: int, blank_run_limit: int = 100):
    """Iterate a normal contiguous XLSX data region without scanning million-row formatting tails."""
    blank_run = 0
    seen_data = False
    for row_number, row in enumerate(ws.iter_rows(min_row=min_row, max_col=max_col, values_only=True), start=min_row):
        if any(value is not None and str(value).strip() for value in row):
            seen_data = True
            blank_run = 0
            yield row_number, row
        else:
            if seen_data:
                blank_run += 1
                if blank_run >= blank_run_limit:
                    break

def _store_source_snapshot(source_kind: str, file_hash: str, filename: str, raw: bytes) -> str:
    """Persist the exact uploaded workbook in private storage, addressed by SHA-256."""
    root = Path(settings.upload_dir).resolve() / "source-snapshots" / source_kind
    root.mkdir(parents=True, exist_ok=True)
    target = root / f"{file_hash}.xlsx"
    if not target.exists():
        target.write_bytes(raw)
    return str(target)



def preview_dbftp_import(db: Session, raw: bytes, filename: str):
    """Compare a DBFTP workbook with the current catalogue without writing anything."""
    file_hash = hashlib.sha256(raw).hexdigest()
    prior = db.scalar(select(ImportBatch).where(
        ImportBatch.source_kind == "dbftp", ImportBatch.sha256 == file_hash
    ).order_by(ImportBatch.id.desc()))
    wb = _load_xlsx(raw)
    if "DBFTP" not in wb.sheetnames:
        wb.close(); raise HTTPException(400, "A aba DBFTP não foi encontrada.")
    ws = wb["DBFTP"]
    headers = _header_indexes(ws)
    required = {"CÓDIGO", "1ª COR"}
    if not required.issubset(headers):
        wb.close(); raise HTTPException(422, "A aba DBFTP precisa conter as colunas CÓDIGO e 1ª COR.")
    header_row = list(next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ()))
    header_names = [str(x).strip() if x is not None else "" for x in header_row]
    col = lambda name: headers.get(name.upper())
    field_map = {
        "description": ("ITEM", "description"),
        "cut_code": ("CÓDIGO CORTE", "cut_code"),
        "client": ("CLIENTE", "client"),
        "supplier": ("FORNECEDOR", "supplier"),
        "gar": ("GAR", "gar"),
        "print_code": ("CÓDIGO IMPRESSÃO", "print_code"),
        "previous_code": ("CÓD. ANTERIOR", "previous_code"),
        "project_code": ("CÓDIGO DE PROJETO (PRODOC)", "project_code"),
        "item_type": ("TIPO", "item_type"),
        "source_status": ("STATUS", "source_status"),
        "source_situation": ("SITUAÇÃO", "source_situation"),
        "source_inventory_raw": ("INVENTÁRIO CLICHÊ", "inventory"),
    }
    grouped = defaultdict(list)
    source_rows = 0
    technical_positions = 0
    first_color_col = col("1ª COR")
    for row_number, row in _iter_nonempty_rows(ws, min_row=2, max_col=ws.max_column):
        code = normalize_code(row[col("CÓDIGO") - 1] if col("CÓDIGO") else None)
        if not code:
            continue
        source_rows += 1
        for position in range(10):
            base = first_color_col - 1 + position * 6
            values = list(row[base:base + 6]); values += [None] * (6-len(values))
            if any(_clean(v) for v in values): technical_positions += 1
        item_data = {attr: _clean(row[headers[source_name.upper()] - 1]) if source_name.upper() in headers and headers[source_name.upper()] - 1 < len(row) else None
                     for attr, (source_name, _) in field_map.items()}
        row_hash = hashlib.sha256(_row_payload(header_names, row).encode("utf-8")).hexdigest()
        grouped[code].append((row_hash, item_data, row_number))
    inventory_locations, inventory_location_blocked_codes, inventory_code_conflicts, inventory_sequence_conflicts = (
        _inventory_location_index({
            code: [(item_data.get("source_inventory_raw"), row_number)
                   for _, item_data, row_number in candidates]
            for code, candidates in grouped.items()
        })
    )
    address_rows = 0
    address_conflicts = 0
    incoming_addresses = defaultdict(set)
    incoming_address_entries = defaultdict(list)
    incoming_folder_locations = defaultdict(set)
    incoming_folder_entries = defaultdict(list)
    unclassified_address_codes = set()
    incomplete_folder_addresses = []
    address_rows_without_code = []
    if "ENDEREÇO" in wb.sheetnames:
        aw = wb["ENDEREÇO"]
        ah = [str(x).strip() if x is not None else "" for x in next(aw.iter_rows(min_row=1, max_row=1, values_only=True), ())]
        amap = {re.sub(r"\s+", " ", h).upper(): i for i, h in enumerate(ah) if h}
        needed = {"CÓDIGO", "SEQ.", "ARMÁRIO", "GAVETA"}
        if not needed.issubset(amap):
            wb.close(); raise HTTPException(422, "A aba ENDEREÇO não contém CÓDIGO, SEQ., ARMÁRIO e GAVETA.")
        for row_number, row in _iter_nonempty_rows(aw, min_row=2, max_col=max(amap.values())+1):
            address_rows += 1
            raw_code = row[amap["CÓDIGO"]] if amap["CÓDIGO"] < len(row) else None
            code = normalize_code(raw_code)
            seq = _clean(row[amap["SEQ."]] if amap["SEQ."] < len(row) else None)
            cab = _clean(row[amap["ARMÁRIO"]] if amap["ARMÁRIO"] < len(row) else None)
            draw = _clean(row[amap["GAVETA"]] if amap["GAVETA"] < len(row) else None)
            if not code:
                address_rows_without_code.append({
                    "source_code": _clean(raw_code), "sequence": seq,
                    "cabinet": cab, "drawer": draw, "row": row_number,
                })
                continue
            if seq and seq.isdigit() and (not cab or not draw):
                incomplete_folder_addresses.append({
                    "code": code, "sequence": str(int(seq)), "cabinet": cab,
                    "drawer": draw, "row": row_number,
                })
            if seq and seq.isdigit():
                sequence = str(int(seq))
                location = ((cab or "").upper(), draw or "")
                incoming_folder_locations[sequence].add(location)
                incoming_folder_entries[sequence].append({
                    "code": code, "row": row_number, "location": list(location),
                })
            if seq and seq.isdigit() and cab and draw:
                signature = ("internal", str(int(seq)), cab.upper(), draw)
            else:
                partner = _partner(seq)
                if partner:
                    signature = ("external", partner.upper(), "", "")
                else:
                    signature = ("unclassified", seq or "", cab or "", draw or "")
                    unclassified_address_codes.add(code)
            incoming_addresses[code].add(signature)
            incoming_address_entries[code].append({
                "row": row_number, "address": list(signature),
            })
    inventory_location_overrides = []
    inventory_authoritative_codes = set()
    for code, location in inventory_locations.items():
        inventory_authoritative_codes.add(code)
        structured_locations = incoming_addresses.get(code, set())
        if structured_locations != {location}:
            inventory_location_overrides.append({
                "code": code,
                "inventory_location": list(location),
                "structured_locations": [list(address) for address in sorted(structured_locations)],
            })
        source_row = next((row_number for _, item_data, row_number in grouped[code]
                           if _parse_inventory_location(item_data.get("source_inventory_raw")) == location), None)
        incoming_addresses[code] = {location}
        incoming_address_entries[code] = [{
            "code": code, "row": source_row, "address": list(location), "source": "INVENTÁRIO CLICHÊ",
        }]
    for sequence, entries in list(incoming_folder_entries.items()):
        remaining = [entry for entry in entries if entry["code"] not in inventory_authoritative_codes
                     and entry["code"] not in inventory_location_blocked_codes]
        if remaining:
            incoming_folder_entries[sequence] = remaining
        else:
            incoming_folder_entries.pop(sequence)
    incomplete_folder_addresses = [
        entry for entry in incomplete_folder_addresses
        if entry["code"] not in inventory_authoritative_codes
        and entry["code"] not in inventory_location_blocked_codes
    ]
    unclassified_address_codes.difference_update(inventory_authoritative_codes)
    unclassified_address_codes.difference_update(inventory_location_blocked_codes)
    for code, location in inventory_locations.items():
        if location[0] == "internal":
            incoming_folder_entries[location[1]].append({
                "code": code, "row": incoming_address_entries[code][0]["row"],
                "location": [location[2], location[3]], "source": "INVENTÁRIO CLICHÊ",
            })
    inventory_authoritative_sequences = {
        location[1]: (location[2], location[3])
        for location in inventory_locations.values() if location[0] == "internal"
    }
    for sequence, authoritative_location in inventory_authoritative_sequences.items():
        for entry in incoming_folder_entries.get(sequence, []):
            if tuple(entry["location"]) == authoritative_location:
                continue
            entry["location"] = list(authoritative_location)
            entry["source"] = "INVENTÁRIO CLICHÊ"
            code = entry["code"]
            inventory_authoritative_codes.add(code)
            previous = incoming_addresses.get(code, set())
            incoming_addresses[code] = {
                ("internal", sequence, *authoritative_location)
                if address[0] == "internal" and address[1] == sequence
                or address[0] == "unclassified" and address[1] == sequence else address
                for address in previous
            }
            for address_entry in incoming_address_entries.get(code, []):
                address = address_entry.get("address", [])
                if (address and address[0] in {"internal", "unclassified"}
                        and address[1] == sequence):
                    address_entry["address"] = ["internal", sequence, *authoritative_location]
                    address_entry["source"] = "INVENTÁRIO CLICHÊ"
            if not any(override["code"] == code for override in inventory_location_overrides):
                inventory_location_overrides.append({
                    "code": code,
                    "inventory_location": ["internal", sequence, *authoritative_location],
                    "structured_locations": [list(address) for address in sorted(previous)],
                })
    sequence_authoritative_codes = {
        entry["code"] for sequence, entries in incoming_folder_entries.items()
        if sequence in inventory_authoritative_sequences for entry in entries
    }
    incomplete_folder_addresses = [
        entry for entry in incomplete_folder_addresses
        if entry["sequence"] not in inventory_authoritative_sequences
    ]
    unclassified_address_codes.difference_update(sequence_authoritative_codes)
    incoming_folder_locations = defaultdict(set)
    for sequence, entries in incoming_folder_entries.items():
        for entry in entries:
            incoming_folder_locations[sequence].add(tuple(entry["location"]))
    for code in inventory_location_blocked_codes:
        incoming_addresses.pop(code, None)
        incoming_address_entries.pop(code, None)

    address_conflict_samples = [
        {
            "code": code,
            "entry_count": len(entries),
            "source_entries": entries[:8],
        }
        for code, entries in incoming_address_entries.items()
        if len(incoming_addresses[code]) > 1
    ]
    address_conflicts = len(address_conflict_samples)
    folder_sequence_location_conflicts = {
        sequence: sorted(locations)
        for sequence, locations in incoming_folder_locations.items()
        if len(locations) > 1
    }
    wb.close()

    existing = {x.code: x for x in db.scalars(select(Item)).all()}
    existing_folders = {
        folder.sequence_number: folder
        for folder in db.scalars(select(Folder)).all()
    }
    existing_folder_address_conflicts = []
    for sequence, locations in incoming_folder_locations.items():
        if len(locations) != 1:
            continue
        cabinet, drawer = next(iter(locations))
        existing_folder = existing_folders.get(int(sequence))
        if (existing_folder and cabinet and drawer and
                (existing_folder.cabinet.upper(), existing_folder.drawer) != (cabinet, drawer)):
            existing_folder_address_conflicts.append({
                "sequence": sequence,
                "existing": [existing_folder.cabinet, existing_folder.drawer],
                "incoming": [cabinet, drawer],
                "source": "INVENTÁRIO CLICHÊ" if any(
                    location[0] == "internal" and int(location[1]) == int(sequence)
                    for location in inventory_locations.values()
                ) else "ENDEREÇO",
            })
    existing_folder_address_conflicts.sort(key=lambda conflict: int(conflict["sequence"]))
    current_addresses = defaultdict(set)
    current_address_rows = db.execute(
        select(Item.code, Item.external_location, Folder.sequence_number, Folder.cabinet, Folder.drawer)
        .select_from(Item).outerjoin(FolderItem, FolderItem.item_id == Item.id)
        .outerjoin(Folder, Folder.id == FolderItem.folder_id)
    ).all()
    for code, external_location, sequence_number, cabinet, drawer in current_address_rows:
        # A code may legitimately have both an external front-side custody and
        # an internal game-folder link for the paired artwork. Compare both facts.
        if external_location:
            current_addresses[code].add(("external", str(external_location).upper(), "", ""))
        if sequence_number is not None and cabinet and drawer:
            current_addresses[code].add(("internal", str(int(sequence_number)), str(cabinet).upper(), str(drawer)))
    # Latest preserved DBFTP line hashes let the preview notice changes to technical
    # positions and source columns that are not represented as flat Item fields.
    latest_source_hash = {}
    latest_source_rows = db.execute(select(SourceRecord.record_key, SourceRecord.row_hash)
                             .where(SourceRecord.source_sheet == "DBFTP", SourceRecord.record_key.is_not(None))
                             .order_by(SourceRecord.id.desc())).all()
    for record_key, row_hash in latest_source_rows:
        latest_source_hash.setdefault(record_key, row_hash)
    new_codes = changed_codes = unchanged_codes = duplicate_groups = 0
    conflicts = []
    changed_samples = []
    new_samples = []
    for code, candidates in grouped.items():
        distinct_hashes = {x[0] for x in candidates}
        if len(distinct_hashes) > 1:
            duplicate_groups += 1
            conflicts.append({"code": code, "rows": [x[2] for x in candidates], "reason": "Linhas divergentes no DBFTP; não serão escolhidas automaticamente."})
            continue
        source = candidates[0][1]
        item = existing.get(code)
        if item is None:
            new_codes += 1
            if len(new_samples) < 12: new_samples.append(code)
            continue
        changed_fields = []
        if code in latest_source_hash and latest_source_hash[code] != candidates[0][0]:
            changed_fields.append("linha de origem / posições técnicas")
        for attr, value in source.items():
            old = getattr(item, attr, None)
            if (str(old or "").strip() != str(value or "").strip()):
                changed_fields.append(attr)
        if changed_fields:
            changed_codes += 1
            if len(changed_samples) < 20:
                changed_samples.append({"code": code, "fields": changed_fields})
        else:
            unchanged_codes += 1
    new_address_codes = changed_address_codes = unchanged_address_codes = 0
    inventory_changed_address_codes = manual_review_address_codes = 0
    new_address_samples = []
    changed_address_samples = []
    for code, incoming_set in incoming_addresses.items():
        if len(incoming_set) != 1:
            continue
        incoming = next(iter(incoming_set))
        if incoming[0] == "unclassified":
            continue
        current = current_addresses.get(code, set())
        if not current:
            new_address_codes += 1
            if len(new_address_samples) < 10:
                new_address_samples.append({
                    "code": code, "current": [], "incoming": list(incoming), "kind": "new",
                    "source": "INVENTÁRIO CLICHÊ" if code in inventory_authoritative_codes else "ENDEREÇO",
                })
        elif incoming in current:
            unchanged_address_codes += 1
        else:
            changed_address_codes += 1
            if code in inventory_authoritative_codes:
                inventory_changed_address_codes += 1
            else:
                manual_review_address_codes += 1
            if len(changed_address_samples) < 10:
                changed_address_samples.append({
                    "code": code, "current": [list(x) for x in sorted(current)],
                    "incoming": list(incoming),
                    "kind": "inventory_wins" if code in inventory_authoritative_codes else "changed_review",
                    "source": "INVENTÁRIO CLICHÊ" if code in inventory_authoritative_codes else "ENDEREÇO",
                })
    address_change_samples = new_address_samples + changed_address_samples
    product_codes_37 = set()
    cut_codes_47 = set()
    products_by_cut_47 = defaultdict(set)
    cut_code_37_exceptions = []
    cut_code_47_format_anomalies = []
    primary_code_47_samples = []
    print_code_mismatches = []
    primary_codes_with_multiple_cut_codes = []
    for code, candidates in grouped.items():
        normalized_primary = normalize_code(code) or code
        if is_product_code(code):
            product_codes_37.add(normalized_primary)
        elif is_cut_code(code) and len(primary_code_47_samples) < 20:
            primary_code_47_samples.append({"primary_code": code, "rows": [candidate[2] for candidate in candidates]})
        distinct_cut_codes = sorted({
            normalize_code(item_data.get("cut_code")) or item_data["cut_code"]
            for _, item_data, _ in candidates
            if item_data.get("cut_code")
        })
        if len(distinct_cut_codes) > 1:
            primary_codes_with_multiple_cut_codes.append({
                "primary_code": code,
                "cut_codes": distinct_cut_codes,
                "rows": [row_number for _, _, row_number in candidates],
            })
        for _, item_data, row_number in candidates:
            cut_code = item_data.get("cut_code")
            normalized_cut = normalize_code(cut_code) or cut_code if cut_code else None
            if normalized_cut and normalized_cut.startswith("47"):
                cut_codes_47.add(normalized_cut)
                if not is_cut_code(normalized_cut) and len(cut_code_47_format_anomalies) < 20:
                    cut_code_47_format_anomalies.append({
                        "primary_code": code, "cut_code": normalized_cut, "row": row_number,
                    })
                if is_product_code(code):
                    products_by_cut_47[normalized_cut].add(normalized_primary)
            elif is_product_code(code) and normalized_cut and normalized_cut.startswith("37"):
                cut_code_37_exceptions.append({
                    "product_code": code, "cut_code": cut_code, "row": row_number,
                })
            print_code = item_data.get("print_code")
            if print_code and (normalize_code(print_code) or print_code) != normalized_primary:
                print_code_mismatches.append({
                    "product_code": code, "print_code": print_code, "row": row_number,
                })
    shared_cut_codes = [
        {"cut_code": cut_code, "product_codes": sorted(product_codes)}
        for cut_code, product_codes in products_by_cut_47.items()
        if len(product_codes) > 1
    ]

    summary = {
        "filename": filename[:255], "sha256": file_hash,
        "already_imported": bool(prior), "previous_batch_id": prior.id if prior else None,
        "source_rows": source_rows, "unique_codes": len(grouped),
        "new_codes": new_codes, "changed_codes": changed_codes,
        "unchanged_codes": unchanged_codes, "duplicate_conflict_groups": duplicate_groups,
        "address_rows": address_rows, "address_conflict_groups": address_conflicts,
        "sample_address_conflicts": address_conflict_samples[:20],
        "address_without_code_rows": len(address_rows_without_code),
        "sample_address_without_code_rows": address_rows_without_code[:20],
        "incomplete_folder_address_rows": len(incomplete_folder_addresses),
        "sample_incomplete_folder_addresses": incomplete_folder_addresses[:20],
        "folder_sequence_location_conflicts": len(folder_sequence_location_conflicts),
        "existing_folder_address_conflicts": len(existing_folder_address_conflicts),
        "sample_folder_sequence_location_conflicts": [
            {
                "sequence": sequence,
                "locations": [list(location) for location in locations],
                "entry_count": len(incoming_folder_entries[sequence]),
                "source_entries": incoming_folder_entries[sequence][:8],
            }
            for sequence, locations in sorted(folder_sequence_location_conflicts.items(), key=lambda entry: int(entry[0]))[:100]
        ],
        "sample_existing_folder_address_conflicts": existing_folder_address_conflicts[:20],
        "new_address_codes": new_address_codes, "changed_address_codes": changed_address_codes,
        "inventory_changed_address_codes": inventory_changed_address_codes,
        "manual_review_address_codes": manual_review_address_codes,
        "unchanged_address_codes": unchanged_address_codes,
        "inventory_location_overrides_count": len(inventory_location_overrides),
        "inventory_location_conflict_groups": len(inventory_code_conflicts) + len(inventory_sequence_conflicts),
        "sample_inventory_location_overrides": inventory_location_overrides[:20],
        "sample_inventory_location_conflicts": [
            {"kind": "code", **conflict} for conflict in inventory_code_conflicts[:20]
        ] + [
            {"kind": "sequence", **conflict} for conflict in inventory_sequence_conflicts[:20]
        ][:20],
        "unclassified_address_codes": len(unclassified_address_codes),
        "technical_positions": technical_positions,
        "identifier_diagnostics": {
            "primary_code_role": "A coluna CÓDIGO identifica o Código do item, independentemente do prefixo.",
            "cut_code_role": "O COBOL vem da coluna CÓDIGO CORTE; o prefixo do valor não define sua função.",
            "product_codes_37": len(product_codes_37),
            "cut_codes_47": len(cut_codes_47),
            "shared_cut_code_groups": len(shared_cut_codes),
            "primary_codes_47": len([code for code in grouped if is_cut_code(code)]),
            "cut_codes_37_on_product_37": len(cut_code_37_exceptions),
            "cut_codes_47_format_anomalies": len(cut_code_47_format_anomalies),
            "print_code_mismatches": len(print_code_mismatches),
            "primary_codes_with_multiple_cut_codes": len(primary_codes_with_multiple_cut_codes),
            "sample_shared_cut_codes": shared_cut_codes[:20],
            "sample_primary_codes_47": primary_code_47_samples,
            "sample_cut_codes_37": cut_code_37_exceptions[:20],
            "sample_cut_codes_47_format_anomalies": cut_code_47_format_anomalies[:20],
            "sample_print_code_mismatches": print_code_mismatches[:20],
            "sample_primary_codes_with_multiple_cut_codes": primary_codes_with_multiple_cut_codes[:20],
            "note": "Diagnóstico somente de leitura: valores, sufixos e associações múltiplas da origem não são reescritos."
        },
        "sample_new_codes": new_samples, "sample_changes": changed_samples,
        "sample_address_changes": address_change_samples,
        "sample_conflicts": conflicts[:20],
        "will_update_system": not bool(prior),
        "note": "Prévia somente leitura. Em localizações internas reconhecidas, INVENTÁRIO CLICHÊ prevalece sobre ENDEREÇO. Conflitos dentro do próprio INVENTÁRIO CLICHÊ permanecem bloqueados para revisão."
    }
    return summary

def import_dbftp(db: Session, raw: bytes, filename: str, user, request):
    file_hash = hashlib.sha256(raw).hexdigest()
    prior = db.scalar(select(ImportBatch).where(ImportBatch.source_kind == "dbftp", ImportBatch.sha256 == file_hash).order_by(ImportBatch.id.desc()))
    if prior:
        return {"already_imported": True, "batch_id": prior.id, **json.loads(prior.summary_json or "{}")}

    wb = _load_xlsx(raw)
    if "DBFTP" not in wb.sheetnames:
        wb.close()
        raise HTTPException(400, "A aba DBFTP não foi encontrada.")
    ws = wb["DBFTP"]
    headers = _header_indexes(ws)
    header_row = list(next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ()))
    header_names = [str(x).strip() if x is not None else "" for x in header_row]
    col = lambda name: headers.get(name.upper())

    # Technical position groups are fixed in the actual DBFTP layout: six fields
    # per position, beginning at 1ª COR. Repeated headers are not collapsed.
    first_color_col = col("1ª COR")
    if not first_color_col:
        wb.close()
        raise HTTPException(422, "A aba DBFTP não contém a coluna 1ª COR.")

    dbftp_rows = []
    code_groups: dict[str, list[dict]] = defaultdict(list)
    for excel_row_number, row in _iter_nonempty_rows(ws, min_row=2, max_col=ws.max_column):
        code = normalize_code(row[col("CÓDIGO") - 1] if col("CÓDIGO") else None)
        if not code:
            continue
        data = {
            "row_number": excel_row_number,
            "row": row,
            "code": code,
            "hash": hashlib.sha256(_row_payload(header_names, row).encode("utf-8")).hexdigest(),
            "description": _clean(row[col("ITEM") - 1]) if col("ITEM") else None,
            "cut_code": _clean(row[col("CÓDIGO CORTE") - 1]) if col("CÓDIGO CORTE") else None,
            "client": _clean(row[col("CLIENTE") - 1]) if col("CLIENTE") else None,
            "supplier": _clean(row[col("FORNECEDOR") - 1]) if col("FORNECEDOR") else None,
            "gar": _clean(row[col("GAR") - 1]) if col("GAR") else None,
            "print_code": _clean(row[col("CÓDIGO IMPRESSÃO") - 1]) if col("CÓDIGO IMPRESSÃO") else None,
            "previous_code": _clean(row[col("CÓD. ANTERIOR") - 1]) if col("CÓD. ANTERIOR") else None,
            "project_code": _clean(row[col("CÓDIGO DE PROJETO (PRODOC)") - 1]) if col("CÓDIGO DE PROJETO (PRODOC)") else None,
            "item_type": _clean(row[col("TIPO") - 1]) if col("TIPO") else None,
            "source_status": _clean(row[col("STATUS") - 1]) if col("STATUS") else None,
            "source_situation": _clean(row[col("SITUAÇÃO") - 1]) if col("SITUAÇÃO") else None,
            "inventory": _clean(row[col("INVENTÁRIO CLICHÊ") - 1]) if col("INVENTÁRIO CLICHÊ") else None,
        }
        dbftp_rows.append(data)
        code_groups[code].append(data)
    inventory_locations, inventory_location_blocked_codes, inventory_code_conflicts, inventory_sequence_conflicts = (
        _inventory_location_index({
            code: [(data.get("inventory"), data["row_number"]) for data in candidates]
            for code, candidates in code_groups.items()
        })
    )

    address_rows = []
    if "ENDEREÇO" in wb.sheetnames:
        addr_ws = wb["ENDEREÇO"]
        addr_header = [str(x).strip() if x is not None else "" for x in next(addr_ws.iter_rows(min_row=1, max_row=1, values_only=True), ())]
        addr_map = {re.sub(r"\s+", " ", h).upper(): i for i, h in enumerate(addr_header) if h}
        needed = {"CÓDIGO", "SEQ.", "ARMÁRIO", "GAVETA"}
        if not needed.issubset(addr_map):
            wb.close()
            raise HTTPException(422, "A aba ENDEREÇO não contém CÓDIGO, SEQ., ARMÁRIO e GAVETA.")
        for excel_row_number, row in _iter_nonempty_rows(addr_ws, min_row=2, max_col=max(addr_map.values()) + 1):
            code = normalize_code(row[addr_map["CÓDIGO"]] if addr_map["CÓDIGO"] < len(row) else None)
            address_rows.append({
                "row_number": excel_row_number,
                "row": row,
                "code": code,
                "sequence": _clean(row[addr_map["SEQ."]]) if addr_map["SEQ."] < len(row) else None,
                "cabinet": _clean(row[addr_map["ARMÁRIO"]]) if addr_map["ARMÁRIO"] < len(row) else None,
                "drawer": _clean(row[addr_map["GAVETA"]]) if addr_map["GAVETA"] < len(row) else None,
                "machine": _clean(row[addr_map["MÁQUINA"]]) if "MÁQUINA" in addr_map and addr_map["MÁQUINA"] < len(row) else None,
                "raw": _row_payload(addr_header, row),
            })

    # Detect conflicting duplicate codes before updating the normalized catalogue.
    conflicts_by_code = {}
    for code, candidates in code_groups.items():
        row_hashes = {x["hash"] for x in candidates}
        if len(row_hashes) > 1:
            conflicts_by_code[code] = candidates

    # Carrega hashes das últimas linhas de origem preservadas por código,
    # para detecção incremental: só atualiza itens cuja linha de origem mudou.
    # Agrupa todos os hashes por código (pode haver múltiplas linhas por código).
    latest_source_hashes: dict[str, set[str]] = defaultdict(set)
    latest_source_rows = db.execute(
        select(SourceRecord.record_key, SourceRecord.row_hash)
        .where(SourceRecord.source_sheet == "DBFTP", SourceRecord.record_key.is_not(None))
        .order_by(SourceRecord.id.desc())
    ).all()
    for record_key, row_hash in latest_source_rows:
        latest_source_hashes[record_key].add(row_hash)

    batch = ImportBatch(source_kind="dbftp", filename=filename[:255], sha256=file_hash,
                        row_count=len(dbftp_rows) + len(address_rows), imported_by_id=user.id,
                        source_path=_store_source_snapshot("dbftp", file_hash, filename, raw))
    db.add(batch); db.flush()

    item_by_code = {x.code: x for x in db.scalars(select(Item)).all()}
    item_corrections = {
        (correction.item_id, correction.field_name): correction
        for correction in db.scalars(select(ItemCorrection)).all()
    }
    source_id_by_row = {}
    source_record_by_row = {}
    source_records = []
    skipped_unchanged_codes = set()

    # Agrupa hashes do arquivo atual por código
    current_hashes_by_code: dict[str, set[str]] = defaultdict(set)
    for data in dbftp_rows:
        current_hashes_by_code[data["code"]].add(data["hash"])

    for data in dbftp_rows:
        # Incremental: só pula o código se TODOS os hashes das suas linhas
        # no arquivo atual já existirem no banco (nenhuma linha nova/modificada).
        existing_hashes = latest_source_hashes.get(data["code"], set())
        current_hashes = current_hashes_by_code[data["code"]]
        if current_hashes and current_hashes.issubset(existing_hashes):
            skipped_unchanged_codes.add(data["code"])
            # Ainda registra o SourceRecord para auditoria, mas marca como inalterado.
            record = SourceRecord(import_batch_id=batch.id, source_sheet="DBFTP", source_row_number=data["row_number"],
                                  record_key=data["code"], row_hash=data["hash"],
                                  raw_json=_row_payload(header_names, data["row"]), status="unchanged")
            source_records.append(record)
            continue
        record = SourceRecord(import_batch_id=batch.id, source_sheet="DBFTP", source_row_number=data["row_number"],
                              record_key=data["code"], row_hash=data["hash"],
                              raw_json=_row_payload(header_names, data["row"]), status="conflict" if data["code"] in conflicts_by_code else "preserved")
        source_records.append(record)
    for data in address_rows:
        record = SourceRecord(import_batch_id=batch.id, source_sheet="ENDEREÇO", source_row_number=data["row_number"],
                              record_key=data["code"] or data["sequence"],
                              row_hash=hashlib.sha256(data["raw"].encode("utf-8")).hexdigest(),
                              raw_json=data["raw"], status="preserved")
        source_records.append(record)
    db.add_all(source_records); db.flush()
    for record in source_records:
        source_id_by_row[(record.source_sheet, record.source_row_number)] = record.id
        source_record_by_row[(record.source_sheet, record.source_row_number)] = record

    inventory_location_conflict_samples = []
    for conflict in inventory_code_conflicts:
        source_id = source_id_by_row.get(("DBFTP", conflict["rows"][0])) if conflict["rows"] else None
        _add_issue(
            db, batch.id, "inventory_location_conflict",
            f"O código {conflict['code']} tem localizações divergentes no INVENTÁRIO CLICHÊ; nenhuma foi escolhida.",
            source_id, "error", conflict,
        )
        inventory_location_conflict_samples.append({"kind": "code", **conflict})
    for conflict in inventory_sequence_conflicts:
        source_id = next((
            source_id_by_row.get(("DBFTP", data["row_number"]))
            for code in conflict["codes"] for data in code_groups[code]
            if _parse_inventory_location(data["inventory"]) is not None
        ), None)
        _add_issue(
            db, batch.id, "inventory_sequence_location_conflict",
            f"A sequência {conflict['sequence']} possui armários/gavetas divergentes no INVENTÁRIO CLICHÊ; os códigos dessa sequência não foram movidos.",
            source_id, "error", conflict,
        )
        inventory_location_conflict_samples.append({"kind": "sequence", **conflict})

    address_rows_by_code = defaultdict(list)
    effective_address_rows = []
    inventory_authoritative_sequences = {
        location[1]: (location[2], location[3])
        for location in inventory_locations.values() if location[0] == "internal"
    }
    for addr in address_rows:
        if addr["code"]:
            address_rows_by_code[addr["code"]].append(addr)
        else:
            effective_address_rows.append({
                **addr, "_source_record_id": source_id_by_row.get(("ENDEREÇO", addr["row_number"])),
            })
    codes_with_address_data = set(address_rows_by_code) | set(inventory_locations)
    for code in sorted(codes_with_address_data):
        rows = address_rows_by_code.get(code, [])
        if code in inventory_location_blocked_codes:
            continue
        location = inventory_locations.get(code)
        if location:
            if location[0] == "internal":
                source_data = next(
                    data for data in code_groups[code]
                    if _parse_inventory_location(data["inventory"]) == location
                )
                effective_address_rows.append({
                    "row_number": source_data["row_number"],
                    "row": source_data["row"],
                    "code": code,
                    "sequence": location[1],
                    "cabinet": location[2],
                    "drawer": location[3],
                    "machine": None,
                    "raw": _row_payload(header_names, source_data["row"]),
                    "_source_record_id": source_id_by_row.get(("DBFTP", source_data["row_number"])),
                    "_location_source": "INVENTÁRIO CLICHÊ",
                })
        else:
            for addr in rows:
                seq = (addr["sequence"] or "").strip()
                if seq.isdigit() and str(int(seq)) in inventory_authoritative_sequences:
                    cabinet, drawer = inventory_authoritative_sequences[str(int(seq))]
                    effective_address_rows.append({
                        **addr, "sequence": str(int(seq)), "cabinet": cabinet, "drawer": drawer,
                        "_source_record_id": source_id_by_row.get(("ENDEREÇO", addr["row_number"])),
                        "_location_source": "INVENTÁRIO CLICHÊ",
                    })
                else:
                    effective_address_rows.append({
                        **addr, "_source_record_id": source_id_by_row.get(("ENDEREÇO", addr["row_number"])),
                    })

    new_items = updated_items = skipped_items = 0
    external_location_changes = 0
    for code, candidates in code_groups.items():
        # Incremental: pula itens cuja linha de origem não mudou desde a última importação.
        if code in skipped_unchanged_codes:
            skipped_items += 1
            continue
        item = item_by_code.get(code)
        if code in conflicts_by_code:
            if item is None:
                item = Item(code=code, description=None, cut_code=None, client=None, source_conflict=True,
                            source_review_note="Código repetido no DBFTP com dados divergentes; consultar as linhas de origem.")
                db.add(item); item_by_code[code] = item; new_items += 1
            else:
                item.source_conflict = True
                item.source_review_note = "Código repetido no DBFTP com dados divergentes; valores técnicos existentes foram preservados."
            _add_issue(db, batch.id, "duplicate_code_conflict",
                       f"O código {code} aparece em mais de uma linha com dados divergentes. Nenhuma versão foi escolhida automaticamente.",
                       source_id_by_row[("DBFTP", candidates[0]["row_number"])], "error",
                       {"code": code, "rows": [x["row_number"] for x in candidates],
                        "cut_codes": [x["cut_code"] for x in candidates],
                        "descriptions": [x["description"] for x in candidates]})
            continue

        # Exact duplicate rows are preserved as source evidence, but normalized once.
        data = candidates[0]
        if item is None:
            item = Item(code=code, description=data["description"], cut_code=data["cut_code"], client=data["client"],
                        supplier=data["supplier"], gar=data["gar"], print_code=data["print_code"],
                        previous_code=data["previous_code"], project_code=data["project_code"], item_type=data["item_type"],
                        source_status=data["source_status"], source_situation=data["source_situation"],
                        source_inventory_raw=data["inventory"], active=True)
            db.add(item); item_by_code[code] = item; new_items += 1
        else:
            _apply_dbftp_item_values(item, data, item_corrections)
            item.source_inventory_raw = data["inventory"]
            item.source_conflict = False
            item.source_review_note = None
            updated_items += 1
        inventory_location = inventory_locations.get(code)
        if inventory_location and item.side == "frente":
            new_external_location = inventory_location[1] if inventory_location[0] == "external" else None
            if item.external_location != new_external_location:
                previous_external_location = item.external_location
                item.external_location = new_external_location
                _invalidate_item_plate_locations(db, item.id)
                external_location_changes += 1
                _add_issue(
                    db, batch.id, "inventory_external_location_override",
                    f"A localização externa do código {code} foi atualizada conforme INVENTÁRIO CLICHÊ; conferir a custódia física das placas.",
                    source_id_by_row.get(("DBFTP", data["row_number"])), "warning",
                    {"code": code, "previous": previous_external_location, "inventory": data["inventory"]},
                )
        elif inventory_location and inventory_location[0] == "external":
            _add_issue(
                db, batch.id, "inventory_external_location_requires_review",
                f"O código {code} tem parceiro externo em INVENTÁRIO CLICHÊ, mas não está identificado como frente.",
                source_id_by_row.get(("DBFTP", data["row_number"])), "warning",
                {"code": code, "inventory": data["inventory"]},
            )
        elif data["inventory"] and any(token in data["inventory"].upper() for token in ("CAPE", "FINALIZAR CADASTRO")):
            _add_issue(db, batch.id, "unclassified_inventory_location",
                       f"O campo INVENTÁRIO CLICHÊ do código {code} contém uma localização/observação não classificada automaticamente.",
                       source_id_by_row.get(("DBFTP", data["row_number"])), "warning",
                       {"code": code, "value": data["inventory"]})

    db.flush()
    item_by_code = {x.code: x for x in db.scalars(select(Item)).all()}
    for data in dbftp_rows:
        normalized = item_by_code.get(data["code"])
        if normalized and data["code"] not in conflicts_by_code:
            source_record = source_record_by_row.get(("DBFTP", data["row_number"]))
            if source_record:
                source_record.item_id = normalized.id

    # Preserve every one of the ten technical positions, including placeholders,
    # components and composite strings. Only numeric/P. identifiers become plate candidates.
    technical_specs = []
    plate_specs: dict[str, dict] = {}
    for data in dbftp_rows:
        code = data["code"]
        if code in conflicts_by_code:
            continue
        item = item_by_code[code]
        source_record_id = source_id_by_row[("DBFTP", data["row_number"])]
        row = data["row"]
        for position in range(10):
            base = first_color_col - 1 + position * 6
            values = list(row[base:base + 6])
            values += [None] * (6 - len(values))
            color, pantone, reference, diameter, angle, lineature = [_clean(v) for v in values]
            if not any([color, pantone, reference, diameter, angle, lineature]):
                continue
            classification = _reference_class(reference)
            spec = {"source_record_id": source_record_id, "item_id": item.id, "position": position + 1,
                    "color": color, "pantone": pantone, "reference_raw": reference,
                    "diameter": diameter, "angle": angle, "lineature": lineature,
                    "classification": classification, "side": "reverse" if item.side == "verso" else "front"}
            technical_specs.append(spec)
            if classification == "plate_candidate" and reference:
                plate_code = reference.upper()
                entry = plate_specs.setdefault(plate_code, {"colors": set(), "pantones": set(), "links": []})
                if color and color not in {"-", "N/A", "S/N"}:
                    entry["colors"].add(color.strip())
                if pantone and pantone not in {"-", "N/A", "S/N"}:
                    entry["pantones"].add(pantone.strip())
                entry["links"].append({"item_id": item.id, "position": position + 1, "color": color, "pantone": pantone,
                                       "side": "reverse" if item.side == "verso" else "front"})

    plate_by_code = {p.plate_code: p for p in db.scalars(select(Plate)).all()}
    new_plates = 0
    for plate_code, spec in plate_specs.items():
        colors = spec["colors"]
        pantones = spec["pantones"]
        plate = plate_by_code.get(plate_code)
        if plate is None:
            version_parts = plate_code.split(".")
            version_root = ".".join(version_parts[:-1]) if len(version_parts) >= 3 else plate_code
            plate = Plate(plate_code=plate_code, color=next(iter(colors)) if len(colors) == 1 else None,
                          pantone=next(iter(pantones)) if len(pantones) == 1 else None,
                          version_root=version_root, custody="unknown", availability="unverified", physical_verified=False,
                          review_required=(len(colors) != 1 or len(pantones) > 1),
                          review_note=("Referência sem cor explícita na origem." if not colors else
                                       "A mesma identificação aparece com cores divergentes no DBFTP." if len(colors) > 1 else
                                       "Pantones divergentes na origem." if len(pantones) > 1 else None))
            db.add(plate); plate_by_code[plate_code] = plate; new_plates += 1
        else:
            lowered_colors = {c.casefold() for c in colors}
            if plate.color and colors and plate.color.casefold() not in lowered_colors:
                plate.review_required = True
                plate.review_note = "Cor da base atual diverge da referência mais recente do DBFTP; conferência necessária."
            elif not plate.color and len(colors) == 1:
                plate.color = next(iter(colors))
            if len(colors) > 1:
                plate.review_required = True
                plate.review_note = "A mesma identificação aparece com cores divergentes no DBFTP."
            if len(pantones) > 1:
                plate.review_required = True
                plate.review_note = "Pantones divergentes na origem."
        if len(colors) > 1:
            _add_issue(db, batch.id, "plate_color_conflict",
                       f"A identificação {plate_code} aparece com mais de uma cor no DBFTP.", None, "error",
                       {"plate_code": plate_code, "colors": sorted(colors)})

    db.flush()
    plate_by_id = {plate.id: plate for plate in plate_by_code.values()}

    # Archive prior technical links for cleanly imported codes; historical rows remain.
    imported_item_ids = [item_by_code[c].id for c in code_groups if c not in conflicts_by_code and c in item_by_code]
    if imported_item_ids:
        for old_link in db.scalars(select(PlateItemLink).where(PlateItemLink.item_id.in_(imported_item_ids), PlateItemLink.is_current.is_(True))).all():
            old_link.is_current = False

    link_map = {}
    existing_link_rows = db.scalars(select(PlateItemLink).where(PlateItemLink.item_id.in_(imported_item_ids))).all() if imported_item_ids else []
    for link in existing_link_rows:
        link_map[(link.plate_id, link.item_id, link.position)] = link
    technical_rows: list[dict] = []
    new_link_rows: list[dict] = []
    new_link_keys = set()
    links_added = links_reactivated = 0
    for spec in technical_specs:
        plate = plate_by_code.get((spec["reference_raw"] or "").upper()) if spec["classification"] == "plate_candidate" else None
        if plate is not None:
            spec["plate_id"] = plate.id
            key = (plate.id, spec["item_id"], spec["position"])
            existing = link_map.get(key)
            color_snapshot = spec["color"] or "Pendente de conferência"
            if existing is not None:
                if not existing.is_current:
                    links_reactivated += 1
                existing.is_current = True
                existing.side = "reverse" if spec.get("side") == "reverse" else "front"
                existing.color_snapshot = color_snapshot
                existing.pantone_snapshot = spec["pantone"]
            elif key not in new_link_keys:
                new_link_rows.append({
                    "plate_id": plate.id, "item_id": spec["item_id"], "position": spec["position"],
                    "side": "reverse" if spec.get("side") == "reverse" else "front",
                    "color_snapshot": color_snapshot, "pantone_snapshot": spec["pantone"], "is_current": True,
                })
                new_link_keys.add(key)
                links_added += 1
        else:
            spec["plate_id"] = None
        technical_rows.append({k: v for k, v in spec.items() if k != "side"})

    # Bulk inserts avoid building 60k+ ORM objects and repeatedly flushing the
    # entire pending unit of work on a large DBFTP import.
    db.flush()  # persist reactivated/updated links and the normalized catalogue
    if new_link_rows:
        db.execute(insert(PlateItemLink), new_link_rows)
    if technical_rows:
        db.execute(insert(TechnicalReference), technical_rows)

    # Import structured address rows as source snapshots, then create folders only
    # where one sequence maps to one complete, unambiguous cabinet/drawer address.
    address_by_sequence: dict[str, set[tuple[str, str]]] = defaultdict(set)
    rows_by_sequence: dict[str, list[dict]] = defaultdict(list)
    item_folder_codes: dict[str, set[str]] = defaultdict(set)
    external_by_code: dict[str, str] = {}
    def address_source_id(addr):
        return addr.get("_source_record_id") or source_id_by_row.get(("ENDEREÇO", addr["row_number"]))

    for addr in effective_address_rows:
        if not addr["code"]:
            _add_issue(db, batch.id, "address_without_code", "Linha da aba ENDEREÇO sem código; linha preservada no snapshot.",
                       address_source_id(addr), "warning")
            continue
        seq = (addr["sequence"] or "").strip()
        if seq.isdigit():
            seq_key = str(int(seq))
            location = ((addr["cabinet"] or "").upper(), (addr["drawer"] or ""))
            address_by_sequence[seq_key].add(location)
            rows_by_sequence[seq_key].append(addr)
            if not location[0] or not location[1]:
                _add_issue(db, batch.id, "incomplete_folder_address", f"A sequência {seq} tem armário/gaveta incompleto.",
                           address_source_id(addr), "warning",
                           {"code": addr["code"], "sequence": seq, "cabinet": location[0], "drawer": location[1]})
        else:
            partner = _partner(seq)
            if not partner and seq and seq not in {"-", "N/A"}:
                _add_issue(db, batch.id, "external_location_requires_review",
                           f"Localização especial '{seq}' do código {addr['code']} foi preservada, mas precisa ser confirmada.",
                           address_source_id(addr), "warning",
                           {"code": addr["code"], "source_value": seq})
            if partner:
                external_by_code[addr["code"]] = partner

    # A code with two different source locations is preserved as a conflict, not
    # linked to multiple folders (a code can belong to only one physical game).
    code_source_locations: dict[str, set[tuple[str, str, str]]] = defaultdict(set)
    for addr in effective_address_rows:
        code = addr["code"]
        if not code: continue
        seq = (addr["sequence"] or "").strip()
        if seq.isdigit() and addr["cabinet"] and addr["drawer"]:
            code_source_locations[code].add(("internal", str(int(seq)), f"{addr['cabinet'].upper()}:{addr['drawer']}"))
        else:
            partner = _partner(seq)
            if partner: code_source_locations[code].add(("external", partner, ""))
    ambiguous_code_locations = {code: values for code, values in code_source_locations.items() if len(values) > 1}
    for code, values in ambiguous_code_locations.items():
        _add_issue(db, batch.id, "code_multiple_source_locations",
                   f"O código {code} possui mais de uma localização na aba ENDEREÇO. Nenhuma foi escolhida automaticamente.",
                   None, "error", {"code": code, "locations": sorted([list(v) for v in values])})

    folder_by_sequence = {f.sequence_number: f for f in db.scalars(select(Folder)).all()}
    folder_item_rows = db.execute(
        select(FolderItem, Folder.active).join(Folder, Folder.id == FolderItem.folder_id)
    ).all()
    existing_folder_items = {(link.folder_id, link.item_id) for link, _ in folder_item_rows}
    folder_id_by_item = {
        link.item_id: link.folder_id for link, active in folder_item_rows if active
    }
    authoritative_sequences = {
        int(location[1]): (location[2], location[3])
        for location in inventory_locations.values() if location[0] == "internal"
    }
    new_folders = folder_address_overrides = item_folder_overrides = 0
    for seq, locations in address_by_sequence.items():
        if len(locations) > 1:
            _add_issue(db, batch.id, "folder_sequence_location_conflict",
                       f"A sequência de pasta {seq} aparece com mais de um armário/gaveta. Nenhuma localização foi escolhida.",
                       None, "error", {"sequence": seq, "locations": sorted([list(x) for x in locations])})
            continue
        cabinet, drawer = next(iter(locations))
        if not cabinet or not drawer:
            continue
        seq_int = int(seq)
        folder = folder_by_sequence.get(seq_int)
        if folder and not folder.active:
            _add_issue(db, batch.id, "inventory_location_inactive_folder",
                       f"A pasta {seq} está inativa; os códigos dessa sequência não foram vinculados.",
                       None, "error", {"sequence": seq})
            continue
        if folder and (folder.cabinet.upper(), folder.drawer) != (cabinet, drawer):
            if authoritative_sequences.get(seq_int) != (cabinet, drawer):
                _add_issue(db, batch.id, "existing_folder_address_conflict",
                           f"A pasta {seq} já existe no sistema com endereço diferente; o cadastro existente foi preservado.", None, "error",
                           {"sequence": seq, "existing": [folder.cabinet, folder.drawer], "incoming": [cabinet, drawer]})
                continue
            previous_address = folder.address
            folder.cabinet = cabinet
            folder.drawer = drawer
            folder.physical_verified = False
            plates = db.scalars(
                select(Plate).where(Plate.folder_id == folder.id, Plate.active.is_(True)).with_for_update()
            ).all()
            batch_movement = None
            if plates:
                batch_movement = MovementBatch(
                    folder_id=folder.id, action="address_change", selection_mode="all",
                    plate_count=len(plates),
                    notes=f"Endereço atualizado pela importação DBFTP: {previous_address} → {folder.address}",
                    user_id=user.id,
                )
                db.add(batch_movement)
                db.flush()
            for plate in plates:
                db.add(Movement(
                    batch_id=batch_movement.id, plate_id=plate.id,
                    plate_code_snapshot=plate.plate_code, event_type="address_change",
                    from_custody=plate.custody, to_custody=plate.custody,
                    user_id=user.id,
                    note=f"Endereço da pasta atualizado pela importação: {previous_address} → {folder.address}",
                ))
                if plate.custody == "in_folder":
                    plate.physical_verified = False
                    plate.availability = "unverified"
            folder_address_overrides += 1
            _add_issue(
                db, batch.id, "inventory_folder_address_override",
                f"O endereço da pasta {seq} foi atualizado conforme INVENTÁRIO CLICHÊ; a conferência física foi reaberta.",
                None, "warning",
                {"sequence": seq, "previous": previous_address, "incoming": folder.address},
            )
        if not folder:
            folder = Folder(sequence_number=seq_int, cabinet=cabinet, drawer=drawer, physical_verified=False,
                            notes="Endereço importado do DBFTP; conferência física pendente.")
            db.add(folder); db.flush(); folder_by_sequence[seq_int] = folder; new_folders += 1
        for addr in rows_by_sequence[seq]:
            code = addr["code"]
            if code in ambiguous_code_locations:
                continue
            item = item_by_code.get(code)
            if item is None:
                item = Item(code=code, source_conflict=True,
                            source_review_note="Código encontrado em ENDEREÇO mas sem cadastro correspondente na aba DBFTP.")
                db.add(item); db.flush(); item_by_code[code] = item
                _add_issue(db, batch.id, "address_code_missing_from_dbftp",
                           f"O código {code} aparece em ENDEREÇO mas não na aba DBFTP.",
                           source_id_by_row[("ENDEREÇO", addr["row_number"])], "error", {"code": code})
            existing_item_folder = folder_id_by_item.get(item.id)
            if existing_item_folder is not None and existing_item_folder != folder.id:
                location_is_authoritative = (
                    inventory_locations.get(code, (None,))[0] == "internal"
                    and int(inventory_locations[code][1]) == seq_int
                )
                if not location_is_authoritative:
                    _add_issue(db, batch.id, "code_already_linked_to_other_folder",
                               f"O código {code} já está vinculado a outra pasta; o segundo endereço foi preservado apenas como origem.",
                               address_source_id(addr), "error",
                               {"code": code, "existing_folder_id": existing_item_folder, "incoming_folder_id": folder.id})
                    continue
                old_links = db.scalars(select(FolderItem).where(FolderItem.item_id == item.id)).all()
                old_folder_ids = [link.folder_id for link in old_links]
                for link in old_links:
                    db.delete(link)
                    existing_folder_items.discard((link.folder_id, item.id))
                db.flush()
                folder_id_by_item.pop(item.id, None)
                item_folder_overrides += 1
                _add_issue(
                    db, batch.id, "inventory_item_folder_override",
                    f"O vínculo do código {code} foi movido para a pasta indicada por INVENTÁRIO CLICHÊ.",
                    address_source_id(addr), "warning",
                    {"code": code, "previous_folder_ids": old_folder_ids, "incoming_folder_id": folder.id},
                )
            if (folder.id, item.id) not in existing_folder_items:
                db.add(FolderItem(folder_id=folder.id, item_id=item.id))
                existing_folder_items.add((folder.id, item.id))
                folder_id_by_item[item.id] = folder.id
            item_folder_codes[code].add(str(folder.id))

    # External location evidence from ENDEREÇO has priority only when the code has
    # no explicit internal address and is a valid normal/A process code.
    for code, partner in external_by_code.items():
        item = item_by_code.get(code)
        if code not in inventory_locations and item and item.side == "frente" and item.external_location is None:
            item.external_location = partner

    # Keep the pair visible on one folder, without linking unrelated codes based on description.
    for code, item in list(item_by_code.items()):
        paired_code = pair_code_for(code)
        if not paired_code or paired_code not in item_by_code:
            continue
        if code in inventory_location_blocked_codes or paired_code in inventory_location_blocked_codes:
            continue
        folders_for_item = set(item_folder_codes.get(code, set()))
        folders_for_pair = set(item_folder_codes.get(paired_code, set()))
        pair_item = item_by_code[paired_code]
        if folders_for_item and folders_for_pair and folders_for_item != folders_for_pair:
            _add_issue(db, batch.id, "front_reverse_folder_mismatch",
                       f"O par {code}/{paired_code} aparece em pastas/endereço distintos; o sistema não escolheu um endereço.",
                       None, "warning", {"front_or_reverse": code, "pair": paired_code,
                                         "folders": sorted(folders_for_item), "pair_folders": sorted(folders_for_pair)})
            continue
        if folders_for_item or folders_for_pair:
            folder_ids = folders_for_item or folders_for_pair
            partner_external = item_by_code[code].external_location if item.side == "frente" else pair_item.external_location
            # Auto-link only if the other side has no contradictory internal address.
            other_has_external = bool(pair_item.external_location if item.side == "frente" else item.external_location)
            other_has_internal = bool(folders_for_pair if item.side == "frente" else folders_for_item)
            if other_has_internal and other_has_external:
                continue
            if partner_external or not (folders_for_item and folders_for_pair):
                for folder_id in folder_ids:
                    for paired in (item, pair_item):
                        folder_key = (int(folder_id), paired.id)
                        if folder_key not in existing_folder_items:
                            # Do not silently move a code already assigned to another folder.
                            existing_for_code = folder_id_by_item.get(paired.id)
                            if existing_for_code not in (None, int(folder_id)):
                                _add_issue(db, batch.id, "paired_code_folder_conflict",
                                           f"O código par {paired.code} já está em outra pasta; o vínculo não foi movido automaticamente.",
                                           None, "warning", {"code": paired.code, "existing_folder_id": existing_for_code,
                                                              "requested_folder_id": int(folder_id)})
                                continue
                            db.add(FolderItem(folder_id=int(folder_id), item_id=paired.id))
                            existing_folder_items.add(folder_key)
                            folder_id_by_item[paired.id] = int(folder_id)
                            item_folder_codes[paired.code].add(folder_id)

    db.flush()

    # Determine a single source-reported custody for each plate. Ambiguous shared
    # references remain unknown and generate an issue instead of duplicating stock.
    current_links = db.execute(select(PlateItemLink, Item).join(Item, Item.id == PlateItemLink.item_id)
                                .where(PlateItemLink.is_current.is_(True))).all()
    folders_by_item: dict[int, set[int]] = defaultdict(set)
    for folder_item, folder in db.execute(select(FolderItem, Folder).join(Folder, Folder.id == FolderItem.folder_id)).all():
        folders_by_item[folder_item.item_id].add(folder.id)
    locations_by_plate: dict[int, dict] = defaultdict(lambda: {"folders": set(), "partners": set(), "items": set()})
    for link, item in current_links:
        entry = locations_by_plate[link.plate_id]
        entry["items"].add(item.id)
        is_external_front = bool(item.external_location and link.side == "front")
        if is_external_front:
            entry["partners"].add(item.external_location)
        else:
            entry["folders"].update(folders_by_item.get(item.id, set()))
    for plate_id, locations in locations_by_plate.items():
        plate = plate_by_id.get(plate_id)
        if not plate or plate.physical_verified:
            continue
        if plate.custody == "unknown":
            plate.availability = "unverified"
        folders = locations["folders"]
        partners = locations["partners"]
        if len(folders) == 1 and not partners:
            # Keep the source-declared folder as a lookup hint, but do not claim
            # physical custody until ADM confirms the individual plate.
            plate.folder_id = next(iter(folders)); plate.custody = "unknown"; plate.external_partner = None
            plate.availability = "unverified"; plate.physical_verified = False
        elif len(folders) == 0 and len(partners) == 1:
            plate.folder_id = None; plate.custody = "external"; plate.external_partner = next(iter(partners))
            plate.availability = "unverified"
        elif len(folders) > 1 or (folders and partners) or len(partners) > 1:
            plate.folder_id = None; plate.custody = "unknown"; plate.external_partner = None
            plate.review_required = True
            plate.review_note = "Códigos vinculados à mesma placa apontam para localizações físicas diferentes. Conferir compartilhamento/localização."
            _add_issue(db, batch.id, "shared_plate_location_conflict",
                       f"A placa {plate.plate_code} está relacionada a mais de uma localização de origem.", None, "error",
                       {"plate_code": plate.plate_code, "folders": sorted(folders), "partners": sorted(partners)})

    structured_by_code: dict[str, set[tuple[str, str, str, str]]] = defaultdict(set)
    for addr in address_rows:
        if not addr["code"]:
            continue
        seq = (addr["sequence"] or "").strip()
        if seq.isdigit() and addr["cabinet"] and addr["drawer"]:
            drawer = addr["drawer"].strip()
            structured_by_code[addr["code"]].add((
                "internal", str(int(seq)), addr["cabinet"].strip().upper(),
                str(int(drawer)) if drawer.isdigit() else drawer,
            ))
        else:
            partner = _partner(seq)
            if partner:
                structured_by_code[addr["code"]].add(("external", partner, "", ""))
    for code, location in inventory_locations.items():
        structured_locations = structured_by_code.get(code, set())
        if structured_locations and structured_locations != {location}:
            source_data = next(
                data for data in code_groups[code]
                if _parse_inventory_location(data["inventory"]) == location
            )
            _add_issue(
                db, batch.id, "inventory_address_precedence",
                f"INVENTÁRIO CLICHÊ prevaleceu sobre ENDEREÇO para o código {code}; verificar a localização adotada.",
                source_id_by_row.get(("DBFTP", source_data["row_number"])), "warning",
                {
                    "code": code, "inventory_location": list(location),
                    "structured_locations": [list(value) for value in sorted(structured_locations)],
                },
            )
    structured_by_sequence: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for addr in address_rows:
        sequence = (addr["sequence"] or "").strip()
        if sequence.isdigit():
            structured_by_sequence[str(int(sequence))].add(
                ((addr["cabinet"] or "").upper(), (addr["drawer"] or ""))
            )
    for sequence, location in inventory_authoritative_sequences.items():
        conflicting_locations = structured_by_sequence.get(sequence, set()) - {location}
        if conflicting_locations:
            _add_issue(
                db, batch.id, "inventory_sequence_address_precedence",
                f"INVENTÁRIO CLICHÊ definiu o endereço da sequência {sequence}; os vínculos dessa sequência foram alinhados a esse endereço.",
                None, "warning",
                {"sequence": sequence, "inventory_location": list(location),
                 "structured_locations": [list(value) for value in sorted(conflicting_locations)]},
            )

    # DBFTP addresses are historical reservations, not authority to advance the counter.
    numeric_folder_values = [int(x) for x in address_by_sequence if x.isdigit()]
    highest_source_folder_number = max(numeric_folder_values, default=None)
    counter = db.scalar(select(SequenceCounter).where(SequenceCounter.name == "folder"))
    folder_counter_value = counter.next_value if counter else None

    wb.close()
    summary = {
        "dbftp_rows": len(dbftp_rows),
        "unique_codes": len(code_groups),
        "new_items": new_items,
        "updated_items": updated_items,
        "skipped_items": skipped_items,
        "duplicate_code_groups": len(conflicts_by_code),
        "address_rows": len(address_rows),
        "new_folders": new_folders,
        "folder_address_overrides": folder_address_overrides,
        "item_folder_overrides": item_folder_overrides,
        "technical_positions_preserved": len(technical_specs),
        "plate_candidates": len(plate_specs),
        "new_plate_records": new_plates,
        "new_plate_links": links_added,
        "reactivated_plate_links": links_reactivated,
        "sequence_folder_counter": folder_counter_value,
        "highest_source_folder_sequence": highest_source_folder_number,
    }
    db.flush()
    summary["issues"] = db.scalar(select(func.count(ImportIssue.id)).where(ImportIssue.import_batch_id == batch.id)) or 0
    batch.row_count = len(dbftp_rows) + len(address_rows)
    batch.imported_count = len(code_groups) + len(address_rows)
    batch.conflict_count = summary["issues"]
    batch.summary_json = json.dumps(summary, ensure_ascii=False)
    write_audit(db, user=user, action="dbftp_import", entity_type="integration", entity_id=batch.id,
                details={"filename": filename, "sha256": file_hash, **summary}, request=request)
    db.commit()
    return {"already_imported": False, "batch_id": batch.id, **summary}


def import_cliches_sequence(db: Session, raw: bytes, filename: str, user, request):
    """Preserve the complete Cliches.xlsx ledger and initialize the numeric sequence.

    The actual PP Print workbook has a title in row 1, headers in row 2 and data from row 3.
    NÚMERO, ITEM and SEQUÊNCIA are distinct from a folder address and from a DBFTP plate ID.
    """
    file_hash = hashlib.sha256(raw).hexdigest()
    prior = db.scalar(select(ImportBatch).where(ImportBatch.source_kind == "cliches", ImportBatch.sha256 == file_hash).order_by(ImportBatch.id.desc()))
    if prior:
        return {"already_imported": True, "batch_id": prior.id, **json.loads(prior.summary_json or "{}")}
    wb = _load_xlsx(raw)
    sheet_name = "Controle Clichês" if "Controle Clichês" in wb.sheetnames else None
    if not sheet_name:
        wb.close()
        raise HTTPException(422, "A aba Controle Clichês não foi encontrada.")
    ws = wb[sheet_name]
    header_row_number = 2
    header = [str(x).strip() if x is not None else "" for x in next(ws.iter_rows(min_row=header_row_number, max_row=header_row_number, max_col=7, values_only=True), ())]
    idx = {re.sub(r"\s+", " ", h).upper(): i for i, h in enumerate(header) if h}
    required = {"NÚMERO", "ITEM", "SEQUÊNCIA"}
    if not required.issubset(idx):
        wb.close(); raise HTTPException(422, "A linha 2 da aba Controle Clichês precisa conter NÚMERO, ITEM e SEQUÊNCIA.")
    batch = ImportBatch(source_kind="cliches", filename=filename[:255], sha256=file_hash, imported_by_id=user.id,
                        source_path=_store_source_snapshot("cliches", file_hash, filename, raw))
    db.add(batch); db.flush()
    rows = []
    numeric_values = []
    by_number: dict[str, list[dict]] = defaultdict(list)
    item_name_by_number: dict[str, set[str]] = defaultdict(set)
    for row_number, row in _iter_nonempty_rows(ws, min_row=3, max_col=7):
        def val(key):
            pos = idx.get(key)
            return _clean(row[pos]) if pos is not None and pos < len(row) else None
        number, item, sequence = val("NÚMERO"), val("ITEM"), val("SEQUÊNCIA")
        machine, perimeter, thickness, folder = val("MÁQUINA"), val("PERÍMETRO"), val("ESPESSURA"), val("PASTA")
        raw_json = _row_payload(header, row)
        rows.append({"import_batch_id": batch.id, "source_sheet": sheet_name, "source_row_number": row_number,
                     "record_key": number, "row_hash": hashlib.sha256(raw_json.encode("utf-8")).hexdigest(),
                     "raw_json": raw_json, "status": "preserved", "item_id": None})
        if number:
            key = number.upper()
            by_number[key].append({"row_number": row_number, "item": item, "sequence": sequence,
                                   "machine": machine, "perimeter": perimeter, "thickness": thickness,
                                   "folder": folder, "numeric": number.isdigit()})
            if item:
                item_name_by_number[key].add(re.sub(r"\s+", " ", item.strip().casefold()))
            if number.isdigit():
                numeric_values.append(int(number))
    if rows:
        db.execute(insert(SourceRecord), rows)
    issue_count = 0
    repeated_same_item = []
    shared_candidates = 0
    for number, entries in by_number.items():
        names = item_name_by_number[number]
        if len(entries) > 1 and len(names) > 1:
            shared_candidates += 1
            _add_issue(db, batch.id, "sequence_number_shared_across_items",
                       f"O número {number} aparece em mais de um item na Cliches.xlsx; as linhas foram preservadas, sem duplicar o número no controle de sequência.",
                       None, "info", {"number": number, "items": sorted(names), "rows": [x["row_number"] for x in entries]})
            issue_count += 1
        if len(entries) > 1 and len(names) <= 1:
            sequences = {x["sequence"] for x in entries}
            if len(sequences) > 1:
                repeated_same_item.append(number)
                _add_issue(db, batch.id, "same_number_multiple_positions_in_item",
                           f"O número {number} aparece em mais de uma sequência do mesmo item; conferir antes de tratá-lo como uma placa única.",
                           None, "warning", {"number": number, "item": entries[0]["item"],
                                             "sequences": sorted(str(v) for v in sequences),
                                             "rows": [x["row_number"] for x in entries]})
                issue_count += 1
    max_number = max(numeric_values) if numeric_values else 0
    counter = db.scalar(select(SequenceCounter).where(SequenceCounter.name == "plate").with_for_update())
    if counter is None and max_number:
        counter = SequenceCounter(name="plate", next_value=max_number + 1); db.add(counter)
    elif counter is not None and max_number:
        counter.next_value = max(counter.next_value, max_number + 1)
    # The PASTA column in this workbook is source metadata, not authority to create folders.
    summary = {
        "sheet": sheet_name, "header_row": header_row_number, "data_start_row": 3,
        "rows_preserved": len(rows), "numbers_filled": sum(len(x) for x in by_number.values()),
        "numeric_rows": len(numeric_values), "numeric_unique": len(set(numeric_values)),
        "max_numeric_number": max_number, "next_number": counter.next_value if counter else None,
        "distinct_identifiers": len(by_number), "reused_number_candidates": shared_candidates,
        "same_item_multiple_sequence_warnings": repeated_same_item,
        "folder_column_values": sorted({x["folder"] for group in by_number.values() for x in group if x["folder"]}),
        "issues": issue_count,
    }
    batch.row_count = len(rows); batch.imported_count = len(rows); batch.conflict_count = issue_count
    batch.summary_json = json.dumps(summary, ensure_ascii=False)
    write_audit(db, user=user, action="cliches_sequence_import", entity_type="integration", entity_id=batch.id,
                details={"filename": filename, "sha256": file_hash, **summary}, request=request)
    db.commit(); wb.close()
    return {"already_imported": False, "batch_id": batch.id, **summary}


def _resolve_item_locations(db: Session):
    item_by_id = {i.id: i for i in db.scalars(select(Item)).all()}
    folder_rows = db.execute(select(FolderItem.item_id, Folder).join(Folder, Folder.id == FolderItem.folder_id).where(Folder.active.is_(True))).all()
    by_item = defaultdict(set)
    for item_id, folder in folder_rows:
        if folder.physical_verified:
            by_item[item_id].add(folder.id)
    # Plate-level links matter when a code shares only some of the game's physical plates.
    link_rows = db.execute(select(PlateItemLink.item_id, Plate.folder_id).join(Plate, Plate.id == PlateItemLink.plate_id)
                           .where(PlateItemLink.is_current.is_(True), Plate.active.is_(True), Plate.physical_verified.is_(True), Plate.folder_id.is_not(None))).all()
    for item_id, folder_id in link_rows:
        by_item[item_id].add(folder_id)
    folders = {f.id: f for f in db.scalars(select(Folder).where(Folder.active.is_(True))).all()}
    resolved = {}
    conflicts = []
    for item_id, item in item_by_id.items():
        if item.source_conflict:
            conflicts.append({"code": item.code, "reason": "Cadastro técnico em conflito; sincronização bloqueada."})
            continue
        if item.external_location:
            if item.side == "frente":
                resolved[item.code] = item.external_location
            else:
                conflicts.append({"code": item.code, "reason": "Localização externa vinculada a código que não é frente."})
            continue
        candidates = by_item.get(item_id, set())
        if len(candidates) == 1:
            folder = folders[next(iter(candidates))]
            resolved[item.code] = folder.address
        elif len(candidates) > 1:
            conflicts.append({"code": item.code, "folders": [folders[x].address for x in sorted(candidates)]})
    return resolved, conflicts


def _xlsx_sheet_paths(raw: bytes) -> dict[str, str]:
    """Resolve worksheet XML paths without rewriting the workbook with openpyxl."""
    with ZipFile(BytesIO(raw), "r") as archive:
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    ns = {
        "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
        "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
        "p": "http://schemas.openxmlformats.org/package/2006/relationships",
    }
    targets = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels.findall("p:Relationship", ns)}
    result = {}
    for sheet in workbook.findall("m:sheets/m:sheet", ns):
        rel_id = sheet.attrib.get(f"{{{ns['r']}}}id")
        target = targets.get(rel_id)
        if not target:
            continue
        if target.startswith("/"):
            path = target.lstrip("/")
        else:
            path = posixpath.normpath(posixpath.join("xl", target))
        result[sheet.attrib["name"]] = path
    return result


def _column_number_from_ref(cell_ref: str) -> int:
    letters = re.match(r"[A-Z]+", cell_ref.upper())
    if not letters:
        return 0
    number = 0
    for char in letters.group(0):
        number = number * 26 + (ord(char) - 64)
    return number


def _cell_xml(cell_ref: str, value: Any, existing_cell: bytes | None = None) -> bytes:
    """Build an OOXML cell while retaining its original style id if present."""
    attrs = b""
    if existing_cell:
        opening = re.match(rb"<c\b([^>]*)/?>", existing_cell)
        if opening:
            attrs = opening.group(1)
            attrs = re.sub(rb'\s+t="[^"]*"', b"", attrs)
            attrs = re.sub(rb'\s+r="[^"]*"', b"", attrs)
    attrs += f' r="{cell_ref}"'.encode("ascii")
    if value is None or value == "":
        return b"<c" + attrs + b"/>"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return b"<c" + attrs + b"><v>" + str(value).encode("ascii") + b"</v></c>"
    text = xml_escape(str(value))
    attrs += b' t="inlineStr"'
    return b'<c' + attrs + b'><is><t xml:space="preserve">' + text.encode("utf-8") + b"</t></is></c>"


_CELL_RE = re.compile(rb"<c\b[^>]*\br=\"([A-Z]+[0-9]+)\"[^>]*/>|<c\b[^>]*\br=\"([A-Z]+[0-9]+)\"[^>]*>.*?</c>", re.S)
_ROW_RE = re.compile(rb"<row\b[^>]*\br=\"([0-9]+)\"[^>]*>.*?</row>", re.S)


def _patch_row_xml(row_xml: bytes, row_number: int, updates: dict[int, Any]) -> bytes:
    if not updates:
        return row_xml
    match = re.match(rb"(<row\b[^>]*>)(.*)(</row>)$", row_xml, re.S)
    if not match:
        return row_xml
    opening, inner, closing = match.groups()
    pending = dict(updates)
    cells = list(_CELL_RE.finditer(inner))
    pieces = []
    cursor = 0
    for cell_match in cells:
        ref = cell_match.group(1) or cell_match.group(2)
        col = _column_number_from_ref(ref.decode("ascii"))
        if col in pending:
            replacement = _cell_xml(ref.decode("ascii"), pending.pop(col), cell_match.group(0))
            pieces.append(inner[cursor:cell_match.start()]); pieces.append(replacement)
            cursor = cell_match.end()
        else:
            pieces.append(inner[cursor:cell_match.end()])
            cursor = cell_match.end()
    tail = inner[cursor:]
    # Insert newly-created target cells in ascending column order.
    for col, value in sorted(pending.items()):
        ref = f"{_column_letter(col)}{row_number}"
        cell = _cell_xml(ref, value)
        current = b"".join(pieces) + tail
        insert_at = len(current)
        for existing in _CELL_RE.finditer(current):
            existing_ref = (existing.group(1) or existing.group(2)).decode("ascii")
            if _column_number_from_ref(existing_ref) > col:
                insert_at = existing.start()
                break
        current = current[:insert_at] + cell + current[insert_at:]
        pieces = [current]
        tail = b""
    if pieces:
        inner_out = b"".join(pieces) + tail
    else:
        inner_out = inner
    return opening + inner_out + closing


def _column_letter(column: int) -> str:
    result = ""
    while column:
        column, remainder = divmod(column - 1, 26)
        result = chr(65 + remainder) + result
    return result


def _patch_sheet_xml(sheet_xml: bytes, updates: dict[int, dict[int, Any]],
                     appended_rows: dict[int, dict[int, Any]] | None = None,
                     insert_after_row: int | None = None,
                     removed_rows: set[int] | None = None) -> bytes:
    appended_rows = appended_rows or {}
    removed_rows = removed_rows or set()
    if not updates and not appended_rows and not removed_rows:
        return sheet_xml
    output = []
    cursor = 0
    inserted = False
    for match in _ROW_RE.finditer(sheet_xml):
        row_number = int(match.group(1))
        if row_number in removed_rows:
            cursor = match.end()
            continue
        if appended_rows and not inserted and insert_after_row is not None and row_number > insert_after_row:
            output.append(sheet_xml[cursor:match.start()])
            for new_row_number in sorted(appended_rows):
                output.append(_new_row_xml(new_row_number, appended_rows[new_row_number]))
            inserted = True
            cursor = match.start()
        output.append(sheet_xml[cursor:match.start()])
        row_xml = match.group(0)
        if row_number in updates:
            row_xml = _patch_row_xml(row_xml, row_number, updates[row_number])
        output.append(row_xml)
        cursor = match.end()
    output.append(sheet_xml[cursor:])
    if appended_rows and not inserted:
        # If no formatted tail row exists, insert before </sheetData>.
        joined = b"".join(output)
        pos = joined.rfind(b"</sheetData>")
        if pos >= 0:
            new_xml = b"".join(_new_row_xml(n, appended_rows[n]) for n in sorted(appended_rows))
            joined = joined[:pos] + new_xml + joined[pos:]
            return joined
    return b"".join(output)


def _new_row_xml(row_number: int, values: dict[int, Any]) -> bytes:
    cells = b"".join(_cell_xml(f"{_column_letter(col)}{row_number}", value) for col, value in sorted(values.items()))
    return f'<row r="{row_number}">'.encode("ascii") + cells + b"</row>"


def build_dbftp_copy(db: Session, raw: bytes):
    """Update the two DBFTP address representations inside an XLSX copy.

    Only the two worksheet XML parts are patched. This avoids openpyxl rewriting
    a workbook whose ENDEREÇO tab has formatting residue at row 1,048,561, and
    preserves unrelated formulas, styles, drawings, and workbook metadata.
    """
    try:
        wb = load_workbook(BytesIO(raw), read_only=True, data_only=False)
    except Exception as exc:
        raise HTTPException(400, "Arquivo XLSX inválido ou não suportado.") from exc
    if "DBFTP" not in wb.sheetnames:
        wb.close(); raise HTTPException(400, "A aba DBFTP não foi encontrada.")
    ws = wb["DBFTP"]
    headers = _header_indexes(ws)
    if "INVENTÁRIO CLICHÊ" not in headers:
        wb.close(); raise HTTPException(400, "Coluna INVENTÁRIO CLICHÊ não encontrada.")
    code_col = headers["CÓDIGO"]
    target_col = headers["INVENTÁRIO CLICHÊ"]
    item_locations, location_conflicts = _resolve_item_locations(db)

    dbftp_rows = list(_iter_nonempty_rows(ws, min_row=2, max_col=ws.max_column))
    source_code_counts = Counter()
    code_rows = []
    for row_number, values in dbftp_rows:
        code = normalize_code(values[code_col - 1] if len(values) >= code_col else None)
        if code:
            source_code_counts[code] += 1
            code_rows.append((row_number, code))
    duplicate_codes = {code for code, count in source_code_counts.items() if count > 1}
    source_codes = set(source_code_counts)
    item_by_code = {i.code: i for i in db.scalars(select(Item)).all()}
    dbftp_updates: dict[int, dict[int, Any]] = defaultdict(dict)
    updated_inventory = 0
    skipped_duplicate = []
    skipped_unmapped = 0
    skipped_conflict = []
    for row_number, code in code_rows:
        item = item_by_code.get(code)
        if code in duplicate_codes:
            skipped_duplicate.append({"row": row_number, "code": code, "reason": "Código duplicado na aba DBFTP; requer revisão."})
            continue
        if item and item.source_conflict:
            skipped_conflict.append({"row": row_number, "code": code, "reason": "Cadastro técnico está em conflito; requer revisão."})
            continue
        address = item_locations.get(code)
        if not address:
            skipped_unmapped += 1
            continue
        dbftp_updates[row_number][target_col] = address
        updated_inventory += 1

    if "ENDEREÇO" not in wb.sheetnames:
        wb.close(); raise HTTPException(400, "A aba ENDEREÇO não foi encontrada; a integração exige a aba estruturada existente.")
    address_ws = wb["ENDEREÇO"]
    addr_header = [str(x).strip() if x is not None else "" for x in next(address_ws.iter_rows(min_row=1, max_row=1, values_only=True), ())]
    addr_headers = {re.sub(r"\s+", " ", name).upper(): idx + 1 for idx, name in enumerate(addr_header) if name}
    required = {"CÓDIGO", "SEQ.", "ARMÁRIO", "GAVETA"}
    if not required.issubset(addr_headers):
        wb.close(); raise HTTPException(422, "A aba ENDEREÇO não contém CÓDIGO, SEQ., ARMÁRIO e GAVETA.")
    address_data_rows = list(_iter_nonempty_rows(address_ws, min_row=2, max_col=address_ws.max_column))
    rows_by_code = defaultdict(list)
    last_address_row = max((row_number for row_number, _ in address_data_rows), default=1)
    orphan_address_rows: set[int] = set()
    for row_number, values in address_data_rows:
        code_idx = addr_headers["CÓDIGO"] - 1
        code = normalize_code(values[code_idx] if code_idx < len(values) else None)
        if code:
            if code not in source_codes:
                orphan_address_rows.add(row_number)
            else:
                rows_by_code[code].append(row_number)

    verified_folder_rows = db.execute(select(FolderItem.item_id, Folder.id, Folder.sequence_number, Folder.cabinet, Folder.drawer)
                                      .join(Folder, Folder.id == FolderItem.folder_id)
                                      .where(Folder.active.is_(True), Folder.physical_verified.is_(True))).all()
    folder_ids_by_item = defaultdict(set)
    folders_by_id = {}
    for item_id, folder_id, sequence, cabinet, drawer in verified_folder_rows:
        folder_ids_by_item[item_id].add(folder_id)
        folders_by_id[folder_id] = (sequence, cabinet, drawer)
    plate_folder_rows = db.execute(select(PlateItemLink.item_id, Plate.folder_id, Folder.sequence_number, Folder.cabinet, Folder.drawer)
                                   .join(Plate, Plate.id == PlateItemLink.plate_id)
                                   .join(Folder, Folder.id == Plate.folder_id)
                                   .where(PlateItemLink.is_current.is_(True), Plate.active.is_(True),
                                          Plate.physical_verified.is_(True), Folder.active.is_(True), Folder.physical_verified.is_(True))).all()
    for item_id, folder_id, sequence, cabinet, drawer in plate_folder_rows:
        folder_ids_by_item[item_id].add(folder_id)
        folders_by_id[folder_id] = (sequence, cabinet, drawer)

    item_locations_to_write: dict[str, tuple[Any, Any, Any]] = {}
    skipped_address = []
    missing_dbftp_codes = []
    for code, item in item_by_code.items():
        address = item_locations.get(code)
        if not address or code in duplicate_codes or item.source_conflict:
            continue
        if code not in source_codes:
            missing_dbftp_codes.append({
                "code": code,
                "reason": "Código cadastrado no Clichê Control, mas ausente da aba DBFTP; linha ENDEREÇO não criada.",
            })
            continue
        if item.external_location:
            item_locations_to_write[code] = (item.external_location, None, None)
            continue
        candidate_ids = folder_ids_by_item.get(item.id, set())
        if len(candidate_ids) != 1:
            skipped_address.append({"code": code, "reason": "Mais de uma pasta/localização ou endereço ainda não confirmado pelo ADM."})
            continue
        sequence, cabinet, drawer = folders_by_id[next(iter(candidate_ids))]
        item_locations_to_write[code] = (sequence, cabinet, drawer)

    address_updates: dict[int, dict[int, Any]] = defaultdict(dict)
    appended_rows: dict[int, dict[int, Any]] = {}
    updated_address_rows = appended_address_rows = 0
    for code, (sequence_value, cabinet_value, drawer_value) in item_locations_to_write.items():
        target_values = {
            addr_headers["SEQ."]: sequence_value,
            addr_headers["ARMÁRIO"]: cabinet_value,
            addr_headers["GAVETA"]: drawer_value,
        }
        existing = rows_by_code.get(code, [])
        if existing:
            for row_number in existing:
                address_updates[row_number].update(target_values)
                updated_address_rows += 1
        else:
            last_address_row += 1
            row_values = {
                addr_headers["CÓDIGO"]: code,
                addr_headers["SEQ."]: sequence_value,
                addr_headers["ARMÁRIO"]: cabinet_value,
                addr_headers["GAVETA"]: drawer_value,
            }
            if "ITEM" in addr_headers:
                row_values[addr_headers["ITEM"]] = item_by_code[code].description
            # Preserve the MÁQUINA field as blank rather than infer a PC/machine from movements.
            appended_rows[last_address_row] = row_values
            appended_address_rows += 1

    sheet_paths = _xlsx_sheet_paths(raw)
    dbftp_path = sheet_paths.get("DBFTP")
    address_path = sheet_paths.get("ENDEREÇO")
    if not dbftp_path or not address_path:
        wb.close(); raise HTTPException(422, "Não foi possível localizar as partes XML das abas DBFTP e ENDEREÇO.")
    insert_after = max((row_number for row_number, _ in address_data_rows), default=1)
    wb.close()

    dbftp_xml_updates = _patch_sheet_xml
    with ZipFile(BytesIO(raw), "r") as source_zip:
        out = BytesIO()
        with ZipFile(out, "w") as target_zip:
            for info in source_zip.infolist():
                content = source_zip.read(info.filename)
                if info.filename == dbftp_path:
                    content = dbftp_xml_updates(content, dict(dbftp_updates))
                elif info.filename == address_path:
                    content = dbftp_xml_updates(
                        content, dict(address_updates), appended_rows, insert_after,
                        removed_rows=set(),  # Preserve all original rows; do not destroy orphan address rows
                    )
                target_zip.writestr(info, content)
    output = out.getvalue()
    ambiguous = location_conflicts + skipped_duplicate + skipped_conflict + skipped_address
    summary = {
        "updated_inventory_rows": updated_inventory,
        "updated_rows": updated_inventory,
        "updated_address_rows": updated_address_rows,
        "appended_address_rows": appended_address_rows,
        "orphan_address_rows_preserved_count": len(orphan_address_rows),
        "unmapped_inventory_rows": skipped_unmapped,
        "ambiguous_item_locations_count": len(location_conflicts),
        "duplicate_dbftp_codes_skipped_count": len(skipped_duplicate),
        "source_conflicts_skipped_count": len(skipped_conflict),
        "ambiguous_address_rows_skipped_count": len(skipped_address),
        "codes_missing_from_dbftp_skipped_count": len(missing_dbftp_codes),
        "ambiguous_rows_count": len(ambiguous),
        "not_exported_rows_count": len(ambiguous) + len(missing_dbftp_codes),
        "ambiguous_item_locations": location_conflicts[:500],
        "duplicate_dbftp_codes_skipped": skipped_duplicate[:500],
        "source_conflicts_skipped": skipped_conflict[:500],
        "ambiguous_address_rows_skipped": skipped_address[:500],
        "codes_missing_from_dbftp_skipped": missing_dbftp_codes[:500],
        "ambiguous_rows": ambiguous[:1000],
    }
    return output, summary

