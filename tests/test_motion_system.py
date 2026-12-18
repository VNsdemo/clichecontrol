"""Static contract tests for the opt-in motion layer introduced in 4.8.0."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/static/js/app.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/static/css/app.css").read_text(encoding="utf-8")


def test_motion_is_gated_by_explicit_user_preference():
    assert "root.classList.toggle('fx-motion', p.motion_flair" in JS
    assert "!root.classList.contains('fx-motion')" in JS
    assert "html.fx-motion" in CSS
    assert "html[data-anim=\"off\"]" in CSS


def test_motion_has_context_specific_sequences():
    for marker in (
        "ccn-surface-arrive", "ccn-kicker-draw", "ccn-title-arrive",
        "ccn-search-dock", "ccn-dialog-arrive", "ccn-dialog-leave",
        "ccn-toast-leave", "ccn-theme-reveal",
    ):
        assert marker in CSS
    assert "--ccn-motion-delay" in JS


def test_navigation_indicator_uses_one_moving_marker():
    assert "function updateNavIndicator(animate = true)" in JS
    assert "nav-active-marker" in JS
    assert ".sidebar.has-nav-indicator" in CSS
    assert "sidebar.scrollTop" in JS


def test_dialog_focus_is_managed_and_restored():
    assert 'aria-modal="true"' in JS
    assert "focusable[0]" in JS
    assert "focusable[focusable.length - 1]" in JS
    assert "returnFocus.focus" in JS
    assert "modalFocusTrap" in JS and "document.addEventListener('focusin', modalFocusTrap, true)" in JS
    assert "event.key === 'Escape'" in JS


def test_theme_morph_is_progressive_and_pointer_is_rate_limited():
    assert "document.startViewTransition" in JS
    assert "if (!canMorph) { applyPrefs(preferences); return; }" in JS
    assert "requestAnimationFrame(() =>" in JS
    assert "event.pointerType === 'touch'" in JS


def test_reduced_motion_has_final_priority():
    assert "prefers-reduced-motion: reduce" in CSS
    assert "prefers-reduced-motion: reduce" in JS
    assert "transform: none !important" in CSS


def test_no_new_runtime_or_remote_animation_dependency():
    html = (ROOT / "app/static/index.html").read_text(encoding="utf-8")
    assert "cdn.jsdelivr.net" not in html
    assert "unpkg.com" not in html
    assert "cdnjs.cloudflare.com" not in html
    assert "localStorage" not in JS
    assert "sessionStorage" not in JS
