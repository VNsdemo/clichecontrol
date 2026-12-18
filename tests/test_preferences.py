"""Preferências visuais individuais (4.5.0): endpoints, validação, isolamento e auditoria."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.models import User, UserPreference
from app.main import app

engine_test = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine_test, autoflush=False, autocommit=False)

DEFAULTS = {
    "theme": "industrial-command",
    "animation_intensity": "normal",
    "glass_effects": False,
    "accent_color": "#ffb020",
    "primary_color": "#f97316",
    "density": "normal",
    "visual_intensity": "standard",
    "gradients": False,
    "motion_flair": False,
    "background_effects": False,
}


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine_test)
    Base.metadata.create_all(engine_test)
    with TestingSession() as db:
        db.add(User(username="admin", full_name="Admin Teste", password_hash=hash_password("senha-super-segura-123"), role="admin"))
        db.add(User(username="operador", full_name="Operador Teste", password_hash=hash_password("senha-super-segura-123"), role="operator"))
        db.commit()

    def override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as c:
        c.get("/api/csrf")
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine_test)


def login(client, username="admin"):
    response = client.post("/api/auth/login", json={"username": username, "password": "senha-super-segura-123"})
    assert response.status_code == 200, response.text
    client.headers.update({"X-CSRF-Token": client.cookies.get("ccn_csrf")})
    return response.json()


def payload(**overrides):
    return {**DEFAULTS, **overrides}


def only_prefs(data):
    return {key: data[key] for key in DEFAULTS}


def test_defaults_are_returned_when_no_row_exists(client):
    login(client, "admin")
    data = client.get("/api/me/preferences").json()
    assert data == {**DEFAULTS, "updated_at": None}


def test_login_and_me_embed_default_preferences(client):
    body = login(client, "admin")
    assert body["preferences"]["theme"] == "industrial-command"
    me = client.get("/api/auth/me").json()
    assert me["preferences"] == {**DEFAULTS, "updated_at": None}


def test_save_and_retrieve_preferences_round_trip(client):
    login(client, "admin")
    sent = payload(theme="precision-light", animation_intensity="subtle", glass_effects=True,
                  accent_color="#22D3EE", primary_color="#1F6FEB", density="relaxed",
                  visual_intensity="vivid", gradients=True, motion_flair=True, background_effects=True)
    saved = client.put("/api/me/preferences", json=sent)
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["theme"] == "precision-light"
    assert body["animation_intensity"] == "subtle"
    assert body["glass_effects"] is True
    assert body["accent_color"] == "#22d3ee"
    assert body["primary_color"] == "#1f6feb"
    assert body["density"] == "relaxed"
    assert body["visual_intensity"] == "vivid"
    assert body["gradients"] is True
    assert body["motion_flair"] is True
    assert body["background_effects"] is True
    assert body["updated_at"]

    again = client.get("/api/me/preferences").json()
    assert only_prefs(again) == only_prefs(body)


def test_saving_defaults_restores_persisted_preferences(client):
    login(client, "admin")
    client.put("/api/me/preferences", json=payload(theme="graphite-executive", visual_intensity="muted"))
    restored = client.put("/api/me/preferences", json=payload())
    assert restored.status_code == 200
    assert only_prefs(restored.json()) == DEFAULTS
    assert only_prefs(client.get("/api/me/preferences").json()) == DEFAULTS


def test_preferences_persist_for_a_new_login_session(client):
    login(client, "admin")
    client.put("/api/me/preferences", json=payload(theme="midnight-control"))
    login(client, "admin")
    assert client.get("/api/me/preferences").json()["theme"] == "midnight-control"


def test_invalid_theme_is_rejected(client):
    login(client, "admin")
    assert client.put("/api/me/preferences", json=payload(theme="neon-retro")).status_code == 422


def test_invalid_animation_density_and_intensity_are_rejected(client):
    login(client, "admin")
    assert client.put("/api/me/preferences", json=payload(animation_intensity="turbo")).status_code == 422
    assert client.put("/api/me/preferences", json=payload(density="micro")).status_code == 422
    assert client.put("/api/me/preferences", json=payload(visual_intensity="maximum")).status_code == 422


@pytest.mark.parametrize("accent", ["#12345", "123456", "#GGHHII", "#f59e0bb", "transparent"])
def test_invalid_accent_color_is_rejected(client, accent):
    login(client, "admin")
    assert client.put("/api/me/preferences", json=payload(accent_color=accent)).status_code == 422


@pytest.mark.parametrize("primary", ["#1234", "0f172a", "#ZZ9988", "#1f6febb"])
def test_invalid_primary_color_is_rejected(client, primary):
    login(client, "admin")
    assert client.put("/api/me/preferences", json=payload(primary_color=primary)).status_code == 422


def test_unknown_fields_are_rejected_including_user_id(client):
    login(client, "admin")
    assert client.put("/api/me/preferences", json={**payload(), "user_id": 2}).status_code == 422
    assert client.put("/api/me/preferences", json={**payload(), "custom_css": "body{display:none}"}).status_code == 422


def test_operator_cannot_change_admin_preferences_and_vice_versa(client):
    admin_body = login(client, "admin")
    admin_id = admin_body["user"]["id"]
    client.put("/api/me/preferences", json=payload(theme="graphite-executive", accent_color="#101010"))
    client.headers.clear()  # encerra sessão do ADM sem tocar cookies persistidos

    operator_body = login(client, "operador")
    operator_id = operator_body["user"]["id"]
    assert operator_id != admin_id
    assert client.get("/api/me/preferences").json()["theme"] == "industrial-command"

    saved = client.put("/api/me/preferences", json=payload(theme="blueprint-studio", primary_color="#0f766e"))
    assert saved.status_code == 200, saved.text
    assert saved.json()["theme"] == "blueprint-studio"

    with TestingSession() as db:
        rows = {row.user_id: row for row in db.query(UserPreference).all()}
        assert set(rows) == {admin_id, operator_id}
        assert rows[admin_id].theme == "graphite-executive"
        assert rows[operator_id].theme == "blueprint-studio"


def test_legacy_stored_theme_is_served_mapped_to_new_identity(client):
    login(client, "admin")
    with TestingSession() as db:
        db.add(UserPreference(user_id=1, theme="minimal-dark", animation_intensity="normal",
                              glass_effects=False, accent_color="#f59e0b", primary_color="#3b82f6",
                              density="normal", visual_intensity="standard", gradients=False,
                              background_effects=False))
        db.commit()
    served = client.get("/api/me/preferences").json()
    assert served["theme"] == "blueprint-studio"
    assert served["accent_color"] == "#f59e0b"
    assert served["motion_flair"] is False


def test_admin_user_listing_does_not_expose_preferences(client):
    login(client, "admin")
    client.put("/api/me/preferences", json=payload(theme="midnight-control"))
    users = client.get("/api/admin/users").json()["users"]
    assert users and all("preferences" not in u for u in users)
    assert all("primary_color" not in u for u in users)


def test_preference_updates_are_audited(client):
    login(client, "admin")
    client.put("/api/me/preferences", json=payload(theme="liquid-glass", primary_color="#38BDF8"))
    events = client.get("/api/admin/audit?limit=50").json()["events"]
    matching = [e for e in events if e["action"] == "update_preferences"]
    assert matching, "Esperava evento de auditoria update_preferences."
    event = matching[0]
    assert event["entity_type"] == "user"
    assert event["details"]["theme"] == "liquid-glass"
    assert event["details"]["primary_color"] == "#38bdf8"
