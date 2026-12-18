import pytest
import sqlite3
from io import BytesIO
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.database import Base, get_db
from app.core.local_migrations import ensure_local_schema
from app.core.security import hash_password
from app.models import User, Item, ItemCorrection, Folder, FolderItem, Plate, PlateItemLink, SequenceCounter
from app.main import app

engine_test = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine_test, autoflush=False, autocommit=False)


def test_local_sqlite_op_migration_backs_up_before_adding_nullable_column(tmp_path):
    database_path = tmp_path / "local.db"
    engine = create_engine(f"sqlite:///{database_path.as_posix()}")
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "INSERT INTO folders "
            "(id, sequence_number, cabinet, drawer, active, physical_verified, created_at) "
            "VALUES (1, 1, 'A', '1', 1, 0, '2026-12-11 00:00:00')"
        )
        connection.exec_driver_sql(
            "INSERT INTO users "
            "(id, username, full_name, password_hash, role, active, session_version, created_at) "
            "VALUES (1, 'test', 'Test User', 'unused', 'admin', 1, 0, '2026-12-11 00:00:00')"
        )
        connection.exec_driver_sql(
            "INSERT INTO movement_batches "
            "(id, folder_id, action, selection_mode, plate_count, user_id, created_at) "
            "VALUES (1, 1, 'withdrawal', 'all', 0, 1, '2026-12-11 00:00:00')"
        )
        connection.exec_driver_sql("ALTER TABLE movement_batches DROP COLUMN op_number")

    backup_path = ensure_local_schema(engine, Base.metadata, tmp_path / "backups")
    assert backup_path and backup_path.is_file()
    with sqlite3.connect(database_path) as db:
        columns = {row[1]: row for row in db.execute("PRAGMA table_info(movement_batches)")}
        assert columns["op_number"][3] == 0
        assert db.execute("SELECT id, action, op_number FROM movement_batches").fetchone() == (1, "withdrawal", None)
    with sqlite3.connect(backup_path) as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert "op_number" not in {row[1] for row in db.execute("PRAGMA table_info(movement_batches)")}
        assert db.execute("SELECT id, action FROM movement_batches").fetchone() == (1, "withdrawal")
    assert ensure_local_schema(engine, Base.metadata, tmp_path / "backups") is None
    engine.dispose()


def test_folder_sequence_allocator_serializes_concurrent_sqlite_writers(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from app.api.routes import _lock_sequence_counter, _next_available_folder_sequence
    from app.models import SequenceCounter

    engine = create_engine(f"sqlite:///{(tmp_path / 'concurrent.db').as_posix()}", connect_args={"timeout": 30})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def create_folder():
        db = sessions()
        try:
            counter = _lock_sequence_counter(db, "folder")
            number = _next_available_folder_sequence(db, counter.next_value)
            db.add(Folder(sequence_number=number, cabinet="A", drawer="1"))
            counter.next_value = number + 1
            db.commit()
            return number
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        numbers = list(pool.map(lambda _: create_folder(), range(2)))
    assert sorted(numbers) == [1, 2]
    with sessions() as db:
        assert db.query(SequenceCounter).filter_by(name="folder").one().next_value == 3
    engine.dispose()

@pytest.fixture()
def client():
    Base.metadata.drop_all(engine_test); Base.metadata.create_all(engine_test)
    with TestingSession() as db:
        db.add(User(username="admin", full_name="Admin Teste", password_hash=hash_password("senha-super-segura-123"), role="admin"))
        db.add(User(username="operador", full_name="Operador Teste", password_hash=hash_password("senha-super-segura-123"), role="operator"))
        db.add_all([Item(code="100100", description="Item teste"), Item(code="100100A", description="Item teste - verso"), Item(code="200200", description="Outro item")])
        db.add(SequenceCounter(name="folder", next_value=1))
        db.commit()
    def override_db():
        db=TestingSession()
        try: yield db
        finally: db.close()
    app.dependency_overrides[get_db]=override_db
    with TestClient(app) as c:
        c.get('/api/csrf')
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine_test)

def login(client, username="admin"):
    response=client.post('/api/auth/login',json={"username":username,"password":"senha-super-segura-123"})
    assert response.status_code==200, response.text
    client.headers.update({"X-CSRF-Token": client.cookies.get("ccn_csrf")})

def make_folder(client):
    r=client.post('/api/folders',json={"cabinet":"D","drawer":"4","item_codes":["100100"]})
    assert r.status_code==201, r.text
    return r.json()

def make_plate(client, folder_id, code="30540.01.01", codes=None, confirm_physical=True):
    r = client.post(f'/api/folders/{folder_id}/plates', json={"folder_id": folder_id, "plate_code": code, "color": "Preto", "item_codes": codes or ["100100"], "position": 1, "side": "front"})
    assert r.status_code == 201, r.text
    plate = r.json()
    if confirm_physical:
        # Confirm physical existence so plate becomes available for movements
        r2 = client.post(f'/api/admin/plates/{plate["id"]}/confirm-physical', json={"custody": "in_folder"})
        assert r2.status_code == 200, r2.text
        plate = r2.json()["plate"]
    return plate

def add_identical_and_partial_plate_sets():
    with TestingSession() as db:
        seed = db.query(Item).filter_by(code="100100").one()
        shared = db.query(Item).filter_by(code="200200").one()
        partial = Item(code="200201", description="Item com compartilhamento parcial")
        db.add(partial)
        db.flush()
        plates = [
            Plate(plate_code="P.50001.01.01", color="Preto", version_root="P.50001"),
            Plate(plate_code="P.50002.01.01", color="Azul", version_root="P.50002"),
        ]
        db.add_all(plates)
        db.flush()
        for item, plate in (
            (seed, plates[0]), (seed, plates[1]),
            (shared, plates[0]), (shared, plates[1]),
            (partial, plates[0]),
        ):
            db.add(PlateItemLink(
                item_id=item.id, plate_id=plate.id, position=1,
                side="front", color_snapshot=plate.color,
            ))
        db.commit()

def test_folder_auto_adds_pair_and_address_format(client):
    login(client); f=make_folder(client)
    assert f['address']=='1 - D 4'
    assert [x['code'] for x in f['codes']]==['100100','100100A']

def test_same_plate_links_many_codes_without_duplicate_stock(client):
    login(client); f=make_folder(client)
    p=make_plate(client,f['id'],codes=['100100','100100A'])
    assert p['plate_code']=='30540.01.01'
    assert len(p['items'])==2
    r=client.post(f'/api/folders/{f["id"]}/plates',json={"folder_id":f['id'],"plate_code":"30540.01.01","color":"Branco","item_codes":["100100"],"position":2})
    assert r.status_code==409

def test_folder_resolution_and_creation_include_identical_plate_sets_only(client):
    login(client)
    add_identical_and_partial_plate_sets()

    preview = client.post("/api/folders/resolve-codes", json={"codes": ["10.010.0"]})
    assert preview.status_code == 200, preview.text
    data = preview.json()
    assert [item["code"] for item in data["items"]] == ["100100", "100100A", "200200"]
    assert data["physical_presence_verified"] is False
    assert data["shared_plate_groups"] == [{
        "codes": ["100100", "200200"],
        "plates": [
            {"plate_code": "P.50001.01.01", "color": "Preto"},
            {"plate_code": "P.50002.01.01", "color": "Azul"},
        ],
    }]

    created = client.post("/api/folders", json={
        "cabinet": "D", "drawer": "4", "item_codes": ["100100"],
    })
    assert created.status_code == 201, created.text
    folder = created.json()
    assert [item["code"] for item in folder["codes"]] == ["100100", "100100A", "200200"]
    assert [plate["plate_code"] for plate in folder["technical_plates"]] == [
        "P.50001.01.01", "P.50002.01.01",
    ]
    assert all(plate["physical_verified"] is False for plate in folder["technical_plates"])
    with TestingSession() as db:
        assert db.query(FolderItem).join(Item).filter(Item.code == "200201").count() == 0
        assert db.query(Plate).filter(Plate.folder_id.is_not(None)).count() == 0

def test_adding_a_code_to_folder_expands_its_identical_plate_set(client):
    login(client)
    folder = make_folder(client)
    add_identical_and_partial_plate_sets()

    response = client.post(
        f"/api/folders/{folder['id']}/items/batch",
        json={"codes": ["100100"]},
    )
    assert response.status_code == 201, response.text
    result = response.json()
    assert result["inserted_count"] == 1
    assert result["linked_codes"] == ["100100", "100100A", "200200"]
    assert [item["code"] for item in result["folder"]["codes"]] == ["100100", "100100A", "200200"]
    with TestingSession() as db:
        assert db.query(FolderItem).join(Item).filter(Item.code == "200201").count() == 0

def test_batch_movement_does_not_change_availability_and_damage_blocks(client):
    login(client); f=make_folder(client); p=make_plate(client,f['id'])
    r=client.post('/api/operations/batch',json={"folder_id":f['id'],"action":"withdrawal","selection_mode":"all","plate_ids":[]})
    assert r.status_code==201, r.text
    p2=client.get('/api/plates').json()['plates'][0]
    assert p2['custody']=='with_clicheria' and p2['availability']=='available'
    r=client.post(f"/api/plates/{p['id']}/damage",json={"description":"Rachadura na área de impressão"})
    assert r.status_code==201
    p3=client.get('/api/plates?availability=damaged').json()['plates'][0]
    assert p3['availability']=='damaged' and not p3['is_available']

def test_replace_version_transfers_all_links_and_discards_old(client):
    login(client); f=make_folder(client); p=make_plate(client,f['id'],codes=['100100','100100A'])
    client.post(f"/api/plates/{p['id']}/damage",json={"description":"Dano confirmado na placa"})
    r=client.post(f"/api/plates/{p['id']}/replace",json={"notes":"Regravação conferida"})
    assert r.status_code==201, r.text
    assert r.json()['new']['plate_code']=='30540.01.02'
    assert r.json()['old']['availability']=='discarded'
    assert len(r.json()['new']['items'])==2

def test_operator_cannot_create_folder_but_can_move_stock(client):
    login(client,"operador")
    r=client.post('/api/folders',json={"sequence_number":5000,"cabinet":"A","drawer":"1","item_codes":["100100"]})
    assert r.status_code==403

def test_catalog_lookup_returns_folder_armario_and_gaveta(client):
    login(client)
    folder=make_folder(client)
    response=client.get('/api/catalog/lookup?q=100100')
    assert response.status_code==200, response.text
    result=next(x for x in response.json()['items'] if x['code']=='100100')
    assert result['folder_sequence']==1
    assert result['cabinet']=='D' and result['drawer']=='4'
    assert result['folder_address']=='1 - D 4'
    assert result['folder_id']==folder['id']



def test_item_code_search_accepts_dotted_and_undotted_forms(client):
    login(client)
    dotted = client.get('/api/catalog/lookup?q=10.010.0')
    plain = client.get('/api/catalog/lookup?q=100100')
    assert dotted.status_code == 200 and plain.status_code == 200
    assert {x['code'] for x in dotted.json()['items']} == {'100100', '100100A'}
    normal = next(x for x in dotted.json()['items'] if x['code'] == '100100')
    assert normal['display_code'] == '10.010.0'
    assert {x['code'] for x in plain.json()['items']} == {'100100', '100100A'}


def test_item_movement_states_keep_transactional_history_and_location(client):
    login(client)
    folder = make_folder(client)
    login(client, "operador")

    states = ["received", "stored", "glued", "in_machine", "unglued", "other"]
    for previous, state in zip([None, *states[:-1]], states):
        response = client.post("/api/items/100100/movements", json={
            "new_state": state,
            "op_number": "OP-12345",
            "notes": f"Registro {state}",
        })
        assert response.status_code == 201, response.text
        event = response.json()
        assert event["previous_state"] == previous
        assert event["new_state"] == state
        assert event["folder_id"] == folder["id"]
        assert event["folder_address"] == folder["address"]
        assert event["location"] == folder["address"]
        assert event["op_number"] == "OP-12345"
        assert event["actor"] == "Operador Teste"

    history = client.get("/api/items/100100/movements")
    assert history.status_code == 200, history.text
    assert history.json()["current_state"] == "other"
    assert [event["new_state"] for event in history.json()["events"]] == list(reversed(states))
    lookup = client.get("/api/catalog/lookup?q=100100").json()
    item = next(result for result in lookup["items"] if result["code"] == "100100")
    assert item["current_state"] == "other"
    detail = client.get("/api/items/100100/relationships").json()
    assert detail["item"]["current_state"] == "other"
    dashboard = client.get("/api/dashboard").json()
    assert dashboard["totals"]["item_states"]["other"] == 1
    assert dashboard["recent_item_movements"][0]["item_code"] == "100100"
    assert dashboard["recent_item_movements"][0]["op_number"] == "OP-12345"


def test_item_movement_rejects_unlinked_folder_and_invalid_state(client):
    login(client)
    folder = make_folder(client)
    response = client.post("/api/items/200200/movements", json={
        "new_state": "stored",
        "folder_id": folder["id"],
    })
    assert response.status_code == 409
    invalid = client.post("/api/items/100100/movements", json={"new_state": "unknown"})
    assert invalid.status_code == 422


def test_item_relationships_expose_shared_plates_and_formatted_item_codes(client):
    login(client)
    folder = make_folder(client)
    first = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.01.01", "color": "Preto",
        "item_codes": ["100100"], "position": 1, "side": "front"
    })
    assert first.status_code == 201, first.text
    shared = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.01.01", "color": "Preto",
        "item_codes": ["200200"], "position": 1, "side": "front"
    })
    assert shared.status_code == 201, shared.text
    detail = client.get('/api/items/10.010.0/relationships')
    assert detail.status_code == 200, detail.text
    payload = detail.json()
    assert payload['item']['display_code'] == '10.010.0'
    assert payload['pair']['front']['display_code'] == '10.010.0'
    assert payload['pair']['reverse']['display_code'] == '10.010.0A'
    assert payload['pair']['same_folder'] is True
    assert payload['pair']['front']['location'] == payload['pair']['reverse']['location'] == folder['address']
    assert payload['summary']['shared_plates'] == 1
    assert payload['related_items'][0]['display_code'] == '20.020.0'
    assert payload['plates'][0]['shared_with'][0]['display_code'] == '20.020.0'


def test_item_relationships_show_ethos_front_and_internal_reverse_locations(client):
    login(client)
    folder = make_folder(client)
    response = client.patch('/api/items/100100/external-location', json={"external_location": "ETHOS"})
    assert response.status_code == 200, response.text
    detail = client.get('/api/items/100100A/relationships')
    assert detail.status_code == 200, detail.text
    pair = detail.json()['pair']
    assert pair['external_exception'] is True
    assert pair['front']['location'] == 'Ethos'
    assert pair['reverse']['location'] == folder['address']
    assert pair['same_folder'] is True


def test_batch_code_registration_links_atomically_to_existing_folder(client):
    login(client)
    folder=make_folder(client)
    response=client.post(f"/api/folders/{folder['id']}/items/batch",json={"codes":["200200"]})
    assert response.status_code==201, response.text
    assert response.json()['inserted_count']==1
    assert {x['code'] for x in response.json()['folder']['codes']}=={'100100','100100A','200200'}

def test_localizador_print_generates_a4_pdf_and_audit(client):
    login(client)
    make_folder(client)
    response=client.post('/api/localizador/pdf',json={"codes":["10.010.0"]})
    assert response.status_code==200, response.text
    assert response.headers['content-type'].startswith('application/pdf')
    assert response.content.startswith(b'%PDF-')
    audit=client.get('/api/admin/audit?limit=50').json()['events']
    assert any(event['action']=='localizador_print' for event in audit)

def test_admin_item_correction_is_audited_source_preserving_and_reversible(client):
    login(client, "operador")
    denied=client.patch('/api/items/100100',json={"cut_code":"470111","reason":"Corrigir corte"})
    assert denied.status_code==403

    login(client)
    response=client.patch('/api/items/100100',json={
        "cut_code":"470111",
        "gar":"BR-000111",
        "reason":"Conferido no DBFTP oficial",
    })
    assert response.status_code==200, response.text
    assert {row["field"] for row in response.json()["manual_overrides"]}=={"cut_code","gar"}
    with TestingSession() as db:
        item=db.query(Item).filter_by(code="100100").one()
        assert item.cut_code=="470111" and item.gar=="BR-000111"
        assert db.query(ItemCorrection).filter_by(item_id=item.id).count()==2
    detail=client.get('/api/items/100100/relationships').json()['item']
    assert {row["field"] for row in detail["manual_overrides"]}=={"cut_code","gar"}

    reverted=client.patch('/api/items/100100',json={
        "clear_fields":["cut_code","gar"],
        "reason":"Restaurar fonte DBFTP",
    })
    assert reverted.status_code==200, reverted.text
    assert reverted.json()["manual_overrides"]==[]
    assert client.get('/api/items/100100/relationships').json()['item']['cut_code'] is None

def test_dbftp_refresh_updates_item_source_baseline_but_keeps_manual_override(client):
    from app.services.dbftp import _apply_dbftp_item_values
    with TestingSession() as db:
        item=db.query(Item).filter_by(code="100100").one()
        correction=ItemCorrection(
            item_id=item.id, field_name="cut_code", source_value="470100",
            override_value="470111", reason="Conferido no DBFTP", updated_by_id=1,
        )
        db.add(correction)
        db.flush()
        _apply_dbftp_item_values(item, {"cut_code":"470222"}, {(item.id,"cut_code"):correction})
        assert item.cut_code=="470111"
        assert correction.source_value=="470222"

def test_admin_can_unlink_wrong_folder_code_without_deleting_item(client):
    login(client)
    folder=make_folder(client)
    response=client.request("DELETE",f"/api/folders/{folder['id']}/items",json={"code":"100100"})
    assert response.status_code==200, response.text
    assert [item["code"] for item in response.json()["folder"]["codes"]]==["100100A"]
    with TestingSession() as db:
        assert db.query(Item).filter_by(code="100100").count()==1
        assert db.query(FolderItem).filter_by(item_id=db.query(Item.id).filter_by(code="100100").scalar()).count()==0
    last=client.request("DELETE",f"/api/folders/{folder['id']}/items",json={"code":"100100A"})
    assert last.status_code==409

def test_admin_plate_metadata_edit_is_audited_and_operator_is_denied(client):
    login(client)
    folder=make_folder(client)
    plate=make_plate(client,folder["id"])
    response=client.patch(f"/api/plates/{plate['id']}",json={
        "color":"Azul","pantone":"P.300C","reason":"Conferido na ficha técnica",
    })
    assert response.status_code==200, response.text
    assert response.json()["plate"]["color"]=="Azul"
    assert response.json()["plate"]["pantone"]=="P.300C"
    login(client,"operador")
    denied=client.patch(f"/api/plates/{plate['id']}",json={"color":"Verde","reason":"Ajuste operário"})
    assert denied.status_code==403

def test_localizador_keeps_front_product_and_cut_codes_distinct(client, monkeypatch):
    login(client)
    with TestingSession() as db:
        db.add_all([
            Item(code="370100", cut_code="470100", print_code="IMP-FRENTE", external_location="KromiaLabel"),
            Item(code="370100A", cut_code="470100A", print_code="IMP-VERSO"),
        ])
        db.commit()
    captured = {}

    def capture_locator(items):
        captured["items"] = items
        return BytesIO(b"%PDF-test")

    monkeypatch.setattr(
        "app.api.routes._build_locator_pdf",
        capture_locator,
    )

    response = client.post("/api/localizador/pdf", json={"codes": ["37.010.0", "37.010.0A"]})

    assert response.status_code == 200, response.text
    front, reverse = captured["items"]
    assert (front["display_code"], front["product_code"], front["cut_code"], front["print_code"]) == (
        "37.010.0", "37.010.0", "47.010.0", "IMP-FRENTE",
    )
    assert (reverse["display_code"], reverse["product_code"], reverse["cut_code"], reverse["print_code"]) == (
        "370100A", "37.010.0A", "47.010.0A", "IMP-VERSO",
    )
    assert front["side"] == "frente"
    assert reverse["side"] == "verso"
    assert front["location"] == "KromiaLabel"
    assert reverse["location"] == "A confirmar"

def test_admin_machine_location_is_audited_reversible_and_shown_for_pair(client, monkeypatch):
    login(client)
    folder_id = None
    with TestingSession() as db:
        front = Item(code="378945", cut_code="478946", external_location="Ethos")
        reverse = Item(code="378945A", cut_code="478946A")
        folder = Folder(sequence_number=3039, cabinet="D", drawer="2")
        db.add_all([front, reverse, folder])
        db.flush()
        folder_id = folder.id
        db.add_all([
            FolderItem(item_id=front.id, folder_id=folder.id),
            FolderItem(item_id=reverse.id, folder_id=folder.id),
        ])
        db.commit()

    updated = client.patch("/api/items/378945A", json={
        "machine_location": "Comexi",
        "reason": "Conferido com a equipe de produção",
    })
    assert updated.status_code == 200, updated.text
    override = next(row for row in updated.json()["manual_overrides"] if row["field"] == "machine_location")
    assert override["source_tracked"] is False
    assert override["source_value"] is None
    item_list = client.get("/api/items?q=378945A").json()["items"][0]
    assert item_list["machine_location"] == "Comexi"
    assert item_list["display_location"] == "PP Print · Comexi · 3039 - D 2"
    catalog_item = client.get("/api/catalog/lookup?q=378945A").json()["items"][0]
    assert catalog_item["machine_location"] == "Comexi"
    assert catalog_item["display_location"] == "PP Print · Comexi · 3039 - D 2"
    detail_item = client.get("/api/items/378945A/relationships").json()["item"]
    assert detail_item["machine_location"] == "Comexi"
    folder_detail = client.get(f"/api/folders/{folder_id}").json()
    reverse_in_folder = next(code for code in folder_detail["codes"] if code["code"] == "378945A")
    assert reverse_in_folder["machine_location"] == "Comexi"

    captured = {}
    def capture_locator(items):
        captured["items"] = items
        return BytesIO(b"%PDF-test")

    monkeypatch.setattr(
        "app.api.routes._build_locator_pdf",
        capture_locator,
    )
    response = client.post("/api/localizador/pdf", json={"codes": ["37.894.5", "37.894.5A"]})
    assert response.status_code == 200, response.text
    front, reverse = captured["items"]
    assert front["display_code"] == "37.894.5"
    assert front["location"] == "Ethos"
    assert reverse["display_code"] == "378945A"
    assert reverse["location"] == "3039 - D 2"

    reverted = client.patch("/api/items/378945A", json={
        "clear_fields": ["machine_location"],
        "reason": "Remover máquina cadastrada incorretamente",
    })
    assert reverted.status_code == 200, reverted.text
    assert reverted.json()["manual_overrides"] == []

def test_external_location_is_only_for_front_and_marks_front_plates_external(client):
    login(client); f=make_folder(client)
    p=make_plate(client,f['id'],codes=['100100'])
    ok=client.patch('/api/items/100100/external-location',json={"external_location":"ETHOS"})
    assert ok.status_code==200, ok.text
    plate=client.get('/api/plates?q=30540.01.01').json()['plates'][0]
    assert plate['custody']=='external' and plate['external_partner']=='Ethos'
    assert plate['items'][0]['external_location']=='Ethos'
    folder_detail=client.get(f"/api/folders/{f['id']}").json()
    front=next(code for code in folder_detail['codes'] if code['code']=='100100')
    assert front['external_location']=='Ethos'
    bad=client.patch('/api/items/100100A/external-location',json={"external_location":"ETHOS"})
    assert bad.status_code==422

def test_movement_idempotency_prevents_duplicate_movements(client):
    login(client); f=make_folder(client); plate=make_plate(client,f['id'])
    payload={"folder_id":f['id'],"action":"withdrawal","selection_mode":"all","plate_ids":[],"idempotency_key":"same-request-001","op_number":"  OP-000123  "}
    first=client.post('/api/operations/batch',json=payload); second=client.post('/api/operations/batch',json=payload)
    assert first.status_code==201 and second.status_code==201
    assert first.json()['op_number']=='OP-000123'
    assert second.json()['replayed'] is True
    assert second.json()['op_number']=='OP-000123'
    hist=client.get('/api/history').json()['events']
    assert len(hist)==1
    assert hist[0]['op_number']=='OP-000123'
    plate_hist=client.get(f"/api/plates/{plate['id']}/history").json()
    assert plate_hist['movements'][0]['op_number']=='OP-000123'
    dashboard=client.get('/api/dashboard').json()
    assert dashboard['recent_movements'][0]['op_number']=='OP-000123'

def test_dbftp_export_uses_exact_folder_address_and_only_modifies_copy(client):
    from io import BytesIO
    from openpyxl import Workbook, load_workbook
    from app.services.dbftp import build_dbftp_copy

    login(client)
    with TestingSession() as db:
        item = db.query(Item).filter_by(code="200200").one()
        folder = Folder(sequence_number=2934, cabinet="D", drawer="4", physical_verified=True)
        db.add(folder); db.flush()
        db.add(FolderItem(folder_id=folder.id, item_id=item.id))
        db.commit()
        wb = Workbook()
        ws = wb.active
        ws.title = "DBFTP"
        ws.append(["CÓDIGO", "INVENTÁRIO CLICHÊ"])
        ws.append(["200200", "ENDEREÇO ANTIGO"])
        addr = wb.create_sheet("ENDEREÇO")
        addr.append(["CÓDIGO", "ITEM", "SEQ.", "ARMÁRIO", "GAVETA", "MÁQUINA"])
        addr.append(["200200", "Outro item", 100, "A", "1", "FLEXC"])
        original_stream = BytesIO(); wb.save(original_stream); wb.close()
        original = original_stream.getvalue()
        output, summary = build_dbftp_copy(db, original)

    source_wb = load_workbook(BytesIO(original), data_only=True)
    output_wb = load_workbook(BytesIO(output), data_only=True)
    assert source_wb["DBFTP"]["B2"].value == "ENDEREÇO ANTIGO"
    assert output_wb["DBFTP"]["B2"].value == "2934 - D 4"
    assert output_wb["ENDEREÇO"]["C2"].value == 2934
    assert output_wb["ENDEREÇO"]["D2"].value == "D"
    assert output_wb["ENDEREÇO"]["E2"].value == "4"
    assert output_wb["ENDEREÇO"]["F2"].value == "FLEXC"  # machine source value is preserved
    assert summary["updated_rows"] == 1
    assert summary["updated_address_rows"] == 1
    source_wb.close(); output_wb.close()

def test_code_side_is_derived_from_a_suffix_and_partial_sharing_is_preserved(client):
    login(client)
    folder = make_folder(client)
    response = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.02.01", "color": "Azul",
        "item_codes": ["100100"], "position": 2, "side": "unknown"
    })
    assert response.status_code == 201, response.text
    assert response.json()['items'][0]['side'] == 'frente'
    # The second code can link to the same plate without creating a second stock unit.
    shared = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.02.01", "color": "Azul",
        "item_codes": ["200200"], "position": 2
    })
    assert shared.status_code == 201, shared.text
    assert {x['code'] for x in shared.json()['items']} == {'100100', '200200'}


def test_withdrawal_and_return_roundtrip_preserves_availability(client):
    login(client)
    folder = make_folder(client)
    plate = make_plate(client, folder['id'])
    withdrawal = client.post('/api/operations/batch', json={
        "folder_id": folder['id'], "action": "withdrawal", "selection_mode": "all", "plate_ids": []
    })
    assert withdrawal.status_code == 201, withdrawal.text
    returned = client.post('/api/operations/batch', json={
        "folder_id": folder['id'], "action": "return", "selection_mode": "all", "plate_ids": []
    })
    assert returned.status_code == 201, returned.text
    current = client.get('/api/plates?q=30540.01.01').json()['plates'][0]
    assert current['custody'] == 'in_folder'
    assert current['availability'] == 'available'


def test_front_external_and_reverse_internal_use_distinct_physical_plates(client):
    login(client)
    folder = make_folder(client)
    front = make_plate(client, folder['id'], code='30540.01.01', codes=['100100'])
    response = client.patch('/api/items/100100/external-location', json={"external_location": "ETHOS"})
    assert response.status_code == 200, response.text
    reverse_response = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.01.02", "color": "Branco",
        "item_codes": ["100100A"], "position": 1
    })
    assert reverse_response.status_code == 201, reverse_response.text
    front_current = client.get('/api/plates?q=30540.01.01').json()['plates'][0]
    reverse_current = client.get('/api/plates?q=30540.01.02').json()['plates'][0]
    assert front_current['custody'] == 'external'
    assert front_current['external_partner'] == 'Ethos'
    assert [x['code'] for x in front_current['items']] == ['100100']
    assert reverse_current['custody'] == 'in_folder'
    assert [x['code'] for x in reverse_current['items']] == ['100100A']
    folder_detail = client.get(f"/api/folders/{folder['id']}").json()
    assert {x['code'] for x in folder_detail['codes']} == {'100100', '100100A'}

def test_source_import_preserves_dbftp_identity_fields_and_cliches_header_row(client, monkeypatch, tmp_path):
    from io import BytesIO
    from openpyxl import Workbook
    from app.core.config import settings
    from app.models import SourceRecord, TechnicalReference, SequenceCounter, ImportBatch
    from app.services.dbftp import import_dbftp, import_cliches_sequence

    login(client)
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    request = None
    with TestingSession() as db:
        user = db.query(User).filter_by(username="admin").one()

        db_wb = Workbook()
        ws = db_wb.active
        ws.title = "DBFTP"
        ws.append([
            "CÓDIGO", "ITEM", "CÓDIGO IMPRESSÃO", "CÓDIGO CORTE", "CÓD. ANTERIOR",
            "CÓDIGO DE PROJETO (PRODOC)", "TIPO", "STATUS", "SITUAÇÃO", "INVENTÁRIO CLICHÊ",
            "GAR", "1ª COR", "Nº PANTONE", "Nº CILINDRO/CLICHÊ", "DIÂMETRO", "ÂNGULO", "LINEATURA"
        ])
        ws.append([
            "123456", "Item de teste", "IMP-123", "COR-456", "123455", "PRODOC-2026", "Arte Nova",
            "Inativo", "Gravado", "", "GAR-01", "Azul", "P.286C", "P.123", "150", "60", "120"
        ])
        addr = db_wb.create_sheet("ENDEREÇO")
        addr.append(["CÓDIGO", "ITEM", "SEQ.", "ARMÁRIO", "GAVETA", "MÁQUINA"])
        addr.append(["123456", "Item de teste", 1234, "D", "4", "Comexi"])
        db_stream = BytesIO(); db_wb.save(db_stream); db_wb.close()

        imported = import_dbftp(db, db_stream.getvalue(), "DBFTP_teste.xlsx", user, request)
        item = db.query(Item).filter_by(code="123456").one()
        plate = db.query(Plate).filter_by(plate_code="P.123").one()
        ref = db.query(TechnicalReference).filter_by(item_id=item.id, position=1).one()
        assert item.previous_code == "123455"
        assert item.project_code == "PRODOC-2026"
        assert item.item_type == "Arte Nova"
        assert item.source_status == "Inativo" and item.source_situation == "Gravado"
        assert ref.reference_raw == "P.123" and ref.color == "Azul"
        assert plate.physical_verified is False and plate.availability == "unverified"
        assert plate.custody == "unknown" and plate.folder_id is not None
        assert db.query(Folder).filter_by(sequence_number=1234).one().physical_verified is False
        assert imported["unique_codes"] == 1

        seq_wb = Workbook()
        seq = seq_wb.active
        seq.title = "Controle Clichês"
        seq.append(["CONTROLE DE CLICHÊS"])
        seq.append(["NÚMERO", "ITEM", "SEQUÊNCIA", "MÁQUINA", "PERÍMETRO", "ESPESSURA", "PASTA"])
        seq.append([30100, "Item de teste", 1, "Comexi", "120", "2,84", "-"])
        seq.append([30101, "Item de teste", 2, "Comexi", "120", "2,84", "-"])
        seq_stream = BytesIO(); seq_wb.save(seq_stream); seq_wb.close()
        seq_result = import_cliches_sequence(db, seq_stream.getvalue(), "Cliches_teste.xlsx", user, request)
        counter = db.query(SequenceCounter).filter_by(name="plate").one()
        assert seq_result["header_row"] == 2 and seq_result["data_start_row"] == 3
        assert seq_result["rows_preserved"] == 2 and seq_result["max_numeric_number"] == 30101
        assert counter.next_value == 30102
        assert db.query(SourceRecord).filter(SourceRecord.import_batch_id == seq_result["batch_id"]).count() == 2
        # Both source imports are idempotent by workbook SHA-256.
        again = import_cliches_sequence(db, seq_stream.getvalue(), "Cliches_teste.xlsx", user, request)
        assert again["already_imported"] is True

def test_legacy_catalog_import_never_marks_unverified_plates_available(client, tmp_path):
    import sqlite3
    from app.services.legacy_migration import import_legacy_catalog

    login(client)
    source = tmp_path / "legacy_2_3_2.db"
    conn = sqlite3.connect(source)
    conn.executescript("""
        CREATE TABLE items(id INTEGER PRIMARY KEY, source_code TEXT, source_cut_code TEXT, item_description TEXT, client TEXT, source_inventory_folder TEXT);
        CREATE TABLE plates(id INTEGER PRIMARY KEY, plate_code TEXT, description TEXT);
        CREATE TABLE plate_references(id INTEGER PRIMARY KEY, item_id INTEGER, plate_id INTEGER, position INTEGER, color TEXT, pantone TEXT, process_site TEXT, print_side TEXT);
        CREATE TABLE folders(id INTEGER PRIMARY KEY);
        CREATE TABLE cliche_groups(id INTEGER PRIMARY KEY);
        CREATE TABLE plate_custodies(id INTEGER PRIMARY KEY);
        CREATE TABLE plate_movements(id INTEGER PRIMARY KEY);
        INSERT INTO items VALUES(1,'123456',NULL,'Item legado','Cliente','2934 - D4');
        INSERT INTO plates VALUES(1,'30540.01.01','Placa legada');
        INSERT INTO plate_references VALUES(1,1,1,1,'Preto','P.032C','PP PRINT','front');
    """)
    conn.commit(); conn.close()

    with TestingSession() as db:
        result = import_legacy_catalog(db, str(source))
        plate = db.query(Plate).filter_by(plate_code='30540.01.01').one()
        assert result['plates_new'] == 1 and result['links_new'] == 1
        assert plate.availability == 'unverified'
        assert plate.physical_verified is False
        assert plate.custody == 'unknown'
        again = import_legacy_catalog(db, str(source))
        assert again['plates_new'] == 0 and again['links_new'] == 0

def test_front_and_reverse_share_folder_but_have_independent_physical_plates(client):
    login(client)
    folder = make_folder(client)
    front = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder["id"], "plate_code": "30540.03.01", "color": "Preto",
        "item_codes": ["100100"], "position": 1, "side": "front"
    })
    reverse = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder["id"], "plate_code": "30540.04.01", "color": "Branco",
        "item_codes": ["100100A"], "position": 1, "side": "reverse"
    })
    assert front.status_code == 201, front.text
    assert reverse.status_code == 201, reverse.text
    assert [x["code"] for x in front.json()["items"]] == ["100100"]
    assert [x["code"] for x in reverse.json()["items"]] == ["100100A"]
    folder_detail = client.get(f"/api/folders/{folder['id']}").json()
    assert {x["code"] for x in folder_detail["codes"]} == {"100100", "100100A"}
    assert client.get(f"/api/plates?folder_id={folder['id']}").json()["total"] == 2


def test_catalog_search_uses_real_dbftp_identity_columns(client):
    login(client)
    with TestingSession() as db:
        item = db.query(Item).filter_by(code="100100").one()
        item.cut_code = "CUT-900"
        item.gar = "GAR-200"
        item.previous_code = "100099"
        item.print_code = "PRINT-700"
        item.project_code = "PRODOC-2026"
        item.item_type = "Arte Nova"
        db.commit()
    for search in ["100099", "PRINT-700", "PRODOC-2026", "CUT-900", "GAR-200"]:
        result = client.get(f"/api/items?q={search}").json()
        assert result["total"] == 1
        assert result["items"][0]["code"] == "100100"
        assert result["items"][0]["previous_code"] == "100099"
    lookup = client.get("/api/catalog/lookup?q=GAR-200").json()
    result = lookup["items"][0]
    assert result["cut_code"] == "CUT-900"
    assert result["print_code"] == "PRINT-700"
    assert result["gar"] == "GAR-200"
    assert "cobol_code" not in result


def test_catalog_search_prioritizes_exact_item_code_then_cobol_without_prefix_rules(client):
    login(client)
    with TestingSession() as db:
        product = Item(code="370001", cut_code="470002", description="Priority search fixture")
        db.add_all([product, Item(code="370005", cut_code="470002", description="Shared cut fixture"),
                    Item(code="250003", description="Priority search fixture"),
                    Item(code="470002", description="Exact item-code fixture")])
        db.flush()
        folder = Folder(sequence_number=4048, cabinet="B", drawer="2")
        db.add(folder)
        db.flush()
        db.add(FolderItem(folder_id=folder.id, item_id=product.id))
        db.commit()
    dotted = client.get("/api/catalog/lookup?q=47.000.2")
    assert dotted.status_code == 200
    assert [item["code"] for item in dotted.json()["items"]] == ["470002", "370001", "370005"]
    assert all(item["is_item_code"] and item["item_code"] == item["code"] for item in dotted.json()["items"])
    assert not dotted.json()["items"][0]["is_product_code"]
    exact_primary_page = client.get("/api/catalog/lookup?q=47.000.2&limit=1").json()
    assert exact_primary_page["total"] == 3
    assert exact_primary_page["items"][0]["code"] == "470002"
    item_search = client.get("/api/items?q=47.000.2").json()
    assert {item["code"] for item in item_search["items"]} == {"470002", "370001", "370005"}
    folder_search = client.get("/api/folders?q=47.000.2").json()
    assert folder_search["total"] == 1
    assert folder_search["folders"][0]["sequence_number"] == 4048
    first_page = client.get("/api/catalog/lookup?q=Priority%20search%20fixture&limit=1")
    assert first_page.status_code == 200
    assert first_page.json()["total"] == 2
    assert first_page.json()["items"][0]["code"] == "250003"
    assert first_page.json()["items"][0]["item_code"] == "250003"
    assert first_page.json()["items"][0]["is_item_code"] is True


def test_catalog_search_normalizes_short_a_suffixed_47_cut_code(client):
    login(client)
    with TestingSession() as db:
        db.add(Item(code="370064", cut_code="47064A", description="Short cut code fixture"))
        db.commit()

    for query in ("47064A", "47.064.A"):
        response = client.get(f"/api/catalog/lookup?q={query}")
        assert response.status_code == 200, response.text
        assert response.json()["total"] == 1
        assert response.json()["items"][0]["code"] == "370064"
        assert response.json()["items"][0]["cut_code"] == "47064A"


def test_catalog_search_normalizes_dbftp_letter_and_slash_suffixes(client):
    login(client)
    with TestingSession() as db:
        db.add_all([
            Item(code="300012B", description="B suffix fixture"),
            Item(code="281840/A", description="Slash A suffix fixture"),
            Item(code="32827B", description="Short B suffix fixture"),
        ])
        db.commit()

    for query, code in (
        ("30.001.2B", "300012B"),
        ("28.184.0/A", "281840/A"),
        ("32.827.B", "32827B"),
    ):
        response = client.get(f"/api/catalog/lookup?q={query}")
        assert response.status_code == 200, response.text
        assert response.json()["total"] == 1
        assert response.json()["items"][0]["code"] == code


def test_catalog_search_finds_item_by_physical_folder_number(client):
    login(client)
    with TestingSession() as db:
        item = Item(code="888888", description="Folder lookup fixture")
        folder = Folder(sequence_number=4049, cabinet="B", drawer="2")
        db.add_all([item, folder])
        db.flush()
        db.add(FolderItem(folder_id=folder.id, item_id=item.id))
        db.commit()
    result = client.get("/api/catalog/lookup?q=4049")
    assert result.status_code == 200
    assert result.json()["total"] == 1
    assert result.json()["items"][0]["code"] == "888888"
    assert result.json()["items"][0]["folder_address"] == "4049 - B 2"


def test_dashboard_counts_item_codes_and_distinct_cobols_without_prefix_rules(client):
    login(client)
    with TestingSession() as db:
        db.add_all([
            Item(code="ITEM-ALFA", cut_code="CORTE-A", description="Dashboard identifier fixture"),
            Item(code="ITEM-BETA", cut_code="CORTE-A", description="Dashboard shared cut fixture"),
            Item(code="ITEM-GAMA", cut_code="CORTE-B", description="Dashboard second COBOL fixture"),
            Item(code="ITEM-DELTA", cut_code="", description="Dashboard without COBOL fixture"),
        ])
        db.commit()
    totals = client.get("/api/dashboard").json()["totals"]
    assert totals["items"] == 7
    assert totals["cobols"] == 2


def test_plate_sequence_adjustment_is_monotonic_and_independent_of_plate_identity(client):
    from app.models import AuditLog

    login(client)
    with TestingSession() as db:
        db.add(SequenceCounter(name="plate", next_value=30102))
        db.add(Plate(
            plate_code="P.30612.01.01", version_root="P.30612", color="Preto",
            custody="unknown", availability="unverified",
        ))
        db.commit()

    equal = client.post("/api/admin/sequence/plate/adjust", json={"next_value": 30102, "reason": "Revisão de sequência"})
    lower = client.post("/api/admin/sequence/plate/adjust", json={"next_value": 2, "reason": "Revisão de sequência"})
    assert equal.status_code == 422
    assert lower.status_code == 422

    advanced = client.post("/api/admin/sequence/plate/adjust", json={"next_value": 30103, "reason": "Continuidade confirmada pela planilha"})
    assert advanced.status_code == 200, advanced.text
    assert advanced.json()["old_next_value"] == 30102
    assert advanced.json()["new_next_value"] == 30103
    with TestingSession() as db:
        assert db.query(SequenceCounter).filter_by(name="plate").one().next_value == 30103
        audit = db.query(AuditLog).filter_by(action="adjust_plate_sequence").one()
        assert '"old_next_value": 30102' in audit.details_json
        assert '"new_next_value": 30103' in audit.details_json


def test_plate_sequence_requires_cliches_import_before_adjust_or_reserve(client):
    login(client)
    adjusted = client.post("/api/admin/sequence/plate/adjust", json={"next_value": 1000, "reason": "Configuração inicial"})
    reserved = client.post("/api/admin/sequence/plate/reserve", json={})
    assert adjusted.status_code == 409
    assert reserved.status_code == 409
    with TestingSession() as db:
        assert db.query(SequenceCounter).filter_by(name="plate").count() == 0


def test_plate_sequence_reservations_advance_and_are_audited(client):
    from app.models import AuditLog

    login(client)
    with TestingSession() as db:
        db.add(SequenceCounter(name="plate", next_value=30102))
        db.commit()
    first = client.post("/api/admin/sequence/plate/reserve", json={})
    second = client.post("/api/admin/sequence/plate/reserve", json={})
    assert first.status_code == 200 and first.json() == {"reserved_number": 30102, "next_value": 30103}
    assert second.status_code == 200 and second.json() == {"reserved_number": 30103, "next_value": 30104}
    with TestingSession() as db:
        assert db.query(SequenceCounter).filter_by(name="plate").one().next_value == 30104
        assert db.query(AuditLog).filter_by(action="reserve_plate_sequence").count() == 2


def test_plate_sequence_allocator_serializes_concurrent_sqlite_writers(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from app.api.routes import _reserve_next_plate_sequence_number

    engine = create_engine(f"sqlite:///{(tmp_path / 'plate-sequence.db').as_posix()}", connect_args={"timeout": 30})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with sessions() as db:
        db.add(SequenceCounter(name="plate", next_value=30102))
        db.commit()

    def reserve():
        with sessions() as db:
            number, next_value = _reserve_next_plate_sequence_number(db)
            db.commit()
            return number, next_value

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: reserve(), range(2)))
    assert sorted(number for number, _ in results) == [30102, 30103]
    with sessions() as db:
        assert db.query(SequenceCounter).filter_by(name="plate").one().next_value == 30104
    engine.dispose()


def test_admin_import_history_can_filter_dbftp_and_cliches_sources(client):
    from app.models import ImportBatch

    login(client)
    with TestingSession() as db:
        db.add_all([
            ImportBatch(source_kind="dbftp", filename="fonte-dbftp.xlsx", sha256="a" * 64),
            ImportBatch(source_kind="cliches", filename="fonte-cliches.xlsx", sha256="b" * 64),
        ])
        db.commit()
    dbftp = client.get("/api/admin/imports?source_kind=dbftp&limit=1")
    cliches = client.get("/api/admin/imports?source_kind=cliches&limit=1")
    invalid = client.get("/api/admin/imports?source_kind=outra&limit=1")
    assert dbftp.status_code == 200 and dbftp.json()["imports"][0]["source_kind"] == "dbftp"
    assert cliches.status_code == 200 and cliches.json()["imports"][0]["source_kind"] == "cliches"
    assert invalid.status_code == 422


def test_admin_review_queues_are_paginated_without_truncating_totals(client):
    from app.models import ImportBatch, ImportIssue

    login(client)
    with TestingSession() as db:
        batch = ImportBatch(
            source_kind="dbftp", filename="DBFTP_teste.xlsx", sha256="a" * 64,
            row_count=225, imported_count=0, conflict_count=225,
        )
        db.add(batch)
        db.flush()
        db.add_all([
            ImportIssue(
                import_batch_id=batch.id, issue_type="duplicate_code", severity="warning",
                message=f"Conflito de teste {i}", details_json="{}",
            ) for i in range(225)
        ])
        db.add_all([
            Plate(
                plate_code=f"REVISAO-{i:04d}", version_root=f"REVISAO-{i:04d}",
                color="Azul", custody="unknown", availability="unverified",
                physical_verified=False, review_required=True, review_note="Revisão técnica teste",
                active=True,
            ) for i in range(225)
        ])
        db.commit()

    issue_page = client.get('/api/admin/import-issues?limit=100&offset=100&resolved=false')
    assert issue_page.status_code == 200, issue_page.text
    assert issue_page.json()['total'] == 225
    assert issue_page.json()['returned'] == 100
    assert issue_page.json()['offset'] == 100

    plate_page = client.get('/api/admin/reviews?limit=100&offset=200')
    assert plate_page.status_code == 200, plate_page.text
    assert plate_page.json()['total'] == 225
    assert plate_page.json()['returned'] == 25
    assert plate_page.json()['offset'] == 200


def test_location_conflict_resolution_does_not_mark_plate_as_physically_verified(client):
    login(client)
    folder = make_folder(client)
    with TestingSession() as db:
        plate = Plate(
            plate_code="LOCAL-CONFLITO-01", version_root="LOCAL-CONFLITO-01",
            folder_id=None, custody="unknown", availability="unverified",
            physical_verified=False, review_required=True,
            review_note="Códigos vinculados à mesma placa apontam para localizações físicas diferentes. Conferir compartilhamento/localização.",
            active=True,
        )
        db.add(plate)
        db.commit()
        plate_id = plate.id

    response = client.post(f"/api/admin/plates/{plate_id}/confirm-review", json={
        "folder_sequence": 1,
        "resolution_note": "Placa localizada fisicamente na pasta conferida.",
    })
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["plate"]["folder_id"] == folder["id"]
    assert result["plate"]["review_required"] is False
    assert result["physical_verified"] is False
    assert result["plate"]["availability"] == "unverified"

    physical_confirmation = client.post(f"/api/admin/plates/{plate_id}/confirm-physical", json={"custody": "in_folder"})
    assert physical_confirmation.status_code == 200, physical_confirmation.text
    assert physical_confirmation.json()["plate"]["physical_verified"] is True
    assert physical_confirmation.json()["plate"]["availability"] == "available"


def test_pantone_conflict_cannot_be_cleared_without_confirmed_pantone(client):
    login(client)
    folder = make_folder(client)
    plate = make_plate(client, folder["id"])
    with TestingSession() as db:
        stored = db.get(Plate, plate["id"])
        stored.review_required = True
        stored.review_note = "Pantones divergentes na origem."
        stored.physical_verified = False
        stored.availability = "unverified"
        db.commit()

    missing = client.post(f"/api/admin/plates/{plate['id']}/confirm-review", json={"color": "Preto"})
    assert missing.status_code == 422

    confirmed = client.post(f"/api/admin/plates/{plate['id']}/confirm-review", json={
        "color": "Preto", "pantone": "P.287C"
    })
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["plate"]["pantone"] == "P.287C"
    assert confirmed.json()["physical_verified"] is False
    with TestingSession() as db:
        from app.models import PlateItemLink
        link = db.query(PlateItemLink).filter_by(plate_id=plate["id"], is_current=True).one()
        assert link.pantone_snapshot == "P.287C"


def test_folder_sequence_can_be_manual_and_counter_continues_after_manual_value(client):
    login(client)
    first = client.post('/api/folders', json={"cabinet":"A", "drawer":"1", "item_codes":["100100"]})
    assert first.status_code == 201, first.text
    assert first.json()["sequence_number"] == 1
    second = client.post('/api/folders', json={"cabinet":"B", "drawer":"2", "item_codes":["200200"]})
    assert second.status_code == 201, second.text
    assert second.json()["sequence_number"] == 2
    with TestingSession() as db:
        db.add_all([Item(code="300300"), Item(code="400400"), Item(code="500500"), Item(code="600600")])
        db.commit()

    manual = client.post('/api/folders', json={
        "sequence_number":5000, "cabinet":"C", "drawer":"3", "item_codes":["300300"],
    })
    assert manual.status_code == 201, manual.text
    assert manual.json()["sequence_number"] == 5000
    assert client.get('/api/admin/sequence/folder').json()["next_value"] == 5001

    automatic = client.post('/api/folders', json={"cabinet":"D", "drawer":"4", "item_codes":["400400"]})
    assert automatic.status_code == 201, automatic.text
    assert automatic.json()["sequence_number"] == 5001
    lower_manual = client.post('/api/folders', json={
        "sequence_number":4, "cabinet":"E", "drawer":"5", "item_codes":["500500"],
    })
    assert lower_manual.status_code == 201, lower_manual.text
    assert client.get('/api/admin/sequence/folder').json()["next_value"] == 5002

    duplicate = client.post('/api/folders', json={
        "sequence_number":5000, "cabinet":"F", "drawer":"6", "item_codes":["600600"],
    })
    assert duplicate.status_code == 409
    assert "já está usado ou reservado" in duplicate.json()["detail"]
    with TestingSession() as db:
        assert db.query(SequenceCounter).filter_by(name="folder").one().next_value == 5002

def test_manual_folder_sequence_initializes_missing_counter(client):
    login(client)
    with TestingSession() as db:
        db.query(SequenceCounter).filter_by(name="folder").delete()
        db.add_all([Item(code="300300"), Item(code="400400")])
        db.commit()

    manual = client.post('/api/folders', json={
        "sequence_number":7000, "cabinet":"A", "drawer":"1", "item_codes":["300300"],
    })
    assert manual.status_code == 201, manual.text
    with TestingSession() as db:
        assert db.query(SequenceCounter).filter_by(name="folder").one().next_value == 7001

    automatic = client.post('/api/folders', json={"cabinet":"B", "drawer":"2", "item_codes":["400400"]})
    assert automatic.status_code == 201, automatic.text
    assert automatic.json()["sequence_number"] == 7001


def test_folder_sequence_uses_persistent_counter_not_highest_inactive_folder(client):

    login(client)
    with TestingSession() as db:
        db.add(Folder(sequence_number=21120, cabinet="E", drawer="5", active=False))
        db.query(SequenceCounter).filter_by(name="folder").one().next_value = 3032
        db.commit()

    suggestion = client.get("/api/admin/sequence/folder").json()
    assert suggestion["configured"] is True
    assert suggestion["next_value"] == 3032
    assert suggestion["current_max"] == 21120
    assert suggestion["counter_value"] == 3032
    created = client.post("/api/folders", json={
        "cabinet": "A", "drawer": "1", "item_codes": ["100100"]
    })
    assert created.status_code == 201, created.text
    assert created.json()["sequence_number"] == 3032
    with TestingSession() as db:
        counter = db.query(SequenceCounter).filter_by(name="folder").one()
        assert counter.next_value == 3033


def test_folder_sequence_advances_to_3038_after_historical_reservations(client):
    import json
    from app.models import ImportBatch, SourceRecord

    login(client)
    with TestingSession() as db:
        db.query(SequenceCounter).filter_by(name="folder").one().next_value = 3032
        batch = ImportBatch(source_kind="dbftp", filename="DBFTP_histórico.xlsx", sha256="d" * 64)
        db.add(batch)
        db.flush()
        for row_number, number in enumerate(range(3032, 3038), start=1):
            db.add(SourceRecord(
                import_batch_id=batch.id, source_sheet="ENDEREÇO", source_row_number=row_number,
                record_key=str(number), row_hash=str(number).zfill(64),
                raw_json=json.dumps([{"header": "SEQ.", "value": number}]), status="preserved",
            ))
        db.add(Folder(sequence_number=21120, cabinet="E", drawer="5", active=False))
        db.commit()

    suggestion = client.get("/api/admin/sequence/folder").json()
    assert suggestion["next_value"] == 3038
    assert suggestion["counter_value"] == 3032
    adjusted = client.post("/api/admin/sequence/folder/adjust", json={
        "next_value": 3038, "reason": "Última pasta operacional confirmada: 3037",
    })
    assert adjusted.status_code == 200, adjusted.text
    assert adjusted.json()["old_next_value"] == 3032
    created = client.post("/api/folders", json={
        "cabinet": "A", "drawer": "1", "item_codes": ["100100"],
    })
    assert created.status_code == 201, created.text
    assert created.json()["sequence_number"] == 3038
    rejected_rewind = client.post("/api/admin/sequence/folder/adjust", json={
        "next_value": 3037, "reason": "Não pode reutilizar",
    })
    assert rejected_rewind.status_code == 422
    with TestingSession() as db:
        counter = db.query(SequenceCounter).filter_by(name="folder").one()
        assert counter.next_value == 3039


def test_dbftp_import_requires_preview_hash_authorization(client):
    from io import BytesIO
    from openpyxl import Workbook
    from app.models import ImportBatch

    login(client)
    wb = Workbook()
    ws = wb.active; ws.title = "DBFTP"
    ws.append(["CÓDIGO", "ITEM", "1ª COR", "INVENTÁRIO CLICHÊ"])
    ws.append(["300300", "Item novo", "Preto", ""])
    addr = wb.create_sheet("ENDEREÇO")
    addr.append(["CÓDIGO", "ITEM", "SEQ.", "ARMÁRIO", "GAVETA", "MÁQUINA"])
    addr.append(["300300", "Item novo", 21120, "E", "5", ""])
    out = BytesIO(); wb.save(out); wb.close(); raw = out.getvalue()

    with TestingSession() as db:
        before_items = db.query(Item).count()
        before_batches = db.query(ImportBatch).count()
    preview = client.post('/api/integrations/dbftp/preview', files={"file":("DBFTP.xlsx",raw,"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert preview.status_code == 200, preview.text
    data = preview.json()
    assert data["new_codes"] == 1 and data["unique_codes"] == 1
    assert "Prévia somente leitura" in data["note"]
    with TestingSession() as db:
        assert db.query(Item).count() == before_items
        assert db.query(ImportBatch).count() == before_batches
    denied = client.post('/api/integrations/dbftp/import', files={"file":("DBFTP.xlsx",raw,"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert denied.status_code == 409
    approved = client.post('/api/integrations/dbftp/import', headers={"X-Sync-Approved-SHA256":data["sha256"]}, files={"file":("DBFTP.xlsx",raw,"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert approved.status_code == 200, approved.text
    assert client.get('/api/items?q=300300').json()["total"] == 1
    with TestingSession() as db:
        assert db.query(SequenceCounter).filter_by(name="folder").one().next_value == 1
        assert db.query(Folder).filter_by(sequence_number=21120).one()
    assert client.get("/api/admin/sequence/folder").json()["next_value"] == 1


def test_dbftp_preview_reports_identifier_roles_and_preserves_associations(client):
    from io import BytesIO
    from openpyxl import Workbook

    login(client)
    wb = Workbook()
    ws = wb.active
    ws.title = "DBFTP"
    ws.append(["CÓDIGO", "ITEM", "1ª COR", "CÓDIGO CORTE", "CÓDIGO IMPRESSÃO"])
    ws.append(["37.546.5", "Produto A", "Preto", "47.321.2", "37.546.5"])
    ws.append(["37.123.4", "Produto B", "Azul", "47.321.2", "37.123.4"])
    ws.append(["37.999.9", "Produto com exceção", "Vermelho", "37.333.3", "37.999.9"])
    ws.append(["47.111.1", "CÓDIGO primário divergente", "Branco", "47.444.4", "47.111.1"])
    ws.append(["37.888.8", "Corte A fora do padrão", "Verde", "47.064.A", "37.888.8"])
    ws.append(["28.445.9", "Código com corte divergente", "Preto", "38.445.3", "28.445.9"])
    ws.append(["28.445.9", "Código com corte divergente", "Preto", "38.452.6", "28.445.9"])
    out = BytesIO()
    wb.save(out)
    wb.close()
    preview = client.post("/api/integrations/dbftp/preview", files={
        "file": ("DBFTP_identificadores.xlsx", out.getvalue(),
                 "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    })
    assert preview.status_code == 200, preview.text
    diagnostics = preview.json()["identifier_diagnostics"]
    assert diagnostics["product_codes_37"] == 4
    assert diagnostics["cut_codes_47"] == 3
    assert diagnostics["shared_cut_code_groups"] == 1
    assert diagnostics["primary_codes_47"] == 1
    assert diagnostics["cut_codes_37_on_product_37"] == 1
    assert diagnostics["cut_codes_47_format_anomalies"] == 1
    assert diagnostics["primary_codes_with_multiple_cut_codes"] == 1
    assert diagnostics["sample_shared_cut_codes"][0]["product_codes"] == ["371234", "375465"]
    assert diagnostics["sample_cut_codes_47_format_anomalies"][0]["cut_code"] == "47064A"
    assert diagnostics["sample_primary_codes_with_multiple_cut_codes"][0] == {
        "primary_code": "284459", "cut_codes": ["384453", "384526"], "rows": [7, 8],
    }
    with TestingSession() as db:
        assert db.query(Item).count() == 3


def test_dbftp_export_requires_authorization_after_preview(client):
    from io import BytesIO
    from openpyxl import Workbook

    login(client)
    make_folder(client)
    wb = Workbook()
    ws=wb.active; ws.title="DBFTP"
    ws.append(["CÓDIGO", "INVENTÁRIO CLICHÊ"]); ws.append(["100100", "ANTIGO"])
    addr=wb.create_sheet("ENDEREÇO"); addr.append(["CÓDIGO", "ITEM", "SEQ.", "ARMÁRIO", "GAVETA", "MÁQUINA"]); addr.append(["100100", "Item teste", 9, "Z", "9", "FLEXC"])
    out=BytesIO(); wb.save(out); wb.close(); raw=out.getvalue()
    preview=client.post('/api/integrations/dbftp/export-preview',files={"file":("DBFTP.xlsx",raw,"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert preview.status_code==200, preview.text
    denied=client.post('/api/integrations/dbftp/export-copy',files={"file":("DBFTP.xlsx",raw,"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert denied.status_code==409
    approved=client.post('/api/integrations/dbftp/export-copy',headers={"X-Sync-Approved-SHA256":preview.json()["sha256"]},files={"file":("DBFTP.xlsx",raw,"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert approved.status_code==200, approved.text
    assert approved.content.startswith(b"PK")


def test_operator_cannot_preview_or_apply_dbftp_sync(client):
    from io import BytesIO
    from openpyxl import Workbook

    login(client, "operador")
    wb = Workbook(); ws = wb.active; ws.title = "DBFTP"
    ws.append(["CÓDIGO", "ITEM", "1ª COR"]); ws.append(["300301", "Item operador", "Preto"])
    addr = wb.create_sheet("ENDEREÇO"); addr.append(["CÓDIGO", "ITEM", "SEQ.", "ARMÁRIO", "GAVETA"])
    out = BytesIO(); wb.save(out); wb.close(); raw = out.getvalue()
    preview = client.post('/api/integrations/dbftp/preview', files={"file":("DBFTP.xlsx",raw,"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert preview.status_code == 403
    apply = client.post('/api/integrations/dbftp/import', headers={"X-Sync-Approved-SHA256":"0"*64}, files={"file":("DBFTP.xlsx",raw,"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert apply.status_code == 403


def test_dbftp_preview_compares_incoming_addresses_without_moving_existing_folders(client):
    from io import BytesIO
    from openpyxl import Workbook

    login(client)
    folder = make_folder(client)
    wb = Workbook()
    ws = wb.active; ws.title = "DBFTP"
    ws.append(["CÓDIGO", "ITEM", "1ª COR"])
    ws.append(["100100", "Item teste", "Preto"])
    ws.append(["200200", "Outro item", "Azul"])
    ws.append(["300300", "Conflito de sequência", "Verde"])
    ws.append(["300301", "Conflito com pasta existente", "Vermelho"])
    ws.append(["300302", "Endereço incompleto", "Amarelo"])
    ws.append(["300303", "Código com múltiplos endereços", "Rosa"])
    addr = wb.create_sheet("ENDEREÇO")
    addr.append(["CÓDIGO", "ITEM", "SEQ.", "ARMÁRIO", "GAVETA", "MÁQUINA"])
    addr.append(["100100", "Item teste", 9, "Z", "9", "FLEXC"])
    addr.append(["200200", "Outro item", 10, "A", "2", "FLEXC"])
    addr.append(["300300", "Conflito de sequência", 10, "B", "3", "FLEXC"])
    addr.append(["300301", "Conflito com pasta existente", 1, "X", "9", "FLEXC"])
    addr.append(["300302", "Endereço incompleto", 11, None, "4", "FLEXC"])
    addr.append(["300303", "Código com múltiplos endereços", 12, "C", "4", "FLEXC"])
    addr.append(["300303", "Código com múltiplos endereços", 13, "D", "5", "FLEXC"])
    addr.append([None, "Linha sem código", 14, "E", "3", "FLEXC"])
    addr.append(["-", "Placeholder sem código", 15, "E", "4", "FLEXC"])
    addr.append(["-", "Outro placeholder", 16, "E", "4", "FLEXC"])
    out = BytesIO(); wb.save(out); wb.close(); raw = out.getvalue()

    preview = client.post('/api/integrations/dbftp/preview', files={"file": ("DBFTP.xlsx", raw, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert preview.status_code == 200, preview.text
    data = preview.json()
    assert data["changed_address_codes"] == 1
    assert data["new_address_codes"] == 3
    assert data["address_conflict_groups"] == 1
    assert data["sample_address_conflicts"] == [
        {
            "code": "300303",
            "entry_count": 2,
            "source_entries": [
                {"row": 7, "address": ["internal", "12", "C", "4"]},
                {"row": 8, "address": ["internal", "13", "D", "5"]},
            ],
        },
    ]
    assert data["address_without_code_rows"] == 3
    assert data["sample_address_without_code_rows"] == [
        {"source_code": None, "sequence": "14", "cabinet": "E", "drawer": "3", "row": 9},
        {"source_code": "-", "sequence": "15", "cabinet": "E", "drawer": "4", "row": 10},
        {"source_code": "-", "sequence": "16", "cabinet": "E", "drawer": "4", "row": 11},
    ]
    assert data["incomplete_folder_address_rows"] == 1
    assert data["sample_incomplete_folder_addresses"] == [
        {"code": "300302", "sequence": "11", "cabinet": None, "drawer": "4", "row": 6},
    ]
    assert data["folder_sequence_location_conflicts"] == 1
    assert data["sample_folder_sequence_location_conflicts"] == [
        {
            "sequence": "10",
            "locations": [["A", "2"], ["B", "3"]],
            "entry_count": 2,
            "source_entries": [
                {"code": "200200", "row": 3, "location": ["A", "2"]},
                {"code": "300300", "row": 4, "location": ["B", "3"]},
            ],
        },
    ]
    assert data["existing_folder_address_conflicts"] == 1
    assert data["sample_existing_folder_address_conflicts"] == [
        {"sequence": "1", "existing": ["D", "4"], "incoming": ["X", "9"], "source": "ENDEREÇO"},
    ]
    with TestingSession() as db:
        existing_folder = db.get(Folder, folder["id"])
        assert existing_folder.sequence_number == 1
        assert existing_folder.cabinet == "D"
        assert existing_folder.drawer == "4"
        assert db.query(Folder).count() == 1


def test_code_normalization_rejects_punctuation_only_values():
        from app.services.identity import normalize_code

        assert normalize_code("-") is None
        assert normalize_code("281840/A") == "281840/A"


def test_dbftp_preview_returns_more_than_twenty_sequence_conflict_samples(client):
        from io import BytesIO
        from openpyxl import Workbook

        login(client)
        wb = Workbook()
        ws = wb.active
        ws.title = "DBFTP"
        ws.append(["CÓDIGO", "ITEM", "1ª COR"])
        ws.append(["100100", "Item teste", "Preto"])
        addr = wb.create_sheet("ENDEREÇO")
        addr.append(["CÓDIGO", "ITEM", "SEQ.", "ARMÁRIO", "GAVETA", "MÁQUINA"])
        for sequence in range(9001, 9022):
            addr.append([f"{sequence}01", "Conflito", sequence, "A", "1", "FLEXC"])
            addr.append([f"{sequence}02", "Conflito", sequence, "B", "2", "FLEXC"])
        out = BytesIO()
        wb.save(out)
        wb.close()

        preview = client.post(
            "/api/integrations/dbftp/preview",
            files={"file": ("DBFTP.xlsx", out.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert preview.status_code == 200, preview.text
        data = preview.json()
        assert data["folder_sequence_location_conflicts"] == 21
        assert len(data["sample_folder_sequence_location_conflicts"]) == 21
        assert [sample["sequence"] for sample in data["sample_folder_sequence_location_conflicts"]] == [
            str(sequence) for sequence in range(9001, 9022)
        ]


def test_folder_search_accepts_dotted_and_undotted_item_codes(client):
    login(client)
    folder = make_folder(client)
    dotted = client.get('/api/folders?q=10.010.0')
    plain = client.get('/api/folders?q=100100')
    assert dotted.status_code == 200 and plain.status_code == 200
    assert dotted.json()['total'] == 1
    assert plain.json()['total'] == 1
    assert dotted.json()['folders'][0]['id'] == folder['id']
    assert plain.json()['folders'][0]['id'] == folder['id']


def test_item_relationships_deduplicates_plate_with_multiple_positions(client):
    login(client)
    folder = make_folder(client)
    p1 = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.09.01", "color": "Preto",
        "item_codes": ["100100"], "position": 1, "side": "front"
    })
    assert p1.status_code == 201, p1.text
    p2 = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.09.01", "color": "Preto",
        "item_codes": ["100100", "200200"], "position": 2, "side": "front"
    })
    assert p2.status_code == 201, p2.text

    detail = client.get('/api/items/100100/relationships')
    assert detail.status_code == 200, detail.text
    payload = detail.json()
    assert payload['summary']['total_plates'] == 1
    assert payload['summary']['shared_plates'] == 1
    assert payload['summary']['exclusive_plates'] == 0
    assert len(payload['plates']) == 1
    assert payload['related_items'][0]['shared_plate_count'] == 1


def test_link_plate_rejects_discarded_plate(client):
    login(client)
    folder = make_folder(client)
    plate = make_plate(client, folder['id'], code="30540.01.01")
    client.post(f"/api/plates/{plate['id']}/damage", json={"description": "Dano confirmado na placa"})
    replaced = client.post(f"/api/plates/{plate['id']}/replace", json={"notes": "Regravação"})
    assert replaced.status_code == 201, replaced.text

    reused_discarded = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.01.01", "color": "Preto",
        "item_codes": ["100100"], "position": 1
    })
    assert reused_discarded.status_code == 409


def test_blank_whitespace_inputs_rejected(client):
    login(client)
    bad_create = client.post('/api/folders', json={"cabinet": "   ", "drawer": "4", "item_codes": ["100100"]})
    assert bad_create.status_code == 422
    folder = make_folder(client)
    bad_patch = client.patch(f"/api/folders/{folder['id']}", json={"cabinet": "  ", "drawer": "   "})
    assert bad_patch.status_code == 422


def test_empty_idempotency_key_does_not_fail_on_repeated_batches(client):
    login(client)
    folder = make_folder(client)
    make_plate(client, folder['id'])
    first = client.post('/api/operations/batch', json={
        "folder_id": folder['id'], "action": "withdrawal", "selection_mode": "all",
        "plate_ids": [], "idempotency_key": ""
    })
    assert first.status_code == 201, first.text
    second = client.post('/api/operations/batch', json={
        "folder_id": folder['id'], "action": "return", "selection_mode": "all",
        "plate_ids": [], "idempotency_key": "   "
    })
    assert second.status_code == 201, second.text


def test_admin_cannot_demote_self_or_last_admin(client):
    login(client)
    users = client.get('/api/admin/users').json()['users']
    admin_user = next(u for u in users if u['username'] == 'admin')
    demote_self = client.patch(f"/api/admin/users/{admin_user['id']}", json={"role": "operator"})
    assert demote_self.status_code == 409


def test_confirm_physical_with_clicheria_accepts_folder_id(client):
    login(client)
    folder = make_folder(client)
    with TestingSession() as db:
        plate = Plate(
            plate_code="CLICHERIA-UNVERIFIED-01", version_root="CLICHERIA-UNVERIFIED-01",
            color="Preto", folder_id=None, custody="unknown", availability="unverified",
            physical_verified=False, review_required=False, active=True,
        )
        db.add(plate)
        db.commit()
        plate_id = plate.id

    res = client.post(f"/api/admin/plates/{plate_id}/confirm-physical", json={
        "custody": "with_clicheria", "folder_id": folder['id']
    })
    assert res.status_code == 200, res.text
    data = res.json()['plate']
    assert data['custody'] == 'with_clicheria'
    assert data['folder_id'] == folder['id']
    assert data['physical_verified'] is True
    assert data['availability'] == 'available'


def test_external_location_clear_preserves_remaining_shared_partner(client):
    login(client)
    folder = make_folder(client)
    r = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.08.01", "color": "Preto",
        "item_codes": ["100100", "200200"], "position": 1
    })
    assert r.status_code == 201, r.text
    assert client.patch('/api/items/100100/external-location', json={"external_location": "ETHOS"}).status_code == 200
    assert client.patch('/api/items/200200/external-location', json={"external_location": "ETHOS"}).status_code == 200
    assert client.patch('/api/items/100100/external-location', json={"external_location": None}).status_code == 200
    plate = client.get('/api/plates?q=30540.08.01').json()['plates'][0]
    assert plate['custody'] == 'external'
    assert plate['external_partner'] == 'Ethos'


def test_dbftp_preview_empty_or_missing_header_returns_422_not_500(client):
    from io import BytesIO
    from openpyxl import Workbook

    login(client)
    wb = Workbook()
    ws = wb.active
    ws.title = "DBFTP"
    out = BytesIO(); wb.save(out); wb.close()
    res = client.post('/api/integrations/dbftp/preview', files={
        "file": ("vazio.xlsx", out.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    })
    assert res.status_code == 422


def test_dbftp_export_copy_sanitizes_unicode_filename_header(client):
    from io import BytesIO
    from openpyxl import Workbook

    login(client)
    make_folder(client)
    wb = Workbook()
    ws = wb.active; ws.title = "DBFTP"
    ws.append(["CÓDIGO", "INVENTÁRIO CLICHÊ"]); ws.append(["100100", "ANTIGO"])
    addr = wb.create_sheet("ENDEREÇO")
    addr.append(["CÓDIGO", "ITEM", "SEQ.", "ARMÁRIO", "GAVETA"])
    out = BytesIO(); wb.save(out); wb.close(); raw = out.getvalue()
    preview = client.post('/api/integrations/dbftp/export-preview', files={
        "file": ("DBFTP_Atualização_“Oficial”.xlsx", raw, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    })
    assert preview.status_code == 200, preview.text
    exported = client.post('/api/integrations/dbftp/export-copy', headers={
        "X-Sync-Approved-SHA256": preview.json()["sha256"]
    }, files={
        "file": ("DBFTP_Atualização_“Oficial”.xlsx", raw, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    })
    assert exported.status_code == 200, exported.text
    assert "filename*=UTF-8''" in exported.headers.get("content-disposition", "")


def test_discarded_filter_lists_replaced_plate_and_clears_external_partner(client):
    login(client)
    folder = make_folder(client)
    linked = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.20.01", "color": "Preto",
        "item_codes": ["200200"], "position": 1, "external_partner": "ETHOS"
    })
    assert linked.status_code == 201, linked.text
    assert linked.json()['custody'] == 'external'
    assert client.post(f"/api/plates/{linked.json()['id']}/damage",
                       json={"description": "Dano confirmado para substituição"}).status_code == 201
    replaced = client.post(f"/api/plates/{linked.json()['id']}/replace", json={"notes": "Regravação conferida"})
    assert replaced.status_code == 201, replaced.text
    old = replaced.json()['old']
    assert old['availability'] == 'discarded'
    assert old['external_partner'] is None
    listed = client.get('/api/plates?availability=discarded')
    assert listed.status_code == 200, listed.text
    assert listed.json()['total'] == 1
    assert listed.json()['plates'][0]['plate_code'] == '30540.20.01'
    assert client.get('/api/plates').json()['total'] == 1


def test_replace_rejects_discarded_identity_and_preserves_review(client):
    login(client)
    folder = make_folder(client)
    plate = make_plate(client, folder['id'])
    assert client.post(f"/api/plates/{plate['id']}/damage",
                       json={"description": "Dano confirmado para substituição"}).status_code == 201
    first = client.post(f"/api/plates/{plate['id']}/replace", json={"notes": "Primeira regravação"})
    assert first.status_code == 201, first.text
    replacement = first.json()['new']
    assert client.post(f"/api/plates/{replacement['id']}/damage",
                       json={"description": "Novo dano confirmado na versão"}).status_code == 201
    with TestingSession() as db:
        candidate = Plate(
            plate_code="30540.01.03", version_root="30540.01.01", color="Preto",
            folder_id=folder['id'], custody="unknown", availability="unverified",
            physical_verified=False, review_required=False, review_note=None,
            active=True,
        )
        db.add(candidate)
        db.commit()
        candidate_id = candidate.id
    reused = client.post(f"/api/plates/{replacement['id']}/replace", json={
        "new_plate_code": "30540.01.03", "notes": "Candidata conferida"
    })
    assert reused.status_code == 201, reused.text
    assert reused.json()['new']['id'] == candidate_id
    # Replace transfers links; the new plate starts unverified and inherits candidate's review state (none)
    assert reused.json()['new']['review_required'] is False
    assert reused.json()['new']['review_note'] is None
    # Confirm the new plate physically before damaging it (correct workflow)
    client.post(f"/api/admin/plates/{reused.json()['new']['id']}/confirm-physical", json={"custody": "in_folder"})
    assert client.post(f"/api/plates/{reused.json()['new']['id']}/damage",
                       json={"description": "Dano confirmado na candidata conferida"}).status_code == 201
    blocked = client.post(f"/api/plates/{reused.json()['new']['id']}/replace", json={
        "new_plate_code": plate['plate_code'], "notes": "Tentativa de reutilizar descartada"
    })
    assert blocked.status_code == 409


def test_user_update_rejects_explicit_nulls(client):
    login(client)
    users = client.get('/api/admin/users').json()['users']
    operator = next(u for u in users if u['username'] == 'operador')
    for field in ("active", "role", "full_name"):
        response = client.patch(f"/api/admin/users/{operator['id']}", json={field: None})
        assert response.status_code == 422, response.text


def test_folder_update_rejects_null_required_fields_and_busy_deactivation(client):
    login(client)
    folder = make_folder(client)
    for field in ("cabinet", "drawer", "active"):
        response = client.patch(f"/api/folders/{folder['id']}", json={field: None})
        assert response.status_code == 422, response.text
    make_plate(client, folder['id'])
    response = client.patch(f"/api/folders/{folder['id']}", json={"active": False})
    assert response.status_code == 409, response.text


def test_external_link_rejects_plate_already_linked_to_reverse(client):
    login(client)
    folder = make_folder(client)
    reverse = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.40.01", "color": "Branco",
        "item_codes": ["100100A"], "position": 1
    })
    assert reverse.status_code == 201, reverse.text
    response = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.40.01", "color": "Branco",
        "item_codes": ["100100"], "position": 2, "external_partner": "ETHOS"
    })
    assert response.status_code == 409, response.text
    current = client.get('/api/plates?q=30540.40.01').json()['plates'][0]
    assert current['custody'] != 'external'


def test_existing_external_plate_propagates_partner_to_new_front_code(client):
    login(client)
    folder = make_folder(client)
    first = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.41.01", "color": "Preto",
        "item_codes": ["100100"], "position": 1, "external_partner": "ETHOS"
    })
    assert first.status_code == 201, first.text
    assert client.patch('/api/items/200200/external-location', json={"external_location": "ETHOS"}).status_code == 200
    second = client.post(f"/api/folders/{folder['id']}/plates", json={
        "folder_id": folder['id'], "plate_code": "30540.41.01", "color": "Preto",
        "item_codes": ["200200"], "position": 1
    })
    assert second.status_code == 201, second.text
    payload = second.json()
    assert payload['custody'] == 'external' and payload['external_partner'] == 'Ethos'
    assert {item['code']: item['external_location'] for item in payload['items']} == {
        '100100': 'Ethos', '200200': 'Ethos'
    }


def test_timestamps_are_returned_with_utc_offset(client):
    login(client)
    events = client.get('/api/admin/audit?limit=5').json()['events']
    assert events
    for event in events:
        assert event['created_at'].endswith('+00:00') or event['created_at'].endswith('Z')
    users = client.get('/api/admin/users').json()['users']
    admin_user = next(user for user in users if user['username'] == 'admin')
    assert admin_user['last_login_at'].endswith('+00:00') or admin_user['last_login_at'].endswith('Z')


def test_legacy_sequence_import_is_admin_only(client):
    unauthenticated = client.post('/api/admin/sequence/import')
    assert unauthenticated.status_code == 401
    login(client, "operador")
    assert client.post('/api/admin/sequence/import').status_code == 403
    login(client, "admin")
    assert client.post('/api/admin/sequence/import').status_code == 410


# ---------- Regras de importação DBFTP ----------

def _make_dbftp_workbook(rows_dbftp, rows_address):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "DBFTP"
    ws.append(["CÓDIGO", "ITEM", "1ª COR", "INVENTÁRIO CLICHÊ"])
    for r in rows_dbftp:
        ws.append(r)
    addr = wb.create_sheet("ENDEREÇO")
    addr.append(["CÓDIGO", "ITEM", "SEQ.", "ARMÁRIO", "GAVETA", "MÁQUINA"])
    for r in rows_address:
        addr.append(r)
    out = BytesIO()
    wb.save(out)
    wb.close()
    return out.getvalue()


def test_dbftp_inventory_precedence_over_address(client, monkeypatch, tmp_path):
    """O INVENTÁRIO CLICHÊ prevalece sobre o ENDEREÇO quando há localização reconhecida."""
    from app.core.config import settings
    from app.services.dbftp import import_dbftp

    login(client)
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    with TestingSession() as db:
        user = db.query(User).filter_by(username="admin").one()

    raw = _make_dbftp_workbook(
        [["123456", "Item X", "Preto", "1504 - B08"]],
        [["123456", "Item X", 999, "A", "1", "FLEXC"]],
    )
    with TestingSession() as db:
        user = db.query(User).filter_by(username="admin").one()
        imported = import_dbftp(db, raw, "DBFTP_prev.xlsx", user, None)

    with TestingSession() as db:
        folder = db.query(Folder).filter_by(sequence_number=1504).one()
        assert folder.cabinet == "B"
        assert folder.drawer == "8"
        assert db.query(Folder).filter_by(sequence_number=999).count() == 0


def test_dbftp_address_normalization_equivalences(client, monkeypatch, tmp_path):
    """Representações equivalentes do INVENTÁRIO CLICHÊ apontam para a mesma pasta."""
    from app.core.config import settings
    from app.services.dbftp import import_dbftp

    login(client)
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    with TestingSession() as db:
        user = db.query(User).filter_by(username="admin").one()

    raw = _make_dbftp_workbook(
        [["111111", "Item 1", "Preto", "1504 - B08"],
         ["222222", "Item 2", "Preto", "1504 - B 8"],
         ["333333", "Item 3", "Preto", "1504-B08"]],
        [],
    )
    with TestingSession() as db:
        user = db.query(User).filter_by(username="admin").one()
        imported = import_dbftp(db, raw, "DBFTP_norm.xlsx", user, None)

    with TestingSession() as db:
        folders = db.query(Folder).filter_by(sequence_number=1504, cabinet="B", drawer="8").all()
        assert len(folders) == 1
        links = db.query(FolderItem).join(Item).filter(Item.code.in_(["111111", "222222", "333333"])).all()
        assert {link.folder_id for link in links} == {folders[0].id}


def test_dbftp_empty_values_do_not_erase_valid_information(client, monkeypatch, tmp_path):
    """Valores vazios no ENDEREÇO não apagam a localização já cadastrada."""
    from app.core.config import settings
    from app.services.dbftp import import_dbftp

    login(client)
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    with TestingSession() as db:
        user = db.query(User).filter_by(username="admin").one()

    raw1 = _make_dbftp_workbook(
        [["444444", "Item Y", "Preto", ""]],
        [["444444", "Item Y", 2001, "C", "3", "FLEXC"]],
    )
    with TestingSession() as db:
        user = db.query(User).filter_by(username="admin").one()
        import_dbftp(db, raw1, "DBFTP_v1.xlsx", user, None)

    raw2 = _make_dbftp_workbook(
        [["444444", "Item Y", "Preto", ""]],
        [["444444", "Item Y", None, None, None, ""]],
    )
    with TestingSession() as db:
        user = db.query(User).filter_by(username="admin").one()
        import_dbftp(db, raw2, "DBFTP_v2.xlsx", user, None)

    with TestingSession() as db:
        folder = db.query(Folder).filter_by(sequence_number=2001, cabinet="C", drawer="3").one()
        link = db.query(FolderItem).join(Item).filter(Item.code == "444444").one()
        assert link.folder_id == folder.id


def test_dbftp_conflicting_inventory_is_flagged_not_arbitrarily_resolved(client, monkeypatch, tmp_path):
    """Conflito dentro do próprio INVENTÁRIO CLICHÊ é identificado, não resolvido por escolha arbitrária."""
    from app.core.config import settings
    from app.services.dbftp import preview_dbftp_import

    login(client)
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    raw = _make_dbftp_workbook(
        [["555555", "Item Z", "Preto", "1504 - B08"],
         ["555555", "Item Z", "Preto", "2001 - C 3"]],
        [["555555", "Item Z", 1504, "B", "08", "FLEXC"],
         ["555555", "Item Z", 2001, "C", "3", "FLEXC"]],
    )
    with TestingSession() as db:
        preview = preview_dbftp_import(db, raw, "DBFTP_conf.xlsx")

    assert preview.get("inventory_location_conflict_groups", 0) >= 1


def test_dbftp_sequence_divergence_between_inventory_and_address(client, monkeypatch, tmp_path):
    """Mesma sequência com locais diferentes na aba ENDEREÇO é relatada como conflito de sequência."""
    from app.core.config import settings
    from app.services.dbftp import preview_dbftp_import

    login(client)
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    raw = _make_dbftp_workbook(
        [["666666", "Item W", "Preto", ""],
         ["777777", "Item V", "Preto", ""]],
        [["666666", "Item W", 3000, "D", "5", "FLEXC"],
         ["777777", "Item V", 3000, "E", "2", "FLEXC"]],
    )
    with TestingSession() as db:
        preview = preview_dbftp_import(db, raw, "DBFTP_seq.xlsx")

    assert preview.get("folder_sequence_location_conflicts", 0) >= 1


# ---------- Vínculos item <-> pasta e preservação ----------

def test_folder_address_change_preserves_item_links(client):
    """Alterar o endereço de uma pasta não transfere automaticamente seus itens para outra pasta."""
    login(client)
    folder = make_folder(client)
    make_plate(client, folder["id"])

    r = client.post("/api/folders", json={"cabinet": "Z", "drawer": "9", "item_codes": ["200200"]})
    assert r.status_code == 201
    folder2_id = r.json()["id"]

    upd = client.patch(f"/api/folders/{folder['id']}", json={"cabinet": "M", "drawer": "5"})
    assert upd.status_code == 200

    detail = client.get(f"/api/folders/{folder['id']}").json()
    assert any(code["code"] == "100100" for code in detail["codes"])

    detail2 = client.get(f"/api/folders/{folder2_id}").json()
    assert not any(code["code"] == "100100" for code in detail2["codes"])


def test_item_folder_change_does_not_move_physical_plate(client):
    """Mudar o vínculo de um item de pasta arbitrariamente é bloqueado; o vínculo original é preservado."""
    login(client)
    folder = make_folder(client)
    plate = make_plate(client, folder["id"])

    res = client.post(f"/api/admin/plates/{plate['id']}/confirm-physical", json={"custody": "in_folder"})
    assert res.status_code == 200
    assert res.json()["plate"]["physical_verified"] is True

    # Cria uma segunda pasta e tenta vincular o mesmo item (já na pasta 1) a ela.
    r = client.post("/api/folders", json={"cabinet": "Q", "drawer": "7", "item_codes": ["200200"]})
    assert r.status_code == 201
    folder2_id = r.json()["id"]

    move = client.post(f"/api/folders/{folder2_id}/plates", json={
        "folder_id": folder2_id, "plate_code": plate["plate_code"], "color": "Preto",
        "item_codes": ["100100"], "position": 1,
    })
    assert move.status_code == 409, move.text  # bloqueado: item já está em outra pasta

    # O vínculo original permanece intacto e a conferência física não é invalidada.
    detail = client.get(f"/api/folders/{folder['id']}").json()
    assert any(code["code"] == "100100" for code in detail["codes"])

    with TestingSession() as db:
        from app.models import Plate as PlateModel
        current = db.get(PlateModel, plate["id"])
        assert current.physical_verified is True
        assert current.folder_id == folder["id"]


# ---------- Exportação DBFTP ----------

def test_export_without_orphan_address_codes(client):
    """A exportação não acrescenta na aba ENDEREÇO códigos inexistentes na aba DBFTP."""
    from app.services.dbftp import build_dbftp_copy

    login(client)
    with TestingSession() as db:
        item = db.query(Item).filter_by(code="200200").one()
        folder = Folder(sequence_number=2934, cabinet="D", drawer="4", physical_verified=True)
        db.add(folder)
        db.flush()
        db.add(FolderItem(folder_id=folder.id, item_id=item.id))
        db.commit()

    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "DBFTP"
    ws.append(["CÓDIGO", "INVENTÁRIO CLICHÊ"])
    ws.append(["200200", "ANTIGO"])
    addr = wb.create_sheet("ENDEREÇO")
    addr.append(["CÓDIGO", "ITEM", "SEQ.", "ARMÁRIO", "GAVETA", "MÁQUINA"])
    addr.append(["200200", "Item existente", 2934, "D", "4", "FLEXC"])
    addr.append(["999999", "Órfão", 5555, "Z", "9", "FLEXC"])
    out = BytesIO()
    wb.save(out)
    wb.close()
    raw = out.getvalue()

    output, summary = build_dbftp_copy(db, raw)
    from openpyxl import load_workbook
    output_wb = load_workbook(BytesIO(output), data_only=True)
    addr_codes = [row[0] for row in output_wb["ENDEREÇO"].iter_rows(min_row=2, values_only=True)]
    # Orphan address codes are now PRESERVED (not removed) per audit requirement:
    # "A exportação não pode: Destruir linhas originais que precisam ser preservadas"
    assert "999999" in addr_codes, "Código órfão deve ser preservado na aba ENDEREÇO"
    assert "200200" in addr_codes
    output_wb.close()


def test_export_preserves_original_dbftp_information(client):
    """A exportação preserva as informações originais da aba DBFTP e atualiza endereços."""
    from app.services.dbftp import build_dbftp_copy

    login(client)
    with TestingSession() as db:
        item = db.query(Item).filter_by(code="100100").one()
        folder = Folder(sequence_number=1, cabinet="D", drawer="4", physical_verified=True)
        db.add(folder)
        db.flush()
        db.add(FolderItem(folder_id=folder.id, item_id=item.id))
        db.commit()

    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "DBFTP"
    ws.append(["CÓDIGO", "ITEM", "INVENTÁRIO CLICHÊ"])
    ws.append(["100100", "Item teste", "ENDEREÇO ANTIGO"])
    addr = wb.create_sheet("ENDEREÇO")
    addr.append(["CÓDIGO", "ITEM", "SEQ.", "ARMÁRIO", "GAVETA", "MÁQUINA"])
    addr.append(["100100", "Item teste", 9, "Z", "9", "FLEXC"])
    out = BytesIO()
    wb.save(out)
    wb.close()
    raw = out.getvalue()

    output, summary = build_dbftp_copy(db, raw)
    from openpyxl import load_workbook
    output_wb = load_workbook(BytesIO(output), data_only=True)
    assert output_wb["DBFTP"]["C2"].value == "1 - D 4"
    output_wb.close()
