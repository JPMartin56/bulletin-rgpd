"""Fenêtres secondaires (aide, à propos, journal, visionneuses, éditeur, bilan) : elles suivent le thème."""

import inspect
import os
import re
from collections import Counter
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pymupdf
import pytest

pytest.importorskip("PyQt6")
from PyQt6.QtWidgets import QApplication, QPlainTextEdit, QTextBrowser

from ui import theme

FILES = ["missing_files_dialog", "log_dialog", "audit_viewer", "audit_report_dialog", "progress_dialog", "template_editor", "dialogs"]


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture()
def pdf(tmp_path) -> Path:
    p = tmp_path / "f.pdf"
    d = pymupdf.open()
    d.new_page().insert_text((72, 100), "Bulletin fictif")
    d.save(str(p))
    d.close()
    return p


def _mode(img) -> str:
    c: Counter = Counter()
    for x in range(0, img.width(), 5):
        for y in range(0, img.height(), 5):
            c[img.pixelColor(x, y).name()] += 1
    return c.most_common(1)[0][0]


def _dialogs(pdf, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    from core.pdf_anonymizer import AuditReport
    from core.sys_logger import log_error
    from ui.audit_report_dialog import AuditReportDialog
    from ui.audit_viewer import AuditViewerDialog
    from ui.dialogs import AboutDialog, HelpDialog
    from ui.log_dialog import SystemLogDialog
    from ui.missing_files_dialog import MissingFilesDialog
    from ui.progress_dialog import ProgressExecutionDialog
    from ui.template_editor import TemplateEditorDialog

    try:
        log_error("Test", "Erreur fictive")
    except Exception:
        pass
    rep = AuditReport(source_file=pdf, output_file=pdf)
    rep.matched_students = ["A B"]
    kw = {"roster_count": 1} if "roster_count" in inspect.signature(AuditReportDialog).parameters else {}
    return [
        MissingFilesDialog(True, True), SystemLogDialog(), HelpDialog(), AboutDialog(),
        AuditViewerDialog(pdf), TemplateEditorDialog(pdf, []), ProgressExecutionDialog(),
        AuditReportDialog(rep, **kw),
    ]


@pytest.mark.parametrize("name", theme.THEME_NAMES)
def test_every_dialog_follows_theme(app, pdf, tmp_path, monkeypatch, name) -> None:
    theme.apply_theme(name, "#f59e0b", 14)
    p = theme.get_palette(name)
    for dlg in _dialogs(pdf, tmp_path, monkeypatch):
        assert dlg.objectName() == "TDlg", type(dlg).__name__
        dlg.show()
        app.processEvents()
        img = dlg.grab().toImage()
        assert img.pixelColor(2, 2).name() == p.bg, (type(dlg).__name__, name)
        for edit in dlg.findChildren((QPlainTextEdit, QTextBrowser)):
            if edit.isVisible() and edit.width() > 60:
                assert _mode(edit.grab().toImage()) == p.field, (type(dlg).__name__, name)
        dlg.close()
    theme.apply_theme(theme.DEFAULT_THEME, theme.DEFAULT_ACCENT, 14)


def test_help_html_is_readable_in_dark(app) -> None:
    from ui.dialogs import _themed_html

    theme.apply_theme("Mode Sombre (Dark)", "#e05a2b", 14)
    out = _themed_html('<div style="color: #1e293b;"><b style="color: #c2410c;">T</b></div>')
    p = theme.get_palette("Mode Sombre (Dark)")
    assert "#1e293b" not in out and "#c2410c" not in out
    col = re.search(r"<b style=\"color: (#[0-9a-f]{6});", out).group(1)
    assert theme.contrast(col, p.field) >= 4.5
    theme.apply_theme(theme.DEFAULT_THEME, theme.DEFAULT_ACCENT, 14)


def test_single_help_dialog_and_no_light_fills() -> None:
    assert len(re.findall(r"^class HelpDialog\(", open("ui/dialogs.py", encoding="utf-8").read(), re.M)) == 1
    for f in FILES:
        s = open(f"ui/{f}.py", encoding="utf-8").read()
        assert not re.search(r"background-color:\s*#(ffffff|f8fafc|f1f5f9|fff7ed|f0fdf4|eff6ff|fdf6f3)", s), f


def test_current_palette_tracks_theme(app) -> None:
    theme.apply_theme("Mode Sombre (Dark)", "#e05a2b", 14)
    assert theme.current_palette().dark
    theme.apply_theme(theme.DEFAULT_THEME, theme.DEFAULT_ACCENT, 14)
    assert not theme.current_palette().dark
