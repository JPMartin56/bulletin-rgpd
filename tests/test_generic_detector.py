"""Tests de la détection générique optionnelle (noms hors listes, INE, naissance, variantes)."""

from datetime import date
from pathlib import Path

import pymupdf

from config import AppSettings
from core.generic_detector import detect_generic_personal_data
from core.pdf_anonymizer import process_bulletins_pdf, verify_output_pdf
from core.roster import parse_roster_text

RECENT = f"15/12/{date.today().year - 1}"


def _make(path: Path) -> None:
    doc = pymupdf.open()
    p = doc.new_page()
    lines = [
        "Bulletin Trimestriel - Eleve : DUPONT Camille",
        "Mme LEROY Sophie - Professeur de physique",
        "Delegue : BERNARD Paul",
        "Camille MARTIN est responsable du club",
        "INE : 123456789AB",
        "Ne le 12/03/2012",
        f"Conseil de classe du {RECENT}",
        "Mathematiques : 15,5/20 - Tres bon investissement.",
    ]
    for i, text in enumerate(lines):
        p.insert_text((50, 100 + 28 * i), text)
    doc.save(str(path))
    doc.close()


def _text(path: Path) -> str:
    d = pymupdf.open(str(path))
    t = "\n".join(pg.get_text("text") for pg in d)
    d.close()
    return t


def test_option_is_off_by_default(tmp_path: Path) -> None:
    assert AppSettings().detect_generic_names is False
    src, out = tmp_path / "a.pdf", tmp_path / "a_RGPD.pdf"
    _make(src)
    report = process_bulletins_pdf(src, out, parse_roster_text("DUPONT Camille"), AppSettings())
    assert report.generic_detections == []
    assert "LEROY" in _text(out)


def test_generic_masks_unknown_data_and_reports(tmp_path: Path) -> None:
    src, out = tmp_path / "b.pdf", tmp_path / "b_RGPD.pdf"
    _make(src)
    settings = AppSettings(detect_generic_names=True)
    report = process_bulletins_pdf(src, out, parse_roster_text("DUPONT Camille"), settings)
    txt = _text(out)
    for secret in ("LEROY", "BERNARD", "MARTIN", "123456789AB", "12/03/2012"):
        assert secret not in txt, secret
    assert "Trimestriel" in txt and "investissement" in txt and RECENT in txt
    joined = " | ".join(report.generic_detections)
    assert "numéro INE" in joined and "date de naissance" in joined and "NOM Prénom" in joined
    assert report.residual_findings == []


def test_detector_ignores_common_words() -> None:
    raw = "Bulletin Trimestriel\nTrès BIEN\nMathématiques GÉNÉRALES\nCOLLÈGE Jean Moulin\nProfesseur DURAND\n"
    found = detect_generic_personal_data(raw, [], [], AppSettings(detect_generic_names=True))
    texts = [d.text for d in found]
    assert "Bulletin Trimestriel" not in texts and "Très BIEN" not in texts
    assert not any("Professeur" in t for t in texts)


def test_name_variants_are_masked(tmp_path: Path) -> None:
    src = tmp_path / "c.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((50, 100), "Bulletin de DURAND Jean Pierre")
    doc.save(str(src))
    doc.close()
    roster = parse_roster_text("DURAND Jean-Pierre")
    off, on = tmp_path / "off.pdf", tmp_path / "on.pdf"
    process_bulletins_pdf(src, off, roster, AppSettings(keep_first_name=False))
    process_bulletins_pdf(src, on, roster, AppSettings(keep_first_name=False, detect_generic_names=True))
    assert "Pierre" in _text(off)
    assert "Pierre" not in _text(on)


def test_verify_flags_generic_leftovers_without_leaking(tmp_path: Path) -> None:
    pdf = tmp_path / "leak.pdf"
    _make(pdf)
    findings = verify_output_pdf(pdf, [], [], AppSettings(detect_generic_names=True))
    joined = " | ".join(findings)
    assert "numéro INE encore lisible" in joined
    assert "LEROY" not in joined and "123456789AB" not in joined
