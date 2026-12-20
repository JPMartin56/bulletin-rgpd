"""Barre des étapes : pas de boutons de défilement, titres abrégés, boutons éventuels au thème."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")
from PyQt6.QtWidgets import QApplication, QToolButton

from ui import theme


@pytest.fixture()
def window(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    app = QApplication.instance() or QApplication([])
    from ui import main_window

    monkeypatch.setattr(main_window.MainWindow, "_start_update_check", lambda self, from_hover=False: None)
    w = main_window.MainWindow()
    w.show()
    yield w, app
    w.close()
    theme.apply_theme(theme.DEFAULT_THEME, theme.DEFAULT_ACCENT, 14)


def test_no_scroll_buttons_even_when_cramped(window) -> None:
    w, app = window
    w.settings.ui_font_size = 22
    w._apply_font_size()
    w.resize(760, 700)
    app.processEvents()
    tb = w.steps_tabs.tabBar()
    assert tb.usesScrollButtons() is False
    assert not [b for b in tb.findChildren(QToolButton) if b.isVisible()]
    assert tb.tabRect(tb.count() - 1).right() <= tb.width() + 2


def test_roomy_window_keeps_full_titles(window) -> None:
    w, app = window
    w.settings.ui_font_size = 15
    w._apply_font_size()
    w.resize(1300, 800)
    app.processEvents()
    tb = w.steps_tabs.tabBar()
    assert tb.tabRect(3).right() <= tb.width()


def test_tool_button_rules_follow_accent() -> None:
    css = theme.main_window_stylesheet("Mode Sombre (Dark)", "#e05a2b", 14, "x.png")
    assert "QTabBar QToolButton:hover { background-color: #e05a2b" in css
