"""Suite de tests automatisés pytest pour les 5 étapes RGPD de bulletin-rgpd."""

from pathlib import Path
import pymupdf
from config import AppSettings
from core.pdf_anonymizer import process_bulletins_pdf
import core.roster as roster_mod
from core.roster import parse_roster_text


def _build_sample_pdf(pdf_path: Path) -> None:
    """Génère un PDF de test de 4 pages avec doublons, images, contacts et notes."""
    doc = pymupdf.open()

    # Une petite image PNG 16x16 en mémoire (logo/photo élève)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 16, 16), False)
    pix.set_rect(pix.irect, (220, 40, 40))
    img_bytes = pix.tobytes("png")

    # Page 1 : Élève DUPONT Camille (bulletin complet + image + contacts)
    p1 = doc.new_page(width=595, height=842)
    p1.insert_image(pymupdf.Rect(40, 30, 90, 80), stream=img_bytes)
    p1.insert_text((110, 50), "Collège Jean Moulin - 12 rue de la République - 75000 PARIS")
    p1.insert_text((50, 120), "Bulletin Trimestriel — Élève : DUPONT Camille")
    p1.insert_text((50, 145), "Adresse : 14 avenue Victor Hugo, 75016 PARIS")
    p1.insert_text((50, 170), "Contact parents : 06 12 34 56 78 / famille.dupont@exemple.fr")
    p1.insert_text((50, 210), "Professeur principal : MOREAU Sophie")
    p1.insert_text((50, 250), "Mathématiques : 15,5/20 — Très bon investissement.")

    # Page 2 : Doublon strict (identique à la page 1)
    p2 = doc.new_page(width=595, height=842)
    p2.insert_image(pymupdf.Rect(40, 30, 90, 80), stream=img_bytes)
    p2.insert_text((110, 50), "Collège Jean Moulin - 12 rue de la République - 75000 PARIS")
    p2.insert_text((50, 120), "Bulletin Trimestriel — Élève : DUPONT Camille")
    p2.insert_text((50, 145), "Adresse : 14 avenue Victor Hugo, 75016 PARIS")
    p2.insert_text((50, 170), "Contact parents : 06 12 34 56 78 / famille.dupont@exemple.fr")
    p2.insert_text((50, 210), "Professeur principal : MOREAU Sophie")
    p2.insert_text((50, 250), "Mathématiques : 15,5/20 — Très bon investissement.")

    # Page 3 : 2e bulletin différent du même élève DUPONT Camille (ex. page verso/annexe)
    p3 = doc.new_page(width=595, height=842)
    p3.insert_text((50, 120), "Annexe Vie Scolaire — Élève : DUPONT Camille")
    p3.insert_text((50, 150), "Assiduité : Aucune absence injustifiée.")

    # Page 4 : Élève PETIT Léo (avec zone personnalisée à masquer en bas)
    p4 = doc.new_page(width=595, height=842)
    p4.insert_text((50, 120), "Bulletin Trimestriel — Élève : PETIT Léo")
    p4.insert_text((50, 150), "Professeur : DURAND Claire")
    p4.insert_text((50, 210), "Français : 14,0/20 — Progrès réguliers.")
    p4.insert_text((60, 700), "SIGNATURE_SECRET_PARENT")

    doc.save(str(pdf_path))
    doc.close()


def test_roster_parsing_variants(tmp_path: Path) -> None:
    """Vérifie la reconnaissance des formats CSV, tabulation et NOM Prénom."""
    raw = "Nom;Prénom\nDUPONT;Camille\nPETIT Léo\nDUPONT;Camille\n"
    records = parse_roster_text(raw)
    assert len(records) == 2
    assert records[0].last_name == "DUPONT"
    assert records[0].first_name == "Camille"
    assert records[1].last_name == "PETIT"

    csv_file = tmp_path / "classe.csv"
    csv_file.write_text("BERNARD,Inès\n", encoding="latin-1")
    from_file = roster_mod.load_roster_csv(csv_file)
    assert len(from_file) == 1
    assert from_file[0].full_name == "BERNARD Inès"


def test_full_5_steps_rgpd_pipeline(tmp_path: Path) -> None:
    """Valide de bout en bout les 5 étapes RGPD et l'audit d'effectif."""
    src_pdf = tmp_path / "bulletins_bruts.pdf"
    out_pdf = tmp_path / "bulletins_RGPD.pdf"
    _build_sample_pdf(src_pdf)

    roster = parse_roster_text("DUPONT Camille\nPETIT Léo\nBERNARD Inès\n")
    teachers = parse_roster_text("MOREAU Sophie\nDURAND Claire\n")

    settings = AppSettings(
        deduplicate_pages=True,
        deduplicate_by_student=True,
        keep_first_name=False,
        keep_teacher_first_name=False,
        remove_all_images=True,
        redact_contacts=True,
        redact_student_address=True,
        redact_school_info=True,
        school_lines=["Collège Jean Moulin"],
        custom_shapes=[
            {"type": "rect", "coords": [0.08, 0.80, 0.55, 0.88]},
            {"type": "ellipse", "coords": [0.60, 0.80, 0.80, 0.88]},
            {"type": "polygon", "coords": [[0.10, 0.90], [0.30, 0.90], [0.20, 0.95]]},
            {"type": "eraser", "coords": [[0.40, 0.92], [0.50, 0.92]], "radius": 0.015},
        ],
    )

    events: list[tuple[int, str]] = []
    report = process_bulletins_pdf(
        input_pdf=src_pdf,
        output_pdf=out_pdf,
        roster=roster,
        settings=settings,
        teachers=teachers,
        apply_custom_zones=True,
        progress_cb=lambda step, status, pct, msg: events.append((step, status)),
    )

    # Vérification étapes 1 & 2 : 4 pages -> 2 pages (1 doublon exact + 1 doublon élève retirés)
    assert report.total_pages_initial == 4
    assert report.exact_duplicates_removed == [2]
    assert len(report.student_duplicates_removed) == 1
    assert report.total_pages_final == 2

    # Vérification contrôle de classe : 2 présents, 1 manquant (BERNARD Inès)
    assert sorted(report.matched_students) == ["DUPONT Camille", "PETIT Léo"]
    assert report.missing_students == ["BERNARD Inès"]

    # Vérification étape 4 : purge physique des images
    assert report.images_removed_count >= 1

    # Vérification étapes 3 & 5 : aucune donnée personnelle extractible dans le PDF final
    final_doc = pymupdf.open(str(out_pdf))
    assert len(final_doc) == 2
    full_extracted = "\n".join(page.get_text("text") for page in final_doc)
    for forbidden in (
        "DUPONT",
        "Camille",
        "PETIT",
        "Léo",
        "MOREAU",
        "DURAND",
        "06 12 34 56 78",
        "famille.dupont@exemple.fr",
        "Jean Moulin",
        "SIGNATURE_SECRET_PARENT",
    ):
        assert forbidden not in full_extracted

    # Vérification que les notes pédagogiques sont bien préservées
    assert "15,5/20" in full_extracted
    assert "14,0/20" in full_extracted
    assert len(final_doc[0].get_images(full=True)) == 0
    final_doc.close()

    # Vérification que toutes les 5 étapes ont bien été notifiées
    done_steps = {step for step, st in events if st == "done"}
    assert done_steps == {1, 2, 3, 4, 5}


def test_exploitation_page_and_full_export(tmp_path):
    """Vérifie l'extraction du texte intégral et l'export PDF mono-page."""
    import pymupdf
    from core.pdf_anonymizer import export_single_page_pdf, extract_full_document_text

    src_pdf = tmp_path / "demo_rgpd.pdf"
    doc = pymupdf.open()
    for i in range(1, 4):
        p = doc.new_page()
        p.insert_text((72, 72), f"Bulletin anonymise page {i}")
    doc.save(str(src_pdf))
    doc.close()

    opened = pymupdf.open(str(src_pdf))
    full_txt = extract_full_document_text(opened)
    assert "=== Page 1 / 3 ===" in full_txt and "Bulletin anonymise page 3" in full_txt
    one_pdf = export_single_page_pdf(opened, 1, tmp_path / "page2.pdf")
    opened.close()

    check_one = pymupdf.open(str(one_pdf))
    assert len(check_one) == 1
    assert "Bulletin anonymise page 2" in check_one[0].get_text("text")
    check_one.close()


def test_protected_pdf_password_handling(tmp_path: Path) -> None:
    """Vérifie le blocage sans mot de passe et le déverrouillage RGPD avec mot de passe valide."""
    import pytest
    import pymupdf
    from config import AppSettings
    from core.pdf_anonymizer import process_bulletins_pdf
    from core.roster import StudentRecord

    raw_pdf = tmp_path / "secret_bulletins.pdf"
    out_pdf = tmp_path / "secret_bulletins_RGPD.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 90), "Bulletin scolaire de DUPONT Camille — Trés bien")
    doc.save(
        str(raw_pdf),
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="pronote2026",
        owner_pw="admin2026",
    )
    doc.close()

    roster = [StudentRecord(last_name="DUPONT", first_name="Camille")]
    with pytest.raises(PermissionError):
        process_bulletins_pdf(raw_pdf, out_pdf, roster, AppSettings())

    report = process_bulletins_pdf(raw_pdf, out_pdf, roster, AppSettings(), pdf_password="pronote2026")
    assert out_pdf.exists()
    assert report.total_pages_final == 1
    clean_doc = pymupdf.open(str(out_pdf))
    assert not clean_doc.needs_pass
    assert "DUPONT" not in clean_doc[0].get_text("text")
    clean_doc.close()
