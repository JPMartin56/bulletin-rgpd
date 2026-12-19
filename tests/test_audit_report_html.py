"""Ordre et résumé du bilan d'audit HTML (verdict du contrôle final en tête)."""

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")
from PyQt6.QtWidgets import QApplication

from core.pdf_anonymizer import AuditReport
from ui.execution_audit_dialog import ExecutionAuditDialog, _generic_block


def test_generic_block_summarises_and_truncates() -> None:
    dets = [f"Page {i} · numéro INE : 12345678{i}AB" for i in range(7)] + ["Page 9 · date de naissance : 01/01/2010"]
    html = _generic_block(dets)
    assert "7 numéro INE" in html and "1 date de naissance" in html
    assert "… et 3 autre(s)" in html
    assert html.count("<li>") == 6


def test_final_check_comes_first() -> None:
    app = QApplication.instance() or QApplication([])
    dlg = ExecutionAuditDialog()
    dlg.roster_count = 1
    rep = AuditReport(source_file=Path("a.pdf"), output_file=Path("a_RGPD.pdf"))
    rep.matched_students = ["X Y"]
    rep.generic_detections = ["Page 1 · numéro INE : 123456789AB"]
    rep.residual_findings = ["Page 1 : numéro de téléphone encore lisible"]
    dlg._populate_final_report(rep)
    h = dlg.details_view.toHtml()
    assert h.index("Contrôle final") < h.index("Classe complète") < h.index("Détection générique")
    assert app is not None
