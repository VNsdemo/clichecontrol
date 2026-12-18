"""Regression contract for navigation scroll reset in 4.8.1."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/static/js/app.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/static/css/app.css").read_text(encoding="utf-8")


def test_navigation_resets_all_main_scroll_surfaces_only_on_view_change():
    assert "function resetMainScroll()" in JS
    assert "document.scrollingElement" in JS
    assert "document.documentElement" in JS
    assert "document.body" in JS
    assert "$('.main-area')" in JS
    assert "$('#content')" in JS
    assert "const viewChanged = currentView !== view;" in JS
    assert "if (viewChanged) {\n    resetMainScroll();" in JS
    assert "requestAnimationFrame(() => requestAnimationFrame(resetMainScroll));" in JS


def test_replaced_content_disables_scroll_anchoring():
    assert "overflow-anchor:none" in CSS


def test_motion_layer_does_not_override_fixed_sidebar_layout():
    # The sidebar is fixed in the original shell. Re-declaring it relative makes
    # the long navigation stack participate in normal flow and push main-area down.
    assert ".sidebar{\n  position:fixed;" in CSS
    assert ".sidebar { position: relative; }" not in CSS
    assert "Keep the sidebar fixed" in CSS
