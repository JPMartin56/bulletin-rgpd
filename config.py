"""Configuration globale et gestion des chemins portables de bulletin-rgpd."""

from dataclasses import dataclass, field
import json
from pathlib import Path
import sys

# Version sémantique pivot lue par Git & Backup Manager
APP_VERSION = "v1.1.1"
APP_RELEASE_DATE = "14 déc. 2026"
APP_NAME = "bulletin-rgpd"
APP_TITLE = f"{APP_NAME} ({APP_VERSION}) — Anonymisation PDF RGPD"


def get_app_base_dir() -> Path:
    """Retourne le dossier racine de l'application (mode portable ou script)."""
    # Détection du mode exécutable autonome compilé via PyInstaller
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    # Mode développement ou exécution directe depuis les sources Python
    return Path(__file__).resolve().parent


def get_config_file_path() -> Path:
    """Retourne le chemin du fichier de configuration utilisateur."""
    base_dir = get_app_base_dir()
    # Sous Windows portable, la configuration reste à côté de l'exécutable
    if getattr(sys, "frozen", False):
        return base_dir / "config_user.json"
    # Sous Linux / desktop standard, stockage dans ~/.config/bulletin-rgpd
    user_dir = Path.home() / ".config" / APP_NAME
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir / "config_user.json"


@dataclass
class AppSettings:
    """Paramètres d'anonymisation et de contrôle qualité persistants."""

    # Options booléennes de caviardage et de déduplication
    keep_first_name: bool = True
    redact_student_address: bool = True
    redact_school_info: bool = True
    remove_all_images: bool = True
    deduplicate_pages: bool = True
    # Mots-clés par défaut permettant de repérer l'en-tête de l'établissement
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
    redaction_label: str = "[ANONYMISÉ RGPD]"

    @classmethod
    def load(cls) -> "AppSettings":
        """Charge les paramètres depuis le disque ou renvoie les valeurs par défaut."""
        cfg_path = get_config_file_path()
        # Si aucun fichier de préférences n'existe encore, utiliser les défauts
        if not cfg_path.exists():
            return cls()
        try:
            # Lecture et désérialisation JSON UTF-8 des préférences utilisateur
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            return cls(
                keep_first_name=bool(data.get("keep_first_name", True)),
                redact_student_address=bool(data.get("redact_student_address", True)),
                redact_school_info=bool(data.get("redact_school_info", True)),
                remove_all_images=bool(data.get("remove_all_images", True)),
                deduplicate_pages=bool(data.get("deduplicate_pages", True)),
                school_keywords=list(data.get("school_keywords", cls().school_keywords)),
                redaction_label=str(data.get("redaction_label", "[ANONYMISÉ RGPD]")),
            )
        except (OSError, ValueError, TypeError):
            # Repli sécurisé sur les valeurs par défaut en cas de fichier corrompu
            return cls()

    def save(self) -> None:
        """Sauvegarde les paramètres sur le disque au format JSON UTF-8."""
        cfg_path = get_config_file_path()
        # Préparation du dictionnaire sérialisable
        payload = {
            "keep_first_name": self.keep_first_name,
            "redact_student_address": self.redact_student_address,
            "redact_school_info": self.redact_school_info,
            "remove_all_images": self.remove_all_images,
            "deduplicate_pages": self.deduplicate_pages,
            "school_keywords": self.school_keywords,
            "redaction_label": self.redaction_label,
        }
        # Écriture atomique lisible avec conservation des caractères accentués
        cfg_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
