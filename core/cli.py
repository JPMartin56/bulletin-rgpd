"""Mode ligne de commande de bulletin-rgpd (sans interface graphique ni PyQt6).

Exemple :
    python main.py --pdf bulletins.pdf --eleves eleves.csv --collegues profs.csv --audit-json audit.json

Codes de retour : 0 = terminé, contrôle final sans réserve ; 1 = erreur ; 2 = terminé mais
points à vérifier (reste détecté par le contrôle final ou page scannée).
"""

import argparse
import json
from pathlib import Path
import sys

from config import APP_VERSION, AppSettings
from core.pdf_anonymizer import AuditReport, process_bulletins_pdf
from core.roster import StudentRecord, load_roster_csv, parse_roster_text


def build_parser() -> argparse.ArgumentParser:
    """Construit l'analyseur d'arguments."""
    p = argparse.ArgumentParser(
        prog="bulletin-rgpd",
        description="Anonymise irréversiblement un PDF de bulletins scolaires (sans interface graphique).",
    )
    p.add_argument("--version", action="version", version=f"bulletin-rgpd {APP_VERSION}")
    p.add_argument("--pdf", required=True, type=Path, help="PDF source des bulletins")
    p.add_argument("--out", type=Path, help="PDF de sortie (défaut : <source>_RGPD.pdf)")
    p.add_argument("--eleves", type=Path, help="liste des élèves (CSV/TXT : NOM;Prénom)")
    p.add_argument("--collegues", type=Path, help="liste des collègues (CSV/TXT)")
    p.add_argument("--etablissement", type=Path, help="fichier texte : une ligne d'établissement à masquer par ligne")
    p.add_argument("--mot-de-passe", dest="password", help="mot de passe d'ouverture du PDF")
    p.add_argument("--masquer-prenoms", action="store_true", help="masquer aussi les prénoms des élèves")
    p.add_argument("--masquer-prenoms-collegues", action="store_true", help="masquer aussi les prénoms des collègues")
    p.add_argument("--generique", action="store_true", help="activer la détection générique (expérimental)")
    p.add_argument("--garder-images", action="store_true", help="ne pas supprimer les images")
    p.add_argument("--sans-dedoublonnage", action="store_true", help="désactiver les deux dédoublonnages")
    p.add_argument("--config-utilisateur", action="store_true",
                   help="reprendre les réglages, listes et zones enregistrés par l'interface graphique")
    p.add_argument("--audit-json", type=Path, help="écrit un bilan JSON anonyme (compteurs uniquement, sans nom)")
    p.add_argument("--detail", action="store_true",
                   help="affiche dans le terminal les élèves manquants et les éléments masqués (données personnelles)")
    p.add_argument("--quiet", "-q", action="store_true", help="n'affiche que les erreurs et le verdict")
    return p


def _read_lines(path: Path) -> list[str]:
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return [ln.strip() for ln in path.read_text(encoding=enc).splitlines() if ln.strip()]
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Impossible de décoder {path}")


def _roster(path: Path | None, fallback_lines: list[str]) -> list[StudentRecord]:
    if path is not None:
        return load_roster_csv(path)
    return parse_roster_text("\n".join(fallback_lines))


def audit_to_dict(report: AuditReport) -> dict:
    """Bilan sans aucune donnée personnelle : uniquement des compteurs et des numéros de page."""
    return {
        "version": APP_VERSION,
        "pages_initiales": report.total_pages_initial,
        "pages_finales": report.total_pages_final,
        "pages_identiques_supprimees": report.exact_duplicates_removed,
        "doublons_eleves_supprimes": len(report.student_duplicates_removed),
        "images_supprimees": report.images_removed_count,
        "zones_caviardees": report.redactions_applied_count,
        "eleves_trouves": len(report.matched_students),
        "eleves_manquants": len(report.missing_students),
        "pages_sans_correspondance": report.unmatched_pages,
        "pages_scannees_sans_texte": report.image_only_pages,
        "elements_detection_generique": len(report.generic_detections),
        "controle_final_constats": report.residual_findings,
        "controle_final_ok": report.verification_ok,
    }


def run_cli(argv: list[str]) -> int:
    """Exécute l'anonymisation depuis la ligne de commande et retourne le code de sortie."""
    args = build_parser().parse_args(argv)
    say = (lambda *_a: None) if args.quiet else (lambda *a: print(*a, file=sys.stderr))
    try:
        if not args.pdf.is_file():
            raise FileNotFoundError(f"PDF introuvable : {args.pdf}")
        out = args.out or args.pdf.with_name(args.pdf.stem + "_RGPD.pdf")
        if out.resolve() == args.pdf.resolve():
            raise ValueError("Le PDF de sortie ne peut pas écraser le PDF source")

        settings = AppSettings.load() if args.config_utilisateur else AppSettings()
        base_lines = (settings.roster_lines, settings.teachers_lines) if args.config_utilisateur else ([], [])
        roster = _roster(args.eleves, base_lines[0])
        teachers = _roster(args.collegues, base_lines[1])
        if args.etablissement:
            settings.school_lines = _read_lines(args.etablissement)
        if args.masquer_prenoms:
            settings.keep_first_name = False
        if args.masquer_prenoms_collegues:
            settings.keep_teacher_first_name = False
        if args.generique:
            settings.detect_generic_names = True
        if args.garder_images:
            settings.remove_all_images = False
        if args.sans_dedoublonnage:
            settings.deduplicate_pages = False
            settings.deduplicate_by_student = False

        def progress(step: int, status: str, _pct: int, msg: str) -> None:
            if status == "done":
                say(f"[{step}/5] {msg}")

        report = process_bulletins_pdf(
            input_pdf=args.pdf, output_pdf=out, roster=roster, settings=settings,
            teachers=teachers, apply_custom_zones=args.config_utilisateur,
            progress_cb=progress, pdf_password=args.password,
        )
    except PermissionError:
        print("Erreur : PDF protégé, indiquez --mot-de-passe", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - message clair pour l'utilisateur
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1

    if args.audit_json:
        args.audit_json.write_text(json.dumps(audit_to_dict(report), indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"PDF anonymisé : {out}")
    say(f"Pages : {report.total_pages_initial} -> {report.total_pages_final} | images supprimées : {report.images_removed_count} "
        f"| zones caviardées : {report.redactions_applied_count}")
    if roster:
        say(f"Élèves trouvés : {len(report.matched_students)}/{len(roster)} (manquants : {len(report.missing_students)})")
    if args.detail:
        for name in report.missing_students:
            print(f"  manquant : {name}", file=sys.stderr)
        for item in report.generic_detections:
            print(f"  masqué (générique) : {item}", file=sys.stderr)
    elif report.generic_detections:
        say(f"Détection générique : {len(report.generic_detections)} élément(s) masqué(s) (--detail pour les lister)")
    if report.verification_ok:
        print("Contrôle final : aucun reste détecté")
        return 0
    print("Contrôle final : POINTS À VÉRIFIER avant tout partage")
    for finding in report.residual_findings:
        print(f"  - {finding}")
    if report.image_only_pages:
        print(f"  - Pages sans texte (scan) : {report.image_only_pages}")
    return 2
