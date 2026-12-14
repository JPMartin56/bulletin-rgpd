"""Moteur de caviardage réel RGPD multi-étapes via PyMuPDF."""

# Imports standards et PyMuPDF pour le pipeline séquentiel RGPD
from dataclasses import dataclass, field
import hashlib
from pathlib import Path
import re

import pymupdf

from config import AppSettings
from core.roster import StudentRecord, normalize_text

# Expressions régulières pour adresses, téléphones (FR/intl) et adresses email
POSTAL_REGEX = re.compile(r"\b\d{5}\s+[A-ZÀ-Ÿ][A-Za-zÀ-ÿ\s-]{2,}\b")
ADDRESS_LINE_REGEX = re.compile(
    r"(?i)\b\d{1,4}(?:bis|ter)?\s*,?\s*(?:rue|avenue|av\.|boulevard|bd|allée|place|chemin|impasse|route)\b.*"
)
PHONE_REGEX = re.compile(r"(?:\+33|0)\s*[1-9](?:[\s.-]*\d{2}){4}\b")
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

@dataclass
class AuditReport:
    """Rapport détaillé des 5 étapes de prétraitement, caviardage et audit."""

    source_file: Path
    output_file: Path
    total_pages_initial: int = 0
    exact_duplicates_removed: list[int] = field(default_factory=list)
    student_duplicates_removed: list[str] = field(default_factory=list)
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
    teachers: list[StudentRecord] | None = None,
    apply_custom_zones: bool = True,
) -> AuditReport:
    """Exécute les 5 étapes de prétraitement RGPD puis les zones sur aperçu."""
    teacher_list = teachers or []
    report = AuditReport(source_file=input_pdf, output_file=output_pdf)
    doc = pymupdf.open(str(input_pdf))
    report.total_pages_initial = len(doc)

    # ÉTAPE 1 : Détection et suppression des pages strictement en double (SHA-256)
    seen_hashes: set[str] = set()
    exact_dup_indices: list[int] = []
    for idx in range(len(doc)):
        fingerprint = hashlib.sha256(
            normalize_text(doc[idx].get_text("text")).encode("utf-8")
        ).hexdigest()
        if settings.deduplicate_pages and fingerprint in seen_hashes:
            exact_dup_indices.append(idx)
            report.exact_duplicates_removed.append(idx + 1)
        else:
            seen_hashes.add(fingerprint)

    for idx in reversed(exact_dup_indices):
        doc.delete_page(idx)

    # ÉTAPE 2 : Détection et suppression des pages doublons d'un même élève (2e, 3e+...)
    seen_student_keys: set[str] = set()
    student_dup_indices: list[int] = []
    if settings.deduplicate_by_student and roster:
        for idx in range(len(doc)):
            norm_page = normalize_text(doc[idx].get_text("text"))
            matched = _match_people_on_page(norm_page, roster)
            if len(matched) == 1:
                s_key = matched[0].normalized_key
                if s_key in seen_student_keys:
                    student_dup_indices.append(idx)
                    report.student_duplicates_removed.append(
                        f"Page {idx + 1} ({matched[0].full_name})"
                    )
                else:
                    seen_student_keys.add(s_key)

    for idx in reversed(student_dup_indices):
        doc.delete_page(idx)

    report.total_pages_final = len(doc)
    found_student_keys: set[str] = set()

    # ÉTAPES 3, 4, 5 & ZONES APERÇU sur chaque page conservée
    for idx in range(len(doc)):
        page = doc[idx]
        raw_text = page.get_text("text")
        norm_page = normalize_text(raw_text)

        page_students = _match_people_on_page(norm_page, roster)
        if page_students:
            for student in page_students:
                found_student_keys.add(student.normalized_key)
                if student.full_name not in report.matched_students:
                    report.matched_students.append(student.full_name)
        elif roster:
            report.unmatched_pages.append(idx + 1)

        # ÉTAPE 4 : Suppression physique de toutes les images (photo élève, logos)
        if settings.remove_all_images:
            report.images_removed_count += _purge_page_images(doc, page)

        # ÉTAPES 3 & 5 : Noms élèves/collègues + téléphones, emails, établissement
        terms = _collect_redaction_terms(
            raw_text=raw_text,
            page_students=page_students,
            all_roster=roster,
            teachers=teacher_list,
            settings=settings,
        )
        zones = settings.custom_zones if apply_custom_zones else []
        report.redactions_applied_count += _apply_true_redactions(
            page=page,
            terms=terms,
            replacement=settings.redaction_label,
            custom_zones=zones,
        )

    # Audit final des élèves manquants par rapport à la liste officielle
    for student in roster:
        if student.normalized_key not in found_student_keys:
            report.missing_students.append(student.full_name)

    # Effacement des métadonnées et sauvegarde définitive
    doc.set_metadata({})
    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_pdf), garbage=4, deflate=True, clean=True)
    doc.close()
    return report

def _match_people_on_page(
    normalized_page_text: str, people: list[StudentRecord]
) -> list[StudentRecord]:
    """Identifie les personnes (élèves ou collègues) présentes sur la page."""
    matches: list[StudentRecord] = []
    for person in people:
        last_norm = normalize_text(person.last_name)
        first_norm = normalize_text(person.first_name)
        if not last_norm:
            continue
        if last_norm in normalized_page_text and (
            not first_norm or first_norm in normalized_page_text
        ):
            matches.append(person)
    return matches

def _purge_page_images(doc: pymupdf.Document, page: pymupdf.Page) -> int:
    """Supprime physiquement les objets images référencés sur la page."""
    images = page.get_images(full=True)
    initial_count = len(images)
    if initial_count == 0:
        return 0

    page.add_redact_annot(page.rect)
    page.apply_redactions(
        images=pymupdf.PDF_REDACT_IMAGE_REMOVE,
        text=pymupdf.PDF_REDACT_TEXT_NONE,
    )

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
    teachers: list[StudentRecord],
    settings: AppSettings,
) -> list[str]:
    """Collecte les noms élèves/collègues, téléphones, emails, adresses et établissement."""
    terms: set[str] = set()

    # 3a. Noms (et prénoms optionnels) des élèves
    target_students = page_students if page_students else all_roster
    for student in target_students:
        if student.last_name:
            terms.update({student.last_name, student.last_name.upper(), student.last_name.title()})
        if not settings.keep_first_name and student.first_name:
            terms.update({student.first_name, student.first_name.upper(), student.first_name.title()})

    # 3b. Noms (et prénoms optionnels) des collègues / enseignants
    for teacher in teachers:
        if teacher.last_name:
            terms.update({teacher.last_name, teacher.last_name.upper(), teacher.last_name.title()})
        if not settings.keep_teacher_first_name and teacher.first_name:
            terms.update({teacher.first_name, teacher.first_name.upper(), teacher.first_name.title()})

    # 5a. Lignes exactes de l'établissement renseignées dans la section dédiée
    for school_line in settings.school_lines:
        clean_s = school_line.strip()
        if len(clean_s) >= 2:
            terms.add(clean_s)

    # 5b. Téléphones, emails, adresses et mots-clés établissement détectés sur la page
    if settings.redact_contacts:
        for phone in PHONE_REGEX.findall(raw_text):
            terms.add(phone.strip())
        for mail in EMAIL_REGEX.findall(raw_text):
            terms.add(mail.strip())

    for line in raw_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if settings.redact_student_address and (
            ADDRESS_LINE_REGEX.search(stripped) or POSTAL_REGEX.search(stripped)
        ):
            terms.add(stripped)
        if settings.redact_school_info:
            for kw in settings.school_keywords:
                if kw.lower() in stripped.lower():
                    terms.add(stripped)
                    break

    return sorted((t for t in terms if len(t.strip()) >= 2), key=len, reverse=True)

def _apply_true_redactions(
    page: pymupdf.Page,
    terms: list[str],
    replacement: str,
    custom_zones: list[list[float]] | None = None,
) -> int:
    """Applique une véritable suppression des glyphes et zones dessinées via PyMuPDF."""
    count = 0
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

    if count > 0:
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_REMOVE)
    return count
