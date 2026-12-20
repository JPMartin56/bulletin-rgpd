"""Thèmes : contrastes, accent adaptatif, rendu des boîtes système et application en direct."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")
from PyQt6.QtWidgets import QApplication, QMessageBox

from ui import theme

ACCENTS = ["#e05a2b", "#3b82f6", "#10b981", "#f59e0b", "#8b5cf6"]


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_five_themes_and_fallback() -> None:
    assert len(theme.THEME_NAMES) == 5 and theme.THEME_NAMES[0] == "Pure Daylight (Clair)"
    assert theme.get_palette("inconnu") is theme.PALETTES[theme.DEFAULT_THEME]


@pytest.mark.parametrize("name", theme.THEME_NAMES)
def test_text_is_readable(name) -> None:
    p = theme.get_palette(name)
    assert theme.contrast(p.text, p.bg) >= 7
    assert theme.contrast(p.text, p.card) >= 7
    assert theme.contrast(p.muted, p.card) >= 4.5
    assert (theme.luminance(p.bg) < 0.1) if p.dark else (theme.luminance(p.bg) > 0.5)


@pytest.mark.parametrize("accent", ACCENTS)
def test_button_text_readable_on_every_accent(accent) -> None:
    assert theme.contrast(accent, theme.on_accent(accent)) >= 3.0


def test_on_accent_choices() -> None:
    assert theme.on_accent("#e05a2b") == "#ffffff"  # l'orange historique garde son texte blanc
    assert theme.on_accent("#f59e0b") == "#0f172a"  # l'ambre, trop clair, passe en texte foncé


def test_invalid_accent_falls_back() -> None:
    assert theme.DEFAULT_ACCENT in theme.build_app_stylesheet("Mode Sombre (Dark)", "pas-une-couleur")


@pytest.mark.parametrize("name", theme.THEME_NAMES)
def test_system_message_box_follows_theme(app, name) -> None:
    theme.apply_theme(name, "#3b82f6", 14)
    box = QMessageBox(QMessageBox.Icon.Warning, "Titre", "Message")
    box.show()
    app.processEvents()
    img = box.grab().toImage()
    assert img.pixelColor(3, 3).name() == theme.get_palette(name).bg
    box.close()
    theme.apply_theme(theme.DEFAULT_THEME, theme.DEFAULT_ACCENT, 14)


def test_main_window_and_settings_dialog_in_dark(app, tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    from ui import main_window
    from ui.settings_dialog import SettingsDialog

    monkeypatch.setattr(main_window.MainWindow, "_start_update_check", lambda self, from_hover=False: None)
    w = main_window.MainWindow()
    w.settings.ui_theme = "Mode Sombre (Dark)"
    w._apply_font_size()
    css = w.styleSheet()
    dark = theme.PALETTES["Mode Sombre (Dark)"]
    assert dark.bg in css and "background-color: #ffffff; color: #1e293b" not in css
    dlg = SettingsDialog(w.settings, w)
    assert dark.bg in dlg.styleSheet()
    assert dlg.combo_theme.count() == 5
    dlg.close()
    w.close()
    theme.apply_theme(theme.DEFAULT_THEME, theme.DEFAULT_ACCENT, 14)
