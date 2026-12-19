"""Demande du mot de passe d'ouverture dans l'interface (PDF protégé)."""

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pymupdf
import pytest

pytest.importorskip("PyQt6")
from PyQt6.QtWidgets import QApplication, QInputDialog, QMessageBox


def _protected(path: Path) -> None:
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 90), "Bulletin de DUPONT Camille")
    doc.save(str(path), encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="pronote2026", owner_pw="admin2026")
    doc.close()


@pytest.fixture()
def window(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    app = QApplication.instance() or QApplication([])
    from ui import main_window

    monkeypatch.setattr(main_window.MainWindow, "_start_update_check", lambda self, from_hover=False: None)
    w = main_window.MainWindow()
    yield w
    w.close()
    assert app is not None


def test_plain_pdf_needs_no_password(window, tmp_path) -> None:
    p = tmp_path / "plain.pdf"
    doc = pymupdf.open(); doc.new_page(); doc.save(str(p)); doc.close()
    assert window._resolve_pdf_password(p) == (True, None)


def test_wrong_then_right_password(window, tmp_path, monkeypatch) -> None:
    p = tmp_path / "prot.pdf"
    _protected(p)
    answers = iter([("faux", True), ("pronote2026", True)])
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: next(answers))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: None)
    assert window._resolve_pdf_password(p) == (True, "pronote2026")
    # mémorisé pour ce fichier : plus de question
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: pytest.fail("ne doit pas redemander"))
    assert window._resolve_pdf_password(p) == (True, "pronote2026")


def test_cancel_and_three_failures(window, tmp_path, monkeypatch) -> None:
    p = tmp_path / "prot.pdf"
    _protected(p)
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("", False))
    assert window._resolve_pdf_password(p) == (False, None)
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("faux", True))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: None)
    assert window._resolve_pdf_password(p) == (False, None)
