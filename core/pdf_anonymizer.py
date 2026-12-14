"""Moteur de caviardage réel RGPD, déduplication et contrôle qualité via PyMuPDF."""

from dataclasses import dataclass, field
import hashlib
from pathlib import Path
import re

import pymupdf

from config import AppSettings
from core.roster import StudentRecord, normalize_text

# Expressions régulières pour détecter les codes postaux et voies françaises
POSTAL_REGEX = re.compile(r"\b\d{5}\s+[A-ZÀ-Ÿ][A-Za-zÀ-ÿ\s-]{2,}\b")
ADDRESS_LINE_REGEX = re.compile(
    r"(?i)\b\d{1,4}(?:bis|ter)?\s*,?\s*(?:rue|avenue|av\.|boulevard|bd|allée|place|chemin|impasse|route)\b.*"
)


@dataclass
class AuditReport:
    """Rapport complet d'exécution de l'anonymisation et du contrôle qualité."""

    source_file: Path
    output_file: Path
    total_pages_initial: int = 0
    duplicate_pages_removed: list[int] = field(default_factory=list)
    total_pages_final: int = 0
    images_removed_count: int = 0
    redactions_applied_count: int = 0
    matched_students: list[str] = field(default_factory=list)
    missing_students: list[str] = field(default_factory=list)
    unmatched_pages: list[int] = field(default_factory=list)


def process_bulletins_pdf(
    input_pdf: Path,
    output_pdf: Path,
    roster: list[StudentRecord],
    settings: AppSettings,
) -> AuditReport:
    """Exécute la déduplication, l'audit de classe, la suppression d'images et le caviardage."""
    # Initialisation du rapport d'audit et ouverture du PDF source
    report = AuditReport(source_file=input_pdf, output_file=output_pdf)
    doc = pymupdf.open(str(input_pdf))
    report.total_pages_initial = len(doc)

    # 1. Détection et suppression des bulletins en double via empreinte SHA-256 normalisée
    seen_hashes: set[str] = set()
    pages_to_delete: list[int] = []
    for page_idx in range(len(doc)):
        # Extraction du texte brut et calcul d'empreinte canonique
        page_text = doc[page_idx].get_text("text")
        fingerprint = hashlib.sha256(
            normalize_text(page_text).encode("utf-8")
        ).hexdigest()
        # Si l'empreinte existe déjà, marquer la page pour suppression
        if settings.deduplicate_pages and fingerprint in seen_hashes:
            pages_to_delete.append(page_idx)
            report.duplicate_pages_removed.append(page_idx + 1)
        else:
            seen_hashes.add(fingerprint)

    # Suppression des pages doublons en ordre inverse pour préserver les index
    for page_idx in reversed(pages_to_delete):
        doc.delete_page(page_idx)

    report.total_pages_final = len(doc)
    found_student_keys: set[str] = set()

    # 2. Parcours de chaque page unique pour audit, suppression d'images et caviardage réel
    for page_idx in range(len(doc)):
        page = doc[page_idx]
        raw_text = page.get_text("text")
        norm_page = normalize_text(raw_text)

        # Identification des élèves présents sur la page courante
        page_students = _match_students_on_page(norm_page, roster)
        if page_students:
            for student in page_students:
                found_student_keys.add(student.normalized_key)
                if student.full_name not in report.matched_students:
                    report.matched_students.append(student.full_name)
        elif roster:
            report.unmatched_pages.append(page_idx + 1)

        # Purge physique des images embarquées (photo élève, logo établissement)
        if settings.remove_all_images:
            report.images_removed_count += _purge_page_images(doc, page)

        # Collecte et application du caviardage irréversible sur les textes sensibles
        redaction_targets = _collect_redaction_terms(
            raw_text=raw_text,
            page_students=page_students,
            all_roster=roster,
            settings=settings,
        )
        report.redactions_applied_count += _apply_true_redactions(
            page=page,
            terms=redaction_targets,
            replacement=settings.redaction_label,
        )

    # 3. Calcul des élèves absents de l'export PDF par rapport à la liste officielle
    for student in roster:
        if student.normalized_key not in found_student_keys:
            report.missing_students.append(student.full_name)

    # 4. Nettoyage des métadonnées PDF et sauvegarde compressée sans incréments
    doc.set_metadata({})
    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_pdf), garbage=4, deflate=True, clean=True)
    doc.close()
    return report


def _match_students_on_page(
    normalized_page_text: str, roster: list[StudentRecord]
) -> list[StudentRecord]:
    """Identifie les élèves de la liste présents sur une page donnée."""
    matches: list[StudentRecord] = []
    for student in roster:
        # Normalisation du nom et du prénom pour tolérer casse et accents
        last_norm = normalize_text(student.last_name)
        first_norm = normalize_text(student.first_name)
        if not last_norm:
            continue
        # Vérification de la présence conjointe du nom et du prénom sur la page
        if last_norm in normalized_page_text and (
            not first_norm or first_norm in normalized_page_text
        ):
            matches.append(student)
    return matches


def _purge_page_images(doc: pymupdf.Document, page: pymupdf.Page) -> int:
    """Supprime physiquement les objets images référencés sur la page."""
    # Récupération de tous les XObjects images référencés sur la page
    images = page.get_images(full=True)
    removed = 0
    for img_info in images:
        xref = img_info[0]
        try:
            # Suppression directe de l'image via l'API native PyMuPDF
            page.delete_image(xref)
            removed += 1
        except RuntimeError:
            # Repli : neutralisation de l'objet XObject dans la table xref
            doc.xref_set_key(xref, "Subtype", "/Null")
            removed += 1
    return removed


def _collect_redaction_terms(
    raw_text: str,
    page_students: list[StudentRecord],
    all_roster: list[StudentRecord],
    settings: AppSettings,
) -> list[str]:
    """Construit la liste dédupliquée des chaînes sensibles à caviarder sur la page."""
    terms: set[str] = set()
    # Ciblage prioritaire des élèves détectés sur la page (sinon toute la classe)
    target_students = page_students if page_students else all_roster

    for student in target_students:
        # Ajout des variantes typographiques du nom de famille
        if student.last_name:
            terms.add(student.last_name)
            terms.add(student.last_name.upper())
            terms.add(student.last_name.title())
        # Ajout optionnel du prénom si l'utilisateur demande son masquage
        if not settings.keep_first_name and student.first_name:
            terms.add(student.first_name)
            terms.add(student.first_name.upper())
            terms.add(student.first_name.title())

    # Analyse ligne par ligne pour repérer adresses postales et mentions d'établissement
    for line in raw_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        # Détection des adresses postales de l'élève
        if settings.redact_student_address and (
            ADDRESS_LINE_REGEX.search(stripped) or POSTAL_REGEX.search(stripped)
        ):
            terms.add(stripped)
        # Détection du nom et des coordonnées de l'établissement par mots-clés
        if settings.redact_school_info:
            for kw in settings.school_keywords:
                if kw.lower() in stripped.lower():
                    terms.add(stripped)
                    break

    # Tri par longueur décroissante pour caviarder les chaînes complètes en premier
    return sorted((t for t in terms if len(t.strip()) >= 2), key=len, reverse=True)


def _apply_true_redactions(
    page: pymupdf.Page, terms: list[str], replacement: str
) -> int:
    """Applique une véritable suppression des glyphes sous-jacents via PyMuPDF."""
    count = 0
    for term in terms:
        # Recherche des rectangles englobants chaque occurrence du terme sensible
        rects = page.search_for(term)
        for rect in rects:
            # Ajout d'une annotation de caviardage destructif
            page.add_redact_annot(
                rect,
                text=replacement if len(term) > 10 else "",
                fill=(0, 0, 0),
                text_color=(1, 1, 1),
            )
            count += 1
    # Application définitive : destruction des glyphes et des images chevauchées
    if count > 0:
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_REMOVE)
    return count
