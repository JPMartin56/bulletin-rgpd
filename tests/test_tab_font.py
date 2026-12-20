"""Les titres des étapes sont plus grands et suivent la taille de police des préférences."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")
from PyQt6.QtWidgets import QApplication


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


def test_tab_font_follows_ui_size(window) -> None:
    w, app = window
    tb = w.steps_tabs.tabBar()
    w.settings.ui_font_size = 15
    w._apply_font_size(); app.processEvents()
    assert tb.font_px == 16 and "font-size: 16px" in w.steps_tabs.styleSheet()
    w0 = tb.tabRect(0).width()
    w.settings.ui_font_size = 20
    w._apply_font_size(); app.processEvents()
    assert tb.font_px == 21 and tb.tabRect(0).width() > w0
