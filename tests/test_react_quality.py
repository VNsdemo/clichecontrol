from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_shared_table_is_accessible_and_only_sorts_loaded_rows():
    source = read("frontend-react/src/components/tables/DataTable.tsx")
    assert "aria-sort" in source
    assert "aria-label={`Filtrar registros carregados em ${label}`}" in source
    assert "Sorting is intentionally limited" in source
    assert "return leftValue == null ? 1 : -1;" in source
    assert "pageSize = 0" in source


def test_command_palette_supports_keyboard_navigation_and_operational_search():
    source = read("frontend-react/src/components/navigation/CommandPalette.tsx")
    assert "ArrowDown" in source and "ArrowUp" in source
    assert "event.key === 'Enter'" in source
    assert 'aria-modal="true"' in source
    assert "onSearch(query.trim())" in source
    assert "scrollIntoView?.({ block: 'nearest' })" in source


def test_react_shell_uses_lazy_features_reduced_motion_and_route_history():
    app = read("frontend-react/src/app/App.tsx")
    main = read("frontend-react/src/main.tsx")
    assert "lazy(() => import('../features/dashboard/Dashboard.tsx'))" in app
    assert "reducedMotion={prefs.animation_intensity === 'off' ? 'always' : 'user'}" in app
    assert "const reduced = useReducedMotion();" in app
    assert "addEventListener('popstate', syncRoute)" in app
    assert "addEventListener('hashchange', syncRoute)" in app
    assert "<ErrorBoundary>" in main
    assert "readRouteFromHash" in read("frontend-react/src/app/router.ts")


def test_api_client_handles_csrf_session_expiry_and_connection_state():
    api = read("frontend-react/src/services/api.ts")
    app = read("frontend-react/src/app/App.tsx")
    assert "credentials: 'same-origin'" in api
    assert "X-CSRF-Token" in api
    assert "cc:api-offline" in api and "cc:api-online" in api
    assert "cc:auth-expired" in api
    assert "addEventListener('cc:api-offline', offline)" in app
    assert "addEventListener('cc:auth-expired', expire)" in app
    assert "localStorage" not in api


def test_modal_traps_focus_and_prevents_duplicate_submission():
    modal = read("frontend-react/src/components/forms/FormModal.tsx")
    assert "document.activeElement===last" in modal
    assert "busyRef.current" in modal
    assert 'role="alert"' in modal


def test_scroll_contract_keeps_navigation_separate_from_content_scroll():
    css = read("frontend-react/src/styles.css")
    assert "body { overflow:hidden; }" in css
    assert ".cc-app { height:100vh; height:100dvh; min-height:0; overflow:hidden; }" in css
    assert ".cc-sidebar, .cc-main { min-width:0; }" in css
    assert ".cc-content { height:100%; min-height:0; overflow:auto;" in css
    assert ".cc-page-body { min-height:100%; transform:none; }" in css
    assert "@media(max-width:820px)" in css


def test_movement_submission_reuses_idempotency_key_after_uncertain_failure():
    source = read("frontend-react/src/features/movements/Movements.tsx")
    assert "newIdempotencyKey" in source
    assert "if (!idempotencyKey.current)" in source
    assert "idempotency_key: idempotencyKey.current" in source
    assert "idempotencyKey.current = '';" in source
    assert "AbortController" in source


def test_vite_8_builds_for_parallel_react_route_and_typescript_entry():
    vite = read("frontend-react/vite.config.js")
    html = read("frontend-react/index.html")
    package = json.loads(read("frontend-react/package.json"))
    assert "base: command === 'serve' ? '/' : '/react-assets/'" in vite
    assert "../app/static/react-comparativo" in vite
    assert '/src/main.tsx' in html
    assert package["version"] == "3.2.0"
    assert "typecheck" in package["scripts"] and "test" in package["scripts"]


def test_react_update_is_snapshotted_and_limited_to_parallel_interface():
    updater = read("UPGRADE_REACT_3_2.ps1")
    assert "pre-react-blueprint-3.2-" in updater
    assert "docs\\BLUEPRINT_OPERATIONAL.md" in updater
    assert "docs\\PRODUCTION_READINESS.md" in updater
    assert "INSTRUCOES-REACT-3.2.txt" in updater
    assert "frontend-react\\src" in updater
    assert "frontend-react\\index.html" in updater
    assert "app\\static\\react-comparativo" in updater
    assert "npm run typecheck" in updater
    assert "npm test -- --run" in updater
    assert "npm run build" in updater
    assert "VERSION.txt" in updater and "4.8.2" in updater
    assert "DATABASE_URL" not in updater
    assert "data\\cliche_next.db" not in updater
    manifest = updater.split("$manifest = @(", 1)[1].split(")", 1)[0]
    assert "node_modules" not in manifest
    assert "data\\" not in manifest
    assert "Rollback recusou remover caminho fora do snapshot React" in updater
    assert "backendVersion -ne" in updater
    assert "3.1.0" in updater and "3.2.0" in updater


def test_blueprint_dashboard_uses_real_api_totals_and_never_simulates_stock():
    component = read("frontend-react/src/features/dashboard/OperationalSchematic.tsx")
    dashboard = read("frontend-react/src/features/dashboard/Dashboard.tsx")
    entry = read("frontend-react/src/main.tsx")
    styles = read("frontend-react/src/styles/blueprint-operational.css")

    assert "totals: Totals" in component
    for key in ("items", "folders", "plates", "unverified_plates", "review_plates"):
        assert f"key: '{key}'" in component
    assert "Math.random" not in component
    assert "setInterval" not in component
    assert "OperationalSchematic totals={totals}" in dashboard
    assert "OperationalSchematic" in dashboard
    assert "blueprint-operational.css" in entry
    assert "@media (max-width: 700px)" in styles
    assert "prefers-reduced-motion" in styles
    assert "presença física" in component
