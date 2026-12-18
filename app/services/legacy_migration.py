"""Importa somente catálogo técnico do SQLite 2.3.2; não inventa estoque físico.

A origem é aberta em modo somente leitura. Pastas/custódias legadas não são migradas
quando não há confirmação física inequívoca. A operação é idempotente.
"""
from __future__ import annotations
import sqlite3
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Item, Plate, PlateItemLink

def import_legacy_catalog(db: Session, source_path: str) -> dict:
    path = Path(source_path).resolve()
    if not path.is_file(): raise FileNotFoundError(path)
    src = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    src.row_factory = sqlite3.Row
    try:
        old_items = src.execute("SELECT * FROM items ORDER BY id").fetchall()
        old_plates = src.execute("SELECT * FROM plates ORDER BY id").fetchall()
        old_refs = src.execute("SELECT * FROM plate_references ORDER BY id").fetchall()
        color_map: dict[int, set[str]] = {}
        original_color_map: dict[int, str] = {}
        missing_color: set[int] = set()
        external_plates: dict[int, str] = {}
        external_items: set[int] = set()
        for ref in old_refs:
            value = (ref["color"] or "").strip()
            if value:
                color_map.setdefault(ref["plate_id"], set()).add(value.casefold())
                original_color_map.setdefault(ref["plate_id"], value)
            else:
                missing_color.add(ref["plate_id"])
            if (ref["process_site"] or "").upper() == "ETHOS" and (ref["print_side"] or "").lower() == "front":
                external_plates[ref["plate_id"]] = "ETHOS"
                external_items.add(ref["item_id"])

        # Carrega chaves existentes uma única vez: evita consultas por linha em bases grandes.
        item_by_code = {obj.code: obj for obj in db.scalars(select(Item)).all()}
        item_map: dict[int, int] = {}
        item_code_by_old_id: dict[int, str] = {}
        item_adds = []
        new_items = 0
        for old in old_items:
            code = str(old["source_code"] or "").strip().upper()
            if not code: continue
            item = item_by_code.get(code)
            if item is None:
                item = Item(code=code, cut_code=old["source_cut_code"], description=old["item_description"], client=old["client"], source_inventory_raw=old["source_inventory_folder"], active=True)
                item_by_code[code] = item
                item_adds.append((old["id"], item)); new_items += 1
            else:
                if not item.source_inventory_raw and old["source_inventory_folder"]:
                    item.source_inventory_raw = old["source_inventory_folder"]
            if old["id"] in external_items and not code.endswith("A"):
                item.external_location = "ETHOS"
            item_map[old["id"]] = item
            item_code_by_old_id[old["id"]] = code
        if item_adds:
            db.add_all([obj for _, obj in item_adds]); db.flush()
        item_ids = {old_id: obj.id for old_id, obj in item_map.items()}

        plate_by_code = {obj.plate_code: obj for obj in db.scalars(select(Plate)).all()}
        plate_map: dict[int, Plate] = {}
        plate_adds = []
        reviewed_plates = 0
        new_plates = 0
        for old in old_plates:
            code = str(old["plate_code"] or "").strip().upper()
            if not code: continue
            colors = color_map.get(old["id"], set())
            needs_review = len(colors) > 1 or old["id"] in missing_color or not colors
            color = original_color_map.get(old["id"])
            plate = plate_by_code.get(code)
            if plate is None:
                plate = Plate(plate_code=code, color=color, description=old["description"] if "description" in old.keys() else None,
                              version_root=".".join(code.split(".")[:-1]) if len(code.split(".")) >= 3 else code,
                              availability="unverified", physical_verified=False, custody="unknown",
                              external_partner=external_plates.get(old["id"]), active=True,
                              review_required=needs_review,
                              review_note=("Referências técnicas com cores divergentes." if len(colors)>1 else "Cor ausente na origem; exige conferência física." if needs_review else None))
                plate_by_code[code] = plate
                plate_adds.append((old["id"], plate)); new_plates += 1
            else:
                if needs_review:
                    plate.review_required = True
                    plate.review_note = "Revisão herdada da base 2.3.2: cor ausente ou divergente nas referências."
                if not plate.color and color: plate.color = color
                if not plate.external_partner and old["id"] in external_plates: plate.external_partner = "ETHOS"
            if needs_review: reviewed_plates += 1
            plate_map[old["id"]] = plate
        if plate_adds:
            db.add_all([obj for _, obj in plate_adds]); db.flush()
        plate_ids = {old_id: obj.id for old_id, obj in plate_map.items()}

        existing_links = set(db.execute(select(PlateItemLink.plate_id, PlateItemLink.item_id, PlateItemLink.position)).all())
        code_by_new_item_id = {mapped_id: item_code_by_old_id[old_id] for old_id, mapped_id in item_ids.items()}
        link_adds = []
        for ref in old_refs:
            plate_id = plate_ids.get(ref["plate_id"]); item_id = item_ids.get(ref["item_id"])
            if not plate_id or not item_id: continue
            position = int(ref["position"] or 0)
            key = (plate_id, item_id, position)
            if key in existing_links: continue
            item_code = code_by_new_item_id.get(item_id, "")
            side = "reverse" if item_code.endswith("A") else "front"
            link_adds.append(PlateItemLink(plate_id=plate_id, item_id=item_id, position=position, side=side,
                                           color_snapshot=ref["color"] or "Pendente de conferência", pantone_snapshot=ref["pantone"]))
            existing_links.add(key)
        db.add_all(link_adds)
        db.commit()
        counts = {}
        for table in ["folders", "cliche_groups", "plate_custodies", "plate_movements"]:
            try: counts[table] = src.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            except sqlite3.Error: counts[table] = None
        return {"items_new": new_items, "items_total_source": len(old_items), "plates_new": new_plates,
                "plates_total_source": len(old_plates), "links_new": len(link_adds), "references_total_source": len(old_refs),
                "plates_flagged_for_review": reviewed_plates, "source_physical_tables": counts,
                "warning": "Catálogo técnico importado. Localização/custódia física não foi inventada; será confirmada no inventário."}
    except Exception:
        db.rollback()
        raise
    finally:
        src.close()
