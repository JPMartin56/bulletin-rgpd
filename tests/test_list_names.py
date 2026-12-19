"""Un nom présent dans les listes est toujours masqué, même s'il ressemble à un mot courant."""

from pathlib import Path

import pymupdf

from config import AppSettings
from core.pdf_anonymizer import process_bulletins_pdf, verify_output_pdf
from core.roster import parse_roster_text


def _make(path: Path) -> None:
    doc = pymupdf.open()
    p = doc.new_page()
    p.insert_text((50, 100), "Bulletin de DUPONT Camille")
    p.insert_text((50, 130), "Professeur principal : ENSEIGNANT Paul")
    p.insert_text((50, 160), "Mathematiques : 14/20 - Bon trimestre.")
    doc.save(str(path))
    doc.close()


def _text(path: Path) -> str:
    d = pymupdf.open(str(path))
    t = "".join(pg.get_text("text") for pg in d)
    d.close()
    return t


def test_common_word_name_from_list_is_masked(tmp_path: Path) -> None:
    src, out = tmp_path / "a.pdf", tmp_path / "a_RGPD.pdf"
    _make(src)
    roster = parse_roster_text("DUPONT Camille")
    teachers = parse_roster_text("ENSEIGNANT Paul")
    report = process_bulletins_pdf(src, out, roster, AppSettings(keep_teacher_first_name=False), teachers=teachers)
    txt = _text(out)
    assert "ENSEIGNANT" not in txt and "Paul" not in txt and "DUPONT" not in txt
    assert "Bon trimestre" in txt
    assert report.residual_findings == []


def test_final_check_flags_common_word_name_leftover(tmp_path: Path) -> None:
    pdf = tmp_path / "leak.pdf"
    _make(pdf)
    findings = verify_output_pdf(pdf, [], parse_roster_text("ENSEIGNANT Paul"), AppSettings())
    joined = " | ".join(findings)
    assert "nom de famille d'un collègue" in joined and "ENSEIGNANT" not in joined
