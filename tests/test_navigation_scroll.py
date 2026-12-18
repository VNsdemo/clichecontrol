"""Regression contracts for navigation scrolling and fixed sidebar layout."""
from pathlib import Path
import re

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


def test_sidebar_remains_fixed_in_desktop_layout():
    assert re.search(r"(?s)\.sidebar\s*\{[^}]*position\s*:\s*fixed", CSS)
    assert ".sidebar { position: relative; }" not in CSS


def test_motion_shell_does_not_create_fixed_position_containing_block():
    # Transform/filter/perspective on the shell would change the containing block
    # of the fixed sidebar, causing it to scroll with the page.
    assert "html.fx-motion .app-shell{animation:ccn-shell-enter var(--trans-slow) both}" in CSS
    match = re.search(r"@keyframes\s+ccn-shell-enter\s*\{([^}]*)\}", CSS)
    assert match, "Opacity-only shell animation must exist"
    keyframe_body = match.group(1).lower()
    for forbidden in ("transform", "filter", "perspective"):
        assert forbidden not in keyframe_body
    assert "html.fx-motion .app-shell{animation:ccn-rise" not in CSS


def test_motion_shell_rule_is_explicitly_documented():
    assert "Never transform/filter the app shell" in CSS
