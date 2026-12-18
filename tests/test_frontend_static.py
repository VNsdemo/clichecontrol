"""Verificações estáticas do frontend de personalização visual e motion design (4.8.1).

Sem navegador automatizado neste ambiente, estes testes garantem o contrato
estrutural: seis identidades visuais completas, controles individuais
(primária/destaque/intensidade/densidade/animações/vidro/gradientes/fundo),
integração nos fluxos de login/boot/logout, ausência de códigos fictícios na
linguagem da interface e blindagem de overflow no CSS.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEMES = [
    "industrial-command",
    "liquid-glass",
    "precision-light",
    "midnight-control",
    "graphite-executive",
    "blueprint-studio",
]
LEGACY_THEMES = [
    "industrial-dark", "clean-light", "minimal-dark",
    "midnight-blue", "graphite-pro",
]


def _read(*parts) -> str:
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


def test_css_declares_all_six_identities_with_token_blocks():
    css = _read("app", "static", "css", "app.css")
    for theme in THEMES:
        assert f'[data-theme="{theme}"]' in css, theme
    assert css.count("[data-theme=") >= len(THEMES) + 3


def test_css_keeps_existing_component_selectors_untouched():
    css = _read("app", "static", "css", "app.css")
    for selector in (
        ".btn-primary", ".btn-secondary", ".data-table tbody tr:hover td",
        ".panel-head", ".badge-accent", ".sidebar", ".topbar", ".modal-backdrop",
        ".nav-item.active", ".login-art", ".page-loading::before",
    ):
        assert selector in css, selector
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "@media (prefers-contrast: high)" in css


def test_css_declares_preference_control_hooks_and_overflow_hardening():
    css = _read("app", "static", "css", "app.css")
    for hook in (
        'html[data-anim="off"]', 'html[data-anim="subtle"]',
        'html[data-density="compact"]', 'html[data-density="relaxed"]',
        'html[data-intensity="muted"]', 'html[data-intensity="vivid"]',
        "html.fx-glass", "html.fx-bg", "html.fx-depth", "html.fx-motion",
        ".tg-card", ".tg-thumb", ".tg-grid", ".pref-actions",
        ".badge{max-width:100%", ".data-table tbody td{word-break:break-word",
        ".toolbar-left>.searchbar", ".relationship-grid{gap:var(--space-6)",
    ):
        assert hook in css, hook


def test_index_html_wires_appearance_navigation_version_and_cache_busting():
    html = _read("app", "static", "index.html")
    assert 'data-view="appearance"' in html
    assert html.count("?v=4.8.2-r1") == 2
    assert "4.4.0-r22" not in html and "4.4.1-r1" not in html and "4.5.0-r1" not in html
    assert "Clichê Control 4.8.2" in html
    assert "v4.8.2" in html and 'class="side-build">04.6<' not in html
    assert 'pp-brand-logo" src="/static/assets/pp-print-logo.png"' in html


def test_app_js_applies_theme_after_login_and_resets_on_logout():
    js = _read("app", "static", "js", "app.js")
    for fragment in (
        "const PREF_DEFAULTS",
        "const THEME_ALIASES",
        "function applyPrefs(",
        "function resetPrefsVisual()",
        "async function loadPrefs()",
        "async function renderAppearance()",
        "function wirePrefsControls()",
        "await showApp(d.user,d.preferences)",
        "api('/api/auth/me')",
        "appearance: () => renderAppearance()",
        "'/api/me/preferences'",
        "appearance:'APARÊNCIA'",
        "root.dataset.intensity",
        "root.classList.toggle('fx-depth'",
        "root.classList.toggle('fx-motion'",
        "root.classList.toggle('fx-motion', p.motion_flair",
        "setProperty('--primary'",
        "motion_flair",
    ):
        assert fragment in js, fragment


def test_app_js_gallery_covers_all_six_identities_with_controls():
    js = _read("app", "static", "js", "app.js")
    for theme in THEMES:
        assert f"['{theme}'," in js, theme
    assert "aurora-glass', '" not in js
    assert "obsidian-motion', '" not in js
    assert "porcelain-light', '" not in js
    assert "aria-pressed=" in js and "PRÉVIA AO VIVO" in js
    for control in (
        'id="pref-primary"', 'id="pref-accent"', 'id="pref-intensity"',
        'id="pref-density"', 'id="pref-anim"', 'id="pref-glass"',
        'id="pref-depth"', 'id="pref-motion"', 'id="pref-bgfx"', 'id="prefs-save"',
        'id="prefs-cancel"', 'id="prefs-reset"',
    ):
        assert control in js, control


def test_app_js_maps_legacy_themes_to_new_identities():
    js = _read("app", "static", "js", "app.js")
    for legacy in LEGACY_THEMES:
        assert f"'{legacy}':" in js, legacy


def test_preferences_are_never_persisted_in_browser_storage():
    js = _read("app", "static", "js", "app.js")
    assert "localStorage" not in js
    assert "sessionStorage" not in js


def test_palette_colors_are_only_applied_as_css_variables():
    js = _read("app", "static", "js", "app.js")
    assert "setProperty('--accent'" in js
    assert "setProperty('--primary'" in js
    appearance_view = js.split("async function renderAppearance")[1].split("function showLogin")[0]
    assert "insertAdjacentHTML" not in appearance_view


def test_interface_language_uses_item_code_and_cobol_without_fictional_samples():
    js = _read("app", "static", "js", "app.js")
    for fictional in ("37.546.5", "47.321.2", "37.545.3", "375453", "30540.01.01", "37.123.4", "47.111.1", "data-dashboard-query"):
        assert fictional not in js, fictional
    assert "Código do item" in js
    assert "COBOL" in js
    dashboard = js.split("async function renderDashboard")[1].split("async function renderAdminCenter")[0]
    assert "Códigos do item ativos" in dashboard
    assert "COBOLs cadastrados" in dashboard
    assert "prefixo 37" not in dashboard.lower() and "prefixo 47" not in dashboard.lower()
    html = _read("app", "static", "index.html")
    assert "Código do item, COBOL, impressão, GAR ou pasta" in html


def test_admin_center_uses_coherent_icon_glyphs():
    js = _read("app", "static", "js", "app.js")
    assert "'pawn'" not in js and "'gear'" not in js
    admin_view = js.split("async function renderAdminCenter")[1].split("async function loadFolders")[0]
    for glyph in ("⇄", "☰", "⚑", "▤"):
        assert glyph in admin_view, glyph
    assert "source_kind=dbftp" in admin_view and "source_kind=cliches" in admin_view
    assert "confirm-folder-seq" in admin_view and "confirm-plate-seq" in admin_view
    assert "Próximo NÚMERO de Cliches.xlsx" in admin_view


def test_v48_visual_experience_and_operational_language():
    html = _read("app", "static", "index.html")
    js = _read("app", "static", "js", "app.js")
    css = _read("app", "static", "css", "app.css")
    assert 'CONTROLE FÍSICO' in html
    assert 'ACERVO' not in html.upper()
    assert 'pp-print-logo.png' in html
    assert 'acervo' not in js.lower()
    assert '--glass-pointer-x' in js and '--glass-pointer-y' in js
    assert 'glass-drift-a' in css and 'glass-drift-b' in css
    assert 'radial-gradient(380px circle at var(--glass-pointer-x) var(--glass-pointer-y)' in css
    assert 'data-theme="blueprint-studio"' in css
    assert 'data-theme="graphite-executive"' in css
    assert 'prefers-reduced-motion:reduce' in css


def test_v48_motion_is_opt_in_contextual_and_accessible():
    js = _read("app", "static", "js", "app.js")
    css = _read("app", "static", "css", "app.css")
    assert "!root.classList.contains('fx-motion')" in js
    assert "function prepareContentEntrance(content)" in js
    assert "--ccn-motion-delay" in js
    assert "function updateNavIndicator(animate = true)" in js
    assert "nav-active-marker" in js
    assert "function applyThemePreview(preferences)" in js
    assert "document.startViewTransition" in js
    assert "aria-modal=\"true\"" in js
    assert "focusable[0]" in js and "focusable[focusable.length - 1]" in js
    for hook in (
        "ccn-surface-arrive", "ccn-kicker-draw", "ccn-search-dock",
        "ccn-dialog-arrive", "ccn-dialog-leave", "ccn-toast-leave",
        "ccn-theme-reveal", ".sidebar.has-nav-indicator",
        "prefers-reduced-motion: reduce", "html[data-anim=\"off\"]",
    ):
        assert hook in css, hook
    assert "localStorage" not in js and "sessionStorage" not in js
