"""Fenêtre principale : le volet des étapes et les cartes suivent le thème (mode sombre cohérent)."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")
from PyQt6.QtWidgets import QApplication

from ui import theme


@pytest.fixture()
def window(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    app = QApplication.instance() or QApplication([])
    from ui import main_window

    monkeypatch.setattr(main_window.MainWindow, "_start_update_check", lambda self, from_hover=False: None)
    w = main_window.MainWindow()
    yield w
    w.close()
    theme.apply_theme(theme.DEFAULT_THEME, theme.DEFAULT_ACCENT, 14)
    assert app is not None


@pytest.mark.parametrize("name", theme.THEME_NAMES)
def test_cards_follow_theme(window, name) -> None:
    window.settings.ui_theme = name
    window._apply_font_size()
    css = window.steps_tabs.styleSheet()
    assert f"background-color: {theme.get_palette(name).card}" in css


def test_dark_pane_is_dark(window) -> None:
    window.settings.ui_theme = "Mode Sombre (Dark)"
    window._apply_font_size()
    css = window.steps_tabs.styleSheet()
    pane = css.split("background:")[1].split(";")[0].strip()
    assert theme.luminance(pane) < 0.15
    assert theme.contrast(theme.get_palette("Mode Sombre (Dark)").text, pane) >= 7


def test_no_hardcoded_dark_text_on_labels() -> None:
    src = open("ui/main_window.py", encoding="utf-8").read()
    for bad in ("color: #0f172a; background: transparent", "color: #475569; font-weight", "color: #334155; font-size"):
        assert bad not in src
