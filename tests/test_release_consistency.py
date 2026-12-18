from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


def test_backend_version_remains_the_installed_base_and_vanilla_entry_is_preserved():
    version = (ROOT / "VERSION.txt").read_text(encoding="utf-8").strip()
    main = (ROOT / "app/main.py").read_text(encoding="utf-8")
    assert version == "4.8.2"
    assert "APP_VERSION = _application_version()" in main
    assert "APP_TITLE" in main and "version=APP_VERSION" in main
    assert '"version": APP_VERSION' in main
    assert (ROOT / "app/static/index.html").is_file()


def test_react_release_version_and_update_manifest_exclude_operational_data():
    package = json.loads((ROOT / "frontend-react/package.json").read_text(encoding="utf-8"))
    updater = (ROOT / "UPGRADE_REACT_3_2.ps1").read_text(encoding="utf-8")
    assert package["version"] == "3.2.0"
    lock = json.loads((ROOT / "frontend-react/package-lock.json").read_text(encoding="utf-8"))
    assert lock["version"] == "3.2.0"
    assert lock["packages"][""]["version"] == "3.2.0"
    assert "backendVersion -ne '4.8.2'" in updater
    manifest = updater.split("$manifest = @(", 1)[1].split(")", 1)[0]
    assert "frontend-react\\src" in manifest
    assert "docs\\BLUEPRINT_OPERATIONAL.md" in manifest
    assert "docs\\PRODUCTION_READINESS.md" in manifest
    assert "docs\\REACT_COMPARATIVO.md" in manifest
    assert "INSTRUCOES-REACT-3.2.txt" in manifest
    assert "app\\static\\react-comparativo" not in manifest
    assert "data\\" not in manifest
    assert ".env" not in manifest
    assert "app\\main.py" not in manifest
    assert "backups\\pre-react-blueprint-3.2-" in updater
    assert "npm run typecheck" in updater
    assert "npm test -- --run" in updater
    assert "npm run build" in updater
    assert "A entrada estável / não foi alterada" in updater
