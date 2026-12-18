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
    assert '<MotionConfig reducedMotion="user">' in app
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
    assert package["version"] == "2.0.0"
    assert "typecheck" in package["scripts"] and "test" in package["scripts"]


def test_react_update_is_snapshotted_and_limited_to_parallel_interface():
    updater = read("UPGRADE_REACT_EXPERIENCE_2_0.ps1")
    assert "pre-react-experience-2.0-" in updater
    assert "docs\\REACT_EXPERIENCE_2_0.md" in updater
    assert "INSTRUCOES-REACT-COMPARATIVO.txt" in updater
    assert "INSTRUCOES-ATUALIZACAO-4.8.2.txt" in updater
    assert "frontend-react\\src" in updater
    assert "frontend-react\\index.html" in updater
    assert "app\\static\\react-comparativo" in updater
    assert "VERSION.txt" in updater and "4.8.2" in updater
    assert "DATABASE_URL" not in updater
    assert "data\\cliche_next.db" not in updater
    assert "node_modules" not in updater
    assert "Rollback recusou remover caminho fora do snapshot React" in updater
