from app.core.database import SessionLocal
from app.models import Plate, PlateItemLink, Item
from collections import Counter

db = SessionLocal()
try:
    # Get plates with color divergence review (active only)
    plates = db.query(Plate).filter(
        Plate.active.is_(True),
        Plate.review_required.is_(True),
        Plate.review_note.like('%cores divergente%')
    ).all()
    
    print('Analisando placas ativas vs inativas para bases duplicadas...')
    
    # Count bases among active divergent plates
    base_counter = Counter()
    for p in plates:
        code = p.plate_code
        if code.startswith('P.'):
            parts = code.split('.')
            if len(parts) >= 3:
                base_counter[parts[1]] += 1
        elif code.count('.') >= 2:
            base_counter[code.split('.')[0]] += 1
    
    dup_bases = [b for b, c in base_counter.items() if c > 1]
    
    print(f'\nBases com duplicatas (apenas ativas): {len(dup_bases)}')
    
    # Now check ALL plates (including inactive) for these bases
    for base in sorted(dup_bases)[:20]:
        all_plates = db.query(Plate).filter(
            (Plate.plate_code.like(f'P.{base}.%')) | 
            (Plate.plate_code.like(f'{base}.%'))
        ).all()
        
        active_count = sum(1 for p in all_plates if p.active)
        inactive_count = sum(1 for p in all_plates if not p.active)
        
        if inactive_count > 0:
            print(f'\nBase {base}: {active_count} ativas, {inactive_count} inativas')
            for p in all_plates:
                status = 'ATIVA' if p.active else 'INATIVA'
                items = db.query(Item.code, Item.active).join(PlateItemLink, PlateItemLink.item_id == Item.id).filter(PlateItemLink.plate_id == p.id).all()
                item_codes = []
                for i in items:
                    status_item = 'A' if i.active else 'I'
                    item_codes.append(f'{i.code}({status_item})')
                print(f'  {p.plate_code} | {status} | avail={p.availability} | review={p.review_required} | items={item_codes[:5]}')
        else:
            print(f'Base {base}: {active_count} ativas, 0 inativas')
    
    # Also check the P.05208 case specifically
    print('\n=== Caso especial P.05208 ===')
    all_p = db.query(Plate).filter(Plate.plate_code.like('P.05208.%')).all()
    for p in all_p:
        status = 'ATIVA' if p.active else 'INATIVA'
        items = db.query(Item.code, Item.active).join(PlateItemLink, PlateItemLink.item_id == Item.id).filter(PlateItemLink.plate_id == p.id).all()
        item_codes = []
        for i in items:
            status_item = 'A' if i.active else 'I'
            item_codes.append(f'{i.code}({status_item})')
        print(f'  {p.plate_code} | {status} | avail={p.availability} | review={p.review_required} | items={item_codes}')
    
finally:
    db.close()