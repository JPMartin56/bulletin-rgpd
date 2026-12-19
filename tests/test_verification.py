"""Tests du nettoyage des extras PDF et du contrôle final post-traitement."""

from pathlib import Path

import pymupdf

from config import AppSettings
from core.pdf_anonymizer import process_bulletins_pdf, verify_output_pdf
from core.roster import parse_roster_text


def _make(path: Path, with_extras: bool = False) -> None:
    doc = pymupdf.open()
    p = doc.new_page()
    p.insert_text((72, 100), "Bulletin de DUPONT Camille")
    p.insert_text((72, 130), "Contact : 06 12 34 56 78 parent@exemple.fr")
    if with_extras:
        doc.set_metadata({"author": "Mme MOREAU", "title": "Bulletins DUPONT"})
        doc.embfile_add("secret.txt", b"DUPONT")
        doc.set_toc([[1, "Bulletin DUPONT", 1]])
        p.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(70, 120, 200, 135), "uri": "mailto:parent@exemple.fr"})
        p.add_text_annot((300, 300), "Note : DUPONT")
    doc.save(str(path))
    doc.close()


def test_clean_run_has_no_residual(tmp_path: Path) -> None:
    src, out = tmp_path / "a.pdf", tmp_path / "a_RGPD.pdf"
    _make(src)
    report = process_bulletins_pdf(src, out, parse_roster_text("DUPONT Camille"), AppSettings(keep_first_name=False))
    assert report.residual_findings == []
    assert report.verification_ok


def test_extras_are_scrubbed(tmp_path: Path) -> None:
    src, out = tmp_path / "b.pdf", tmp_path / "b_RGPD.pdf"
    _make(src, with_extras=True)
    report = process_bulletins_pdf(src, out, parse_roster_text("DUPONT Camille"), AppSettings())
    res = pymupdf.open(str(out))
    assert res.embfile_count() == 0
    assert res.get_toc() == []
    assert not any((res.metadata or {}).get(k) for k in ("author", "title", "subject", "keywords"))
    assert res[0].get_links() == []
    assert list(res[0].annots() or []) == []
    res.close()
    assert report.residual_findings == []


def test_verify_detects_leftovers(tmp_path: Path) -> None:
    pdf = tmp_path / "leak.pdf"
    _make(pdf)
    findings = verify_output_pdf(pdf, parse_roster_text("DUPONT Camille"), [], AppSettings())
    joined = " | ".join(findings)
    assert "nom de famille" in joined and "téléphone" in joined and "e-mail" in joined
    assert "DUPONT" not in joined and "06 12" not in joined


def test_image_only_page_is_flagged(tmp_path: Path) -> None:
    src, out = tmp_path / "scan.pdf", tmp_path / "scan_RGPD.pdf"
    doc = pymupdf.open()
    p = doc.new_page()
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 32, 32), False)
    pix.set_rect(pix.irect, (10, 10, 10))
    p.insert_image(pymupdf.Rect(50, 50, 300, 300), stream=pix.tobytes("png"))
    doc.save(str(src))
    doc.close()
    report = process_bulletins_pdf(src, out, parse_roster_text("DUPONT Camille"), AppSettings())
    assert report.image_only_pages == [1]
    assert not report.verification_ok
