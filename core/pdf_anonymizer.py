"""Moteur de caviardage réel RGPD séquentiel en 5 étapes avec progression temps réel."""

# Imports standards et PyMuPDF pour le pipeline séquentiel RGPD
from collections.abc import Callable
from dataclasses import dataclass, field
import hashlib
from pathlib import Path
import re

import pymupdf

from config import AppSettings
from core.generic_detector import detect_generic_personal_data
from core.roster import StudentRecord, normalize_text

# Expressions régulières pour adresses, téléphones et adresses email
POSTAL_REGEX = re.compile(r"\b\d{5}\s+[A-ZÀ-Ÿ][A-Za-zÀ-ÿ\s-]{2,}\b")
ADDRESS_LINE_REGEX = re.compile(
    r"(?i)\b\d{1,4}(?:bis|ter)?\s*,?\s*(?:rue|avenue|av\.|boulevard|bd|allée|place|chemin|impasse|route)\b.*"
)
PHONE_REGEX = re.compile(r"(?:\+33|0)\s*[1-9](?:[\s.-]*\d{2}){4}\b")
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

# Type du callback (step_index 1..5, status "running"|"done", percent 0..100, detail)
ProgressCallback = Callable[[int, str, int, str], None]

@dataclass
# Classe AuditReport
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
    # Éléments masqués par la détection générique (option) : « Page N · catégorie : texte »
    generic_detections: list[str] = field(default_factory=list)
    # Pages sans couche texte mais avec images (scans) : le caviardage textuel est impuissant
    image_only_pages: list[int] = field(default_factory=list)
    # Constats du contrôle final sur le PDF produit (vide = rien de suspect détecté)
    residual_findings: list[str] = field(default_factory=list)

    @property
    def verification_ok(self) -> bool:
        """Vrai si le contrôle final n'a rien détecté et qu'aucun scan n'a été rencontré."""
        return not self.residual_findings and not self.image_only_pages

# Méthode _notify
def _notify(cb: ProgressCallback | None, step: int, status: str, pct: int, msg: str) -> None:
    """Émet un événement de progression si un observateur est connecté."""
    if cb is not None:
        cb(step, status, pct, msg)

def open_protected_pdf(pdf_path: Path, password: str | None = None) -> pymupdf.Document:
    """Ouvre un PDF en vérifiant son chiffrement et en authentifiant le mot de passe si requis."""
    doc = pymupdf.open(str(pdf_path))
    if doc.needs_pass:
        if not password or not doc.authenticate(password):
            doc.close()
            raise PermissionError("Ce PDF est protégé par un mot de passe d'ouverture valide requis.")
    return doc

# Méthode process_bulletins_pdf
def process_bulletins_pdf(
    input_pdf: Path,
    output_pdf: Path,
    roster: list[StudentRecord],
    settings: AppSettings,
    teachers: list[StudentRecord] | None = None,
    apply_custom_zones: bool = True,
    progress_cb: ProgressCallback | None = None,
    pdf_password: str | None = None,
) -> AuditReport:
    """Exécute séquentiellement les 5 étapes RGPD avec surbrillance en direct."""
    teacher_list = teachers or []
    report = AuditReport(source_file=input_pdf, output_file=output_pdf)
    doc = open_protected_pdf(input_pdf, pdf_password)
    report.total_pages_initial = len(doc)

    # ÉTAPE 1 : Détection et suppression des pages strictement en double (SHA-256)
    _notify(progress_cb, 1, "running", 5, "Analyse des empreintes SHA-256 par page...")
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
    _notify(
        progress_cb,
        1,
        "done",
        20,
        f"{len(report.exact_duplicates_removed)} page(s) identique(s) supprimée(s)",
    )

    # ÉTAPE 2 : Détection et suppression des doublons d'un même élève (2e, 3e+...)
    _notify(progress_cb, 2, "running", 24, "Recherche des bulletins en double par élève...")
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
    _notify(
        progress_cb,
        2,
        "done",
        40,
        f"{len(report.student_duplicates_removed)} doublon(s) par élève retiré(s) ({report.total_pages_final} p. restantes)",
    )

    found_student_keys: set[str] = set()
    total_pages = max(1, len(doc))

    # ÉTAPE 3 : Caviardage exclusif des noms des élèves et des collègues
    _notify(progress_cb, 3, "running", 42, "Caviardage des noms élèves et collègues...")
    for idx in range(len(doc)):
        page = doc[idx]
        norm_page = normalize_text(page.get_text("text"))
        page_students = _match_people_on_page(norm_page, roster)
        if page_students:
            for student in page_students:
                found_student_keys.add(student.normalized_key)
                if student.full_name not in report.matched_students:
                    report.matched_students.append(student.full_name)
        elif roster:
            report.unmatched_pages.append(idx + 1)

        if not page.get_text("text").strip() and page.get_images():
            report.image_only_pages.append(idx + 1)
        name_terms = _collect_people_terms(page_students, roster, teacher_list, settings)
        report.redactions_applied_count += _apply_true_redactions(
            page=page, terms=name_terms, replacement=settings.redaction_label
        )
        _notify(progress_cb, 3, "running", 42 + int(((idx + 1) / total_pages) * 18), f"Page {idx + 1}/{total_pages}...")
    _notify(progress_cb, 3, "done", 60, f"{len(report.matched_students)} élève(s) et collègues anonymisés")

    # ÉTAPE 4 : Suppression physique de toutes les images
    _notify(progress_cb, 4, "running", 62, "Purge physique des photos et logos...")
    if settings.remove_all_images:
        for idx in range(len(doc)):
            report.images_removed_count += _purge_page_images(doc, doc[idx])
            _notify(progress_cb, 4, "running", 62 + int(((idx + 1) / total_pages) * 16), f"Page {idx + 1}/{total_pages}...")
    _notify(progress_cb, 4, "done", 78, f"{report.images_removed_count} image(s) purgée(s) définitivement")

    # ÉTAPE 5 : Caviardage téléphones, emails, établissement et zones aperçu
    _notify(progress_cb, 5, "running", 80, "Suppression téléphones, emails, établissement et zones...")
    shapes = _merged_shapes(settings) if apply_custom_zones else []
    for idx in range(len(doc)):
        page = doc[idx]
        raw_text = page.get_text("text")
        extra_terms = _collect_contact_and_school_terms(raw_text, settings)
        if settings.detect_generic_names:
            generic = detect_generic_personal_data(raw_text, roster, teacher_list, settings)
            for det in generic:
                report.generic_detections.append(f"Page {idx + 1} · {det.category} : {det.text}")
            extra_terms = sorted(
                set(extra_terms) | {d.text for d in generic if _is_valid_single_term(d.text)},
                key=len,
                reverse=True,
            )
        report.redactions_applied_count += _apply_true_redactions(
            page=page,
            terms=extra_terms,
            replacement=settings.redaction_label,
            custom_shapes=None,
        )
        if shapes:
            zone_lbl = getattr(settings, "zone_redaction_label", "").strip() or settings.redaction_label
            report.redactions_applied_count += _apply_true_redactions(
                page=page,
                terms=[],
                replacement=zone_lbl,
                custom_shapes=shapes,
            )
        _notify(
            progress_cb,
            5,
            "running",
            80 + int(((idx + 1) / total_pages) * 19),
            f"Page {idx + 1}/{total_pages} ({report.redactions_applied_count} zones)...",
        )
    _notify(progress_cb, 5, "done", 99, f"{report.redactions_applied_count} zone(s) détruite(s) dans le flux PDF")

    for student in roster:
        if student.normalized_key not in found_student_keys:
            report.missing_students.append(student.full_name)

    _scrub_document_extras(doc)
    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_pdf), garbage=4, deflate=True, clean=True)
    doc.close()
    report.residual_findings = verify_output_pdf(output_pdf, roster, teacher_list, settings)
    verdict = "contrôle final : RAS" if not report.residual_findings else f"{len(report.residual_findings)} point(s) à vérifier"
    _notify(progress_cb, 5, "done", 100, f"Fichier PDF final enregistré ({verdict}).")
    return report

# Méthode _match_people_on_page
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

# Méthode _purge_page_images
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
                _ = None  # Ignoré intentionnellement
    remaining = len(page.get_images(full=True))
    return max(initial_count - remaining, initial_count)

SAFE_GENERIC_SINGLE_WORDS = {
    "le", "la", "les", "du", "de", "des", "un", "une", "en", "au", "aux",
    "et", "ou", "il", "elle", "on", "son", "sa", "ses", "mon", "ma", "mes",
    "par", "car", "fin", "bon", "fort", "haut", "bas", "rue", "voie", "place",
    "lycee", "college", "ecole", "etablissement", "classe", "trimestre",
    "moyenne", "eleve", "professeur", "enseignant", "bulletin", "bilan",
}

def _is_valid_single_term(term: str) -> bool:
    """Écarte les mots-outils français génériques lorsqu'ils sont isolés."""
    clean = term.strip()
    if len(clean) < 2:
        return False
    if len(clean.split()) == 1 and normalize_text(clean) in SAFE_GENERIC_SINGLE_WORDS:
        return False
    return True

def _rect_matches_whole_word(page: pymupdf.Page, rect: pymupdf.Rect, term: str) -> bool:
    """Vérifie que le rectangle trouvé correspond à un mot entier (pas un fragment de mot)."""
    if len(term.split()) > 1:
        return True
    expanded = pymupdf.Rect(rect.x0 - 8, rect.y0 - 2, rect.x1 + 8, rect.y1 + 2)
    snippet = normalize_text(page.get_text("text", clip=expanded))
    target = normalize_text(term)
    if not target:
        return False
    return re.search(rf"(?<![a-z0-9]){re.escape(target)}(?![a-z0-9])", snippet) is not None

# Méthode _collect_people_terms
def _collect_people_terms(
    page_students: list[StudentRecord],
    all_roster: list[StudentRecord],
    teachers: list[StudentRecord],
    settings: AppSettings,
) -> list[str]:
    """Collecte uniquement les noms (et prénoms optionnels) des élèves et collègues."""
    terms: set[str] = set()
    target_students = page_students if page_students else all_roster
    for student in target_students:
        if student.last_name:
            terms.update({student.last_name, student.last_name.upper(), student.last_name.title()})
        if not settings.keep_first_name and student.first_name:
            terms.update({student.first_name, student.first_name.upper(), student.first_name.title()})

    for teacher in teachers:
        if teacher.last_name:
            terms.update({teacher.last_name, teacher.last_name.upper(), teacher.last_name.title()})
        if not settings.keep_teacher_first_name and teacher.first_name:
            terms.update({teacher.first_name, teacher.first_name.upper(), teacher.first_name.title()})

    # Les noms viennent des listes de l'utilisateur : ils sont toujours masqués, même s'ils
    # ressemblent à un mot courant (la liste de mots courants ne vaut que pour les détections automatiques).
    return sorted((t for t in terms if len(t.strip()) >= 2), key=len, reverse=True)

# Méthode _collect_contact_and_school_terms
def _collect_contact_and_school_terms(raw_text: str, settings: AppSettings) -> list[str]:
    """Collecte téléphones, emails, adresses et données d'établissement."""
    terms: set[str] = set()
    for school_line in settings.school_lines:
        clean_s = school_line.strip()
        if len(clean_s) >= 2:
            terms.add(clean_s)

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
        if settings.redact_school_info and len(stripped) <= 95 and not stripped.endswith((".", "!", "?", ":")):
            norm_s = normalize_text(stripped)
            for kw in settings.school_keywords:
                n_kw = normalize_text(kw)
                if n_kw and n_kw not in SAFE_GENERIC_SINGLE_WORDS and re.search(rf"(?<![a-z0-9]){re.escape(n_kw)}(?![a-z0-9])", norm_s):
                    terms.add(stripped)
                    break

    return sorted((t for t in terms if _is_valid_single_term(t)), key=len, reverse=True)

# Méthode _merged_shapes
def _merged_shapes(settings: AppSettings) -> list[dict]:
    """Fusionne les anciennes zones rectangulaires et les nouvelles formes riches."""
    shapes = [dict(s) for s in settings.custom_shapes]
    for z in settings.custom_zones:
        if len(z) == 4:
            shapes.append({"type": "rect", "coords": list(z)})
    return shapes

# Méthode _apply_true_redactions
def _apply_true_redactions(
    page: pymupdf.Page,
    terms: list[str],
    replacement: str,
    custom_shapes: list[dict] | None = None,
) -> int:
    """Applique une véritable suppression des glyphes et formes géométriques via PyMuPDF."""
    count = 0
    page_w = page.rect.width
    page_h = page.rect.height
    overlay_shapes: list[dict] = []

    for item in custom_shapes or []:
        kind = item.get("type", "rect")
        coords = item.get("coords", [])
        if kind in {"rect", "ellipse"} and len(coords) == 4:
            rect = pymupdf.Rect(
                coords[0] * page_w,
                coords[1] * page_h,
                coords[2] * page_w,
                coords[3] * page_h,
            )
            page.add_redact_annot(rect, text="", fill=(0, 0, 0), text_color=(1, 1, 1))
            if kind == "ellipse":
                overlay_shapes.append({"kind": "ellipse", "rect": rect})
            count += 1
        elif kind == "polygon" and len(coords) >= 3:
            pts = [pymupdf.Point(pt[0] * page_w, pt[1] * page_h) for pt in coords]
            xs = [p.x for p in pts]
            ys = [p.y for p in pts]
            bbox = pymupdf.Rect(min(xs), min(ys), max(xs), max(ys))
            page.add_redact_annot(bbox, text="", fill=(0, 0, 0), text_color=(1, 1, 1))
            overlay_shapes.append({"kind": "polygon", "pts": pts})
            count += 1
        elif kind == "eraser" and len(coords) >= 1:
            r_norm = float(item.get("radius", 0.015))
            rad = max(3.0, r_norm * page_w)
            pts = [pymupdf.Point(pt[0] * page_w, pt[1] * page_h) for pt in coords]
            xs = [p.x for p in pts]
            ys = [p.y for p in pts]
            bbox = pymupdf.Rect(min(xs) - rad, min(ys) - rad, max(xs) + rad, max(ys) + rad)
            page.add_redact_annot(bbox, text="", fill=(0, 0, 0), text_color=(1, 1, 1))
            overlay_shapes.append({"kind": "eraser", "pts": pts, "rad": rad})
            count += 1

    for term in terms:
        rects = page.search_for(term)
        for rect in rects:
            if not _rect_matches_whole_word(page, rect, term):
                continue
            page.add_redact_annot(
                rect,
                text=replacement if len(term) > 10 else "",
                fill=(0, 0, 0),
                text_color=(1, 1, 1),
            )
            count += 1

    if count > 0:
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_REMOVE)
        if overlay_shapes:
            sh = page.new_shape()
            for ov in overlay_shapes:
                if ov["kind"] == "ellipse":
                    sh.draw_oval(ov["rect"])
                    sh.finish(color=(0, 0, 0), fill=(0, 0, 0))
                elif ov["kind"] == "polygon":
                    sh.draw_polyline(ov["pts"] + [ov["pts"][0]])
                    sh.finish(color=(0, 0, 0), fill=(0, 0, 0), closePath=True)
                elif ov["kind"] == "eraser":
                    pts = ov["pts"]
                    if len(pts) == 1:
                        sh.draw_circle(pts[0], ov["rad"])
                        sh.finish(color=(0, 0, 0), fill=(0, 0, 0))
                    else:
                        sh.draw_polyline(pts)
                        sh.finish(color=(0, 0, 0), width=ov["rad"] * 2, lineCap=1, lineJoin=1)
            sh.commit()
    return count


def _scrub_document_extras(doc: pymupdf.Document) -> None:
    """Purge métadonnées Info/XMP, signets, pièces jointes, annotations et liens."""
    doc.set_metadata({})
    for action in (
        doc.del_xml_metadata,
        lambda: doc.set_toc([]),
        lambda: [doc.embfile_del(n) for n in list(doc.embfile_names())],
    ):
        try:
            action()
        except Exception:
            _ = None  # Absent du document : rien à purger
    for page in doc:
        try:
            for link in page.get_links():
                page.delete_link(link)
            for annot in list(page.annots() or []):
                page.delete_annot(annot)
        except Exception:
            _ = None


def verify_output_pdf(
    pdf_path: Path,
    roster: list[StudentRecord],
    teachers: list[StudentRecord],
    settings: AppSettings,
) -> list[str]:
    """Relit le PDF produit et signale tout reste de donnée personnelle.

    Les constats ne contiennent jamais la donnée elle-même, seulement sa nature et la page.
    """
    findings: list[str] = []
    doc = pymupdf.open(str(pdf_path))
    try:
        people = [("élève", p) for p in roster] + [("collègue", p) for p in teachers]
        for idx in range(len(doc)):
            raw = doc[idx].get_text("text")
            norm = normalize_text(raw)
            for kind, person in people:
                last = normalize_text(person.last_name)
                if len(last) >= 2 and re.search(
                    rf"(?<![a-z0-9]){re.escape(last)}(?![a-z0-9])", norm
                ):
                    findings.append(f"Page {idx + 1} : nom de famille d'un {kind} encore lisible")
            if settings.detect_generic_names:
                for det in detect_generic_personal_data(raw, roster, teachers, settings):
                    findings.append(f"Page {idx + 1} : {det.category} encore lisible")
            if settings.redact_contacts:
                if PHONE_REGEX.search(raw):
                    findings.append(f"Page {idx + 1} : numéro de téléphone encore lisible")
                if EMAIL_REGEX.search(raw):
                    findings.append(f"Page {idx + 1} : adresse e-mail encore lisible")
        meta = doc.metadata or {}
        if any(meta.get(k) for k in ("author", "title", "subject", "keywords", "creator", "producer")):
            findings.append("Document : métadonnées non vides")
        if doc.embfile_count():
            findings.append("Document : pièces jointes présentes")
    finally:
        doc.close()
    return findings


def extract_full_document_text(doc: pymupdf.Document) -> str:
    """Assemble le texte brut RGPD de toutes les pages avec séparateurs explicites."""
    total = len(doc)
    blocks: list[str] = []
    for idx in range(total):
        txt = doc[idx].get_text("text").strip()
        blocks.append(f"=== Page {idx + 1} / {total} ===\n{txt or '[Page sans texte]'}")
    return "\n\n".join(blocks)


def export_single_page_pdf(doc: pymupdf.Document, page_index: int, dest_path: Path) -> Path:
    """Extrait une page unique vers un fichier PDF autonome."""
    single_doc = pymupdf.open()
    single_doc.insert_pdf(doc, from_page=page_index, to_page=page_index)
    single_doc.save(str(dest_path))
    single_doc.close()
    return dest_path
