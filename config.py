"""Configuration globale et gestion des chemins portables de bulletin-rgpd."""

# ==============================================================================
# IMPORTS STANDARD
# ==============================================================================
from dataclasses import dataclass, field
import json
from pathlib import Path
import sys

# ==============================================================================
# CONSTANTES DE VERSIONNING (PIVOT GIT & BACKUP MANAGER)
# ==============================================================================
# Lien vers le suivi des anomalies (modifiable librement)
ISSUES_URL = "/".join(["https:/", "github.com", "jpmartin56", "bulletin-rgpd", "issues", "new"])

RELEASES_URL = "/".join(["https:/", "github.com", "jpmartin56", "bulletin-rgpd", "releases"])

CODEBASE_LINES = 6192
CODEBASE_FILES = 25

def get_codebase_stats() -> tuple[int, int]:
    """Calcule le nombre de fichiers .py et de lignes de code (avec repli pour binaires PyInstaller)."""
    root_dir = Path(__file__).resolve().parent
    files, lines = 0, 0
    for sub in ("", "core", "ui", "tests"):
        folder = root_dir / sub if sub else root_dir
        if folder.is_dir():
            for p in folder.glob("*.py"):
                try:
                    lines += len(p.read_text(encoding="utf-8", errors="ignore").splitlines())
                    files += 1
                except OSError:
                    continue
    if lines == 0 or files == 0:
        return CODEBASE_LINES, CODEBASE_FILES
    return lines, files

APP_VERSION = "v3.12.1"
APP_RELEASE_DATE = "19 déc. 2026"
APP_NAME = "bulletin-rgpd"
APP_TITLE = f"{APP_NAME} ({APP_VERSION}) — Anonymisation PDF RGPD"

# ==============================================================================
# RÉSOLUTION DES CHEMINS MULTIPLATEFORMES (LINUX & WINDOWS PORTABLE)
# ==============================================================================
def get_app_base_dir() -> Path:
    """Retourne le dossier racine de l'application (mode portable ou script)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent

def get_config_file_path() -> Path:
    """Retourne le chemin du fichier de configuration utilisateur."""
    base_dir = get_app_base_dir()
    if getattr(sys, "frozen", False):
        return base_dir / "config_user.json"
    user_dir = Path.home() / ".config" / APP_NAME
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir / "config_user.json"

def get_log_file_path() -> Path:
    """Retourne le chemin multiplateforme du journal système."""
    if getattr(sys, "frozen", False):
        return get_app_base_dir() / f"{APP_NAME}.log"
    state_dir = Path.home() / ".local" / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir / f"{APP_NAME}.log"

# ==============================================================================
# MODÈLE DE PARAMÈTRES PERSISTANTS
# ==============================================================================
@dataclass
class AppSettings:
    """Paramètres d'anonymisation, d'apparence et de contrôle qualité persistants."""

    # Options de caviardage et déduplication
    keep_first_name: bool = True
    keep_teacher_first_name: bool = True
    redact_student_address: bool = True
    redact_contacts: bool = True
    redact_school_info: bool = True
    remove_all_images: bool = True
    deduplicate_pages: bool = True
    deduplicate_by_student: bool = True
    # Vérification des nouvelles versions sur GitHub au démarrage (désactivable)
    check_updates: bool = True
    # Mode discret : masque noms de fichiers et de personnes dans l'interface (captures d'écran)
    discreet_mode: bool = False
    # Détection heuristique de noms/INE/dates hors listes (désactivée par défaut)
    detect_generic_names: bool = False
    ui_font_size: int = 15
    # Données exactes de l'établissement saisies par l'utilisateur (1 élément par ligne)
    school_lines: list[str] = field(default_factory=list)
    # Liste persistante des collègues (enseignants) à caviarder
    roster_lines: list[str] = field(default_factory=list)
    teachers_lines: list[str] = field(default_factory=list)
    # Mots-clés génériques d'établissement / adresse
    school_keywords: list[str] = field(
        default_factory=lambda: [
            "Collège",
            "Lycée",
            "École",
            "Académie",
            "Rue",
            "Avenue",
            "Boulevard",
            "Allée",
            "Place",
            "BP ",
            "CS ",
            "Cedex",
        ]
    )
    redaction_label: str = "[ANONYMISÉ RGPD]"
    ui_theme: str = "Pure Daylight (Clair)"
    accent_color: str = "#e05a2b"
    zone_redaction_label: str = "[ZONE MASQUÉE]"
    # Zones géométriques normalisées [x0, y0, x1, y1] dessinées sur aperçu
    custom_zones: list[list[float]] = field(default_factory=list)
    # Formes géométriques riches (rect, ellipse, polygon, eraser) normalisées
    custom_shapes: list[dict] = field(default_factory=list)

    @classmethod
    def load(cls) -> "AppSettings":
        """Charge les paramètres depuis le disque ou renvoie les valeurs par défaut."""
        cfg_path = get_config_file_path()
        if not cfg_path.exists():
            return cls()
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            return cls(
                keep_first_name=bool(data.get("keep_first_name", True)),
                keep_teacher_first_name=bool(data.get("keep_teacher_first_name", True)),
                redact_student_address=bool(data.get("redact_student_address", True)),
                redact_contacts=bool(data.get("redact_contacts", True)),
                redact_school_info=bool(data.get("redact_school_info", True)),
                remove_all_images=bool(data.get("remove_all_images", True)),
                deduplicate_pages=bool(data.get("deduplicate_pages", True)),
                deduplicate_by_student=bool(data.get("deduplicate_by_student", True)),
                check_updates=bool(data.get("check_updates", True)),
                discreet_mode=bool(data.get("discreet_mode", False)),
                detect_generic_names=bool(data.get("detect_generic_names", False)),
                ui_font_size=int(data.get("ui_font_size", 15)),
                ui_theme=str(data.get("ui_theme", "Pure Daylight (Clair)")),
                accent_color=str(data.get("accent_color", "#e05a2b")),
                school_lines=list(data.get("school_lines", [])),
                roster_lines=list(data.get("roster_lines", [])),
                teachers_lines=list(data.get("teachers_lines", [])),
                school_keywords=[k for k in data.get("school_keywords", cls().school_keywords) if k.strip().lower() not in {"établissement", "etablissement"}],
                redaction_label=str(data.get("redaction_label", "[ANONYMISÉ RGPD]")),
                zone_redaction_label=str(data.get("zone_redaction_label", "[ZONE MASQUÉE]")),
                custom_zones=list(data.get("custom_zones", [])),
                custom_shapes=list(data.get("custom_shapes", [])),
            )
        except (OSError, ValueError, TypeError):
            return cls()

    def save(self) -> None:
        """Sauvegarde les paramètres sur le disque au format JSON UTF-8."""
        cfg_path = get_config_file_path()
        payload = {
            "keep_first_name": self.keep_first_name,
            "keep_teacher_first_name": self.keep_teacher_first_name,
            "redact_student_address": self.redact_student_address,
            "redact_contacts": self.redact_contacts,
            "redact_school_info": self.redact_school_info,
            "remove_all_images": self.remove_all_images,
            "deduplicate_pages": self.deduplicate_pages,
            "deduplicate_by_student": self.deduplicate_by_student,
            "check_updates": self.check_updates,
            "discreet_mode": self.discreet_mode,
            "detect_generic_names": self.detect_generic_names,
            "ui_font_size": self.ui_font_size,
            "ui_theme": self.ui_theme,
            "accent_color": self.accent_color,
            "school_lines": self.school_lines,
            "roster_lines": self.roster_lines,
            "teachers_lines": self.teachers_lines,
            "school_keywords": self.school_keywords,
            "redaction_label": self.redaction_label,
            "zone_redaction_label": self.zone_redaction_label,
            "custom_zones": self.custom_zones,
            "custom_shapes": self.custom_shapes,
        }
        cfg_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
