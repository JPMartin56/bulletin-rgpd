"""Moteur de caviardage réel RGPD, déduplication et contrôle qualité via PyMuPDF."""

# Imports standards et tiers pour le traitement PDF et l'audit
from dataclasses import dataclass, field
import hashlib
from pathlib import Path
import re

import pymupdf

from config import AppSettings
from core.roster import StudentRecord, normalize_text

# Motif détectant un code postal français suivi d'une ville
POSTAL_REGEX = re.compile(r"\b\d{5}\s+[A-ZÀ-Ÿ][A-Za-zÀ-ÿ\s-]{2,}\b")
# Motif détectant une ligne d'adresse postale (numéro + type de voie)
ADDRESS_LINE_REGEX = re.compile(
    r"(?i)\b\d{1,4}(?:bis|ter)?\s*,?\s*(?:rue|avenue|av\.|boulevard|bd|allée|place|chemin|impasse|route)\b.*"
)


@dataclass
class AuditReport:
    """Rapport complet d'exécution de l'anonymisation et du contrôle qualité."""

    # Chemin du PDF source analysé
    source_file: Path
    # Chemin du PDF anonymisé généré
    output_file: Path
    # Nombre total de pages avant déduplication
    total_pages_initial: int = 0
    # Numéros (1-based) des pages doublons supprimées
    duplicate_pages_removed: list[int] = field(default_factory=list)
    # Nombre total de pages conservées dans le PDF final
    total_pages_final: int = 0
    # Nombre d'images embarquées supprimées physiquement
    images_removed_count: int = 0
    # Nombre de zones textuelles/visuelles caviardées
    redactions_applied_count: int = 0
    # Élèves de la liste retrouvés dans le PDF
    matched_students: list[str] = field(default_factory=list)
    # Élèves de la liste absents du PDF
    missing_students: list[str] = field(default_factory=list)
    # Pages (1-based) sans correspondance dans la liste officielle
    unmatched_pages: list[int] = field(default_factory=list)


def process_bulletins_pdf(
    input_pdf: Path,
    output_pdf: Path,
    roster: list[StudentRecord],
    settings: AppSettings,
) -> AuditReport:
    """Exécute la déduplication, l'audit de classe, la suppression d'images et le caviardage."""
    # Initialisation du rapport et ouverture du document PDF source
    report = AuditReport(source_file=input_pdf, output_file=output_pdf)
    doc = pymupdf.open(str(input_pdf))
    report.total_pages_initial = len(doc)

    # 1. Détection des doublons par empreinte SHA-256 du texte normalisé
    seen_hashes: set[str] = set()
    pages_to_delete: list[int] = []
    for page_idx in range(len(doc)):
        # Extraction du texte brut puis calcul de l'empreinte canonique
        page_text = doc[page_idx].get_text("text")
        fingerprint = hashlib.sha256(
            normalize_text(page_text).encode("utf-8")
        ).hexdigest()
        # Marquage des pages identiques déjà rencontrées
        if settings.deduplicate_pages and fingerprint in seen_hashes:
            pages_to_delete.append(page_idx)
            report.duplicate_pages_removed.append(page_idx + 1)
        else:
            seen_hashes.add(fingerprint)

    # Suppression des doublons en ordre décroissant pour garder les index valides
    for page_idx in reversed(pages_to_delete):
        doc.delete_page(page_idx)

    report.total_pages_final = len(doc)
    found_student_keys: set[str] = set()

    # 2. Parcours de chaque page pour l'audit, la purge d'images et le caviardage
    for page_idx in range(len(doc)):
        page = doc[page_idx]
        raw_text = page.get_text("text")
        norm_page = normalize_text(raw_text)

        # Recherche des élèves de la classe présents sur la page
        page_students = _match_students_on_page(norm_page, roster)
        if page_students:
            for student in page_students:
                found_student_keys.add(student.normalized_key)
                if student.full_name not in report.matched_students:
                    report.matched_students.append(student.full_name)
        elif roster:
            report.unmatched_pages.append(page_idx + 1)

        # Suppression physique des images sur la page si activée
        if settings.remove_all_images:
            report.images_removed_count += _purge_page_images(doc, page)

        # Collecte des termes sensibles et application du caviardage irréversible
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
            custom_zones=settings.custom_zones,
        )

    # 3. Identification des élèves de la liste absents du PDF final
    for student in roster:
        if student.normalized_key not in found_student_keys:
            report.missing_students.append(student.full_name)

    # 4. Effacement des métadonnées et écriture optimisée du PDF de sortie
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
        # Normalisation du nom et du prénom pour ignorer casse et accents
        last_norm = normalize_text(student.last_name)
        first_norm = normalize_text(student.first_name)
        if not last_norm:
            continue
        # Validation de la présence du nom (et du prénom si renseigné)
        if last_norm in normalized_page_text and (
            not first_norm or first_norm in normalized_page_text
        ):
            matches.append(student)
    return matches


def _purge_page_images(doc: pymupdf.Document, page: pymupdf.Page) -> int:
    """Supprime physiquement les objets images référencés sur la page."""
    # Comptage des images référencées avant purge
    images = page.get_images(full=True)
    initial_count = len(images)
    if initial_count == 0:
        return 0

    # Méthode officielle PyMuPDF : suppression des images sur toute la page sans toucher au texte
    page.add_redact_annot(page.rect)
    page.apply_redactions(
        images=pymupdf.PDF_REDACT_IMAGE_REMOVE,
        text=pymupdf.PDF_REDACT_TEXT_NONE,
    )

    # Vérification résiduelle et neutralisation sécurisée des éventuels XObjects restants
    for img_info in page.get_images(full=True):
        xref = img_info[0]
        try:
            if doc.xref_is_image(xref):
                page.delete_image(xref)
        except Exception:
            try:
                doc.xref_set_key(xref, "Subtype", "/Null")
            except Exception:
                pass

    remaining = len(page.get_images(full=True))
    return max(initial_count - remaining, initial_count)


def _collect_redaction_terms(
    raw_text: str,
    page_students: list[StudentRecord],
    all_roster: list[StudentRecord],
    settings: AppSettings,
) -> list[str]:
    """Construit la liste dédupliquée des chaînes sensibles à caviarder sur la page."""
    terms: set[str] = set()
    # Cible en priorité les élèves repérés sur la page, sinon toute la classe
    target_students = page_students if page_students else all_roster

    for student in target_students:
        # Ajout des variantes de casse du nom de famille
        if student.last_name:
            terms.add(student.last_name)
            terms.add(student.last_name.upper())
            terms.add(student.last_name.title())
        # Ajout du prénom uniquement s'il ne doit pas être conservé
        if not settings.keep_first_name and student.first_name:
            terms.add(student.first_name)
            terms.add(student.first_name.upper())
            terms.add(student.first_name.title())

    # Analyse ligne par ligne pour repérer adresses et informations d'établissement
    for line in raw_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        # Caviardage des lignes correspondant à une adresse postale
        if settings.redact_student_address and (
            ADDRESS_LINE_REGEX.search(stripped) or POSTAL_REGEX.search(stripped)
        ):
            terms.add(stripped)
        # Caviardage des lignes contenant un mot-clé d'établissement
        if settings.redact_school_info:
            for kw in settings.school_keywords:
                if kw.lower() in stripped.lower():
                    terms.add(stripped)
                    break

    # Tri par longueur décroissante pour traiter d'abord les chaînes longues
    return sorted((t for t in terms if len(t.strip()) >= 2), key=len, reverse=True)


def _apply_true_redactions(
    page: pymupdf.Page,
    terms: list[str],
    replacement: str,
    custom_zones: list[list[float]] | None = None,
) -> int:
    """Applique une véritable suppression des glyphes et zones dessinées via PyMuPDF."""
    count = 0
    # 1. Caviardage des zones géométriques définies visuellement sur le gabarit
    page_w = page.rect.width
    page_h = page.rect.height
    for zone in custom_zones or []:
        if len(zone) == 4:
            rect = pymupdf.Rect(
                zone[0] * page_w,
                zone[1] * page_h,
                zone[2] * page_w,
                zone[3] * page_h,
            )
            page.add_redact_annot(rect, text="", fill=(0, 0, 0), text_color=(1, 1, 1))
            count += 1

    # 2. Caviardage textuel automatique par noms et mots-clés
    for term in terms:
        rects = page.search_for(term)
        for rect in rects:
            page.add_redact_annot(
                rect,
                text=replacement if len(term) > 10 else "",
                fill=(0, 0, 0),
                text_color=(1, 1, 1),
            )
            count += 1

    # Destruction effective des glyphes et images sous les zones caviardées
    if count > 0:
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_REMOVE)
    return count
