from app.core.database import SessionLocal
from app.models import Item
from app.api.routes import _item_code_search_variants

db = SessionLocal()
try:
    items = db.query(Item).filter(Item.active.is_(True), Item.code.like('375465')).all()
    print(f'Search 375465: {len(items)} items')
    for i in items:
        print(f'  {i.code}: {i.description[:60]}')
    
    items = db.query(Item).filter(Item.active.is_(True), Item.code.like('37.546.5')).all()
    print(f'Search 37.546.5: {len(items)} items')
    
    print(f'Variants for 37.546.5: {_item_code_search_variants("37.546.5")}')
    print(f'Variants for 375465: {_item_code_search_variants("375465")}')
    print(f'Variants for 47.321.2: {_item_code_search_variants("47.321.2")}')
    print(f'Variants for 473212: {_item_code_search_variants("473212")}')
    
finally:
    db.close()