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
# Version sémantique officielle lue automatiquement par l'analyseur AST
APP_VERSION = "v1.5.1"
# Date de release affichée dans le bandeau d'en-tête et le dialogue À propos
APP_RELEASE_DATE = "14 déc. 2026"
# Identifiant technique du projet et nom du dossier de configuration
APP_NAME = "bulletin-rgpd"
# Titre complet affiché dans la barre de fenêtre de l'application Qt6
APP_TITLE = f"{APP_NAME} ({APP_VERSION}) — Anonymisation PDF RGPD"

# ==============================================================================
# RÉSOLUTION DES CHEMINS MULTIPLATEFORMES (LINUX & WINDOWS PORTABLE)
# ==============================================================================
def get_app_base_dir() -> Path:
    """Retourne le dossier racine de l'application (mode portable ou script)."""
    # Vérifie si l'application est empaquetée via PyInstaller (--onefile)
    if getattr(sys, "frozen", False):
        # En mode compilé, retourne le répertoire contenant l'exécutable .exe
        return Path(sys.executable).resolve().parent
    # En mode interprété Python, retourne le répertoire racine du dépôt
    return Path(__file__).resolve().parent

def get_config_file_path() -> Path:
    """Retourne le chemin du fichier de configuration utilisateur."""
    # Récupération du répertoire de base selon le mode d'exécution
    base_dir = get_app_base_dir()
    # Sous Windows autonome sans installeur, stockage portable à côté du .exe
    if getattr(sys, "frozen", False):
        return base_dir / "config_user.json"
    # Sous Linux (openSUSE Tumbleweed), utilisation de ~/.config/bulletin-rgpd
    user_dir = Path.home() / ".config" / APP_NAME
    # Création récursive du dossier de configuration s'il n'existe pas encore
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir / "config_user.json"


def get_log_file_path() -> Path:
    """Retourne le chemin multiplateforme du journal système."""
    # Sous Windows portable, le journal reste à côté de l'exécutable
    if getattr(sys, "frozen", False):
        return get_app_base_dir() / f"{APP_NAME}.log"
    # Sous Linux (XDG State), utilisation de ~/.local/state/bulletin-rgpd.log
    state_dir = Path.home() / ".local" / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir / f"{APP_NAME}.log"

# ==============================================================================
# MODÈLE DE PARAMÈTRES PERSISTANTS
# ==============================================================================
@dataclass
class AppSettings:
    """Paramètres d'anonymisation, d'apparence et de contrôle qualité persistants."""

    # Conserver le prénom de l'élève tout en caviardant le nom de famille
    keep_first_name: bool = True
    # Masquer automatiquement la rue et le code postal de l'élève
    redact_student_address: bool = True
    # Masquer le nom et les coordonnées de l'établissement scolaire
    redact_school_info: bool = True
    # Supprimer physiquement toutes les images (photo élève, logo officiel)
    remove_all_images: bool = True
    # Détecter et éliminer les pages de bulletins en double
    deduplicate_pages: bool = True
    # Taille globale de la police d'interface en pixels
    ui_font_size: int = 15
    # Liste des mots-clés déclenchant le caviardage de l'en-tête établissement
    school_keywords: list[str] = field(
        default_factory=lambda: [
            "Collège",
            "Lycée",
            "École",
            "Académie",
            "Établissement",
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
    # Libellé de remplacement affiché sur les zones caviardées longues
    redaction_label: str = "[ANONYMISÉ RGPD]"
    # Zones géométriques normalisées [x0, y0, x1, y1] dessinées sur aperçu
    custom_zones: list[list[float]] = field(default_factory=list)
    # Zones géométriques normalisées [x0, y0, x1, y1] dessinées sur aperçu
    custom_zones: list[list[float]] = field(default_factory=list)

    @classmethod
    def load(cls) -> "AppSettings":
        """Charge les paramètres depuis le disque ou renvoie les valeurs par défaut."""
        # Localisation du fichier JSON de configuration utilisateur
        cfg_path = get_config_file_path()
        # Si l'utilisateur lance l'application pour la première fois, défauts
        if not cfg_path.exists():
            return cls()
        try:
            # Lecture brute UTF-8 et décodage JSON sécurisé
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            # Reconstruction typée de l'objet AppSettings avec valeurs de repli
            return cls(
                keep_first_name=bool(data.get("keep_first_name", True)),
                redact_student_address=bool(data.get("redact_student_address", True)),
                redact_school_info=bool(data.get("redact_school_info", True)),
                remove_all_images=bool(data.get("remove_all_images", True)),
                deduplicate_pages=bool(data.get("deduplicate_pages", True)),
                ui_font_size=int(data.get("ui_font_size", 15)),
                school_keywords=list(data.get("school_keywords", cls().school_keywords)),
                redaction_label=str(data.get("redaction_label", "[ANONYMISÉ RGPD]")),
                custom_zones=list(data.get("custom_zones", [])),
                custom_zones=list(data.get("custom_zones", [])),
            )
        except (OSError, ValueError, TypeError):
            # En cas de corruption JSON ou erreur disque, retour aux défauts
            return cls()

    def save(self) -> None:
        """Sauvegarde les paramètres sur le disque au format JSON UTF-8."""
        # Récupération du chemin cible (portable ou ~/.config)
        cfg_path = get_config_file_path()
        # Sérialisation explicite de chaque option utilisateur
        payload = {
            "keep_first_name": self.keep_first_name,
            "redact_student_address": self.redact_student_address,
            "redact_school_info": self.redact_school_info,
            "remove_all_images": self.remove_all_images,
            "deduplicate_pages": self.deduplicate_pages,
            "ui_font_size": self.ui_font_size,
            "school_keywords": self.school_keywords,
            "redaction_label": self.redaction_label,
            "custom_zones": self.custom_zones,
            "custom_zones": self.custom_zones,
        }
        # Écriture formatée sur disque en conservant les accents français
        cfg_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
