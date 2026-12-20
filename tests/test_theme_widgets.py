"""Zones migrées sur la palette : zones de dépôt, pastilles, bilan et Étape 4 suivent le thème en direct."""

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")
from PyQt6.QtWidgets import QApplication

from ui import theme

DARK = "Mode Sombre (Dark)"
LIGHT = "Pure Daylight (Clair)"
ACCENTS = ["#e05a2b", "#3b82f6", "#10b981", "#f59e0b", "#8b5cf6"]


@pytest.mark.parametrize("name", theme.THEME_NAMES)
@pytest.mark.parametrize("kind", list(theme.KINDS))
def test_tones_are_readable(name, kind) -> None:
    p = theme.get_palette(name)
    bg, _bd, fg = theme.tone(p, theme.KINDS[kind])
    assert theme.contrast(fg, bg) >= 4.5
    assert theme.contrast(theme.readable(theme.KINDS[kind], p.card), p.card) >= 4.5


@pytest.mark.parametrize("name", theme.THEME_NAMES)
@pytest.mark.parametrize("accent", ACCENTS)
def test_accent_tone_readable(name, accent) -> None:
    bg, _bd, fg = theme.tone(theme.get_palette(name), accent)
    assert theme.contrast(fg, bg) >= 4.5


def test_rules_cover_objects() -> None:
    css = theme.main_window_stylesheet(DARK, "#f59e0b", 14, "x.png")
    for key in ("PdfDropZone", "CsvDropZone", "BadgeAccent", "BadgeSuccess", "AuditView", "AuditBar", "TileSuccess", "StepRun", "ClearBtn", "PreviewScroll"):
        assert key in css, key


@pytest.fixture()
def window(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    app = QApplication.instance() or QApplication([])
    from ui import main_window

    monkeypatch.setattr(main_window.MainWindow, "_start_update_check", lambda self, from_hover=False: None)
    w = main_window.MainWindow()
    w.resize(1100, 900)
    w.show()
    yield w, app
    w.close()
    theme.apply_theme(theme.DEFAULT_THEME, theme.DEFAULT_ACCENT, 14)


def _px(widget, x, y) -> str:
    img = widget.grab().toImage()
    return img.pixelColor(min(x, img.width() - 1), min(y, img.height() - 1)).name()


def test_drop_zone_follows_theme_live(window) -> None:
    w, app = window
    dz = w.drop_zone
    w.settings.ui_theme = LIGHT
    w._apply_font_size(); app.processEvents()
    light = _px(dz, dz.width() - 60, 14)
    w.settings.ui_theme = DARK
    w._apply_font_size(); app.processEvents()
    dark = _px(dz, dz.width() - 60, 14)
    assert theme.luminance(light) > 0.6 and theme.luminance(dark) < 0.15


def test_drop_zone_loaded_state_is_tinted(window) -> None:
    w, app = window
    w.settings.ui_theme = DARK
    w._apply_font_size(); app.processEvents()
    dz = w.drop_zone
    dz.set_loaded_pdf(Path("/tmp/x.pdf")); app.processEvents()
    expected = theme.tone(theme.get_palette(DARK), theme.KINDS["success"])[0]
    assert _px(dz, dz.width() - 60, 14) == expected
    dz.clear(); app.processEvents()
    assert _px(dz, dz.width() - 60, 14) == theme.get_palette(DARK).field


def test_report_view_in_dark(window) -> None:
    from core.pdf_anonymizer import AuditReport

    w, app = window
    w.settings.ui_theme = DARK
    w._apply_font_size(); app.processEvents()
    panel = w.exec_panel
    assert theme.luminance(_px(panel.details_view, 30, panel.details_view.height() - 30)) < 0.15
    rep = AuditReport(source_file=Path("a.pdf"), output_file=Path("a_RGPD.pdf"))
    rep.generic_detections = ["Page 1 · numéro INE : 123456789AB"]
    panel.roster_count = 1
    panel._populate_final_report(rep)
    assert panel.details_view.toPlainText().strip()


def test_html_blocks_fix_their_text_color() -> None:
    src = open("ui/execution_audit_dialog.py", encoding="utf-8").read()
    assert "<div style='background:" not in src  # chaque bloc clair fixe sa couleur de texte


def test_audit_states_toggle(window) -> None:
    w, app = window
    p = w.exec_panel
    p._set_progress_theme(True)
    assert p.progress_bar.property("done") == "yes" and p.header_badge.objectName() == "BadgeSuccess"
    p._set_progress_theme(False)
    assert p.progress_bar.property("done") == "no" and p.header_badge.objectName() == "BadgeAccent"
    p._on_progress(1, "running", 10, "x")
    assert p._step_labels[1][0].objectName() == "StepRun"
    p._on_progress(1, "done", 20, "x")
    assert p._step_labels[1][0].objectName() == "StepDone"


def test_no_hardcoded_light_fills_left() -> None:
    for f in ("ui/drop_zone.py", "ui/exploitation_panel.py"):
        s = open(f, encoding="utf-8").read()
        for bad in ("background-color: #f8fafc", "background-color: #f0fdf4", "background-color: #fff7ed", "background-color: #ffffff; color: #0f172a"):
            assert bad not in s, (f, bad)
