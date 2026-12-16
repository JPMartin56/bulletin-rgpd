"""Gestionnaire de journal système, exceptions non gérées et faulthandler."""

# Imports standards pour la capture d'erreurs et l'écriture horodatée
from datetime import datetime
import faulthandler
from pathlib import Path
import sys
import traceback

from config import get_log_file_path

# Référence globale du descripteur de fichier ouvert pour faulthandler
_FAULT_FILE_HANDLE = None

def init_system_logger() -> Path:
    """Active faulthandler et redirige les exceptions non gérées vers le journal."""
    global _FAULT_FILE_HANDLE
    # Résolution du chemin multiplateforme du fichier .log
    log_path = get_log_file_path()
    try:
        # Ouverture en mode ajout UTF-8 pour enregistrer les segfaults natifs Qt/C++
        _FAULT_FILE_HANDLE = log_path.open("a", encoding="utf-8")
        faulthandler.enable(file=_FAULT_FILE_HANDLE, all_threads=True)
    except OSError:
        _ = None  # Ignoré intentionnellement
    # Interception des exceptions Python non gérées
    def _handle_uncaught(exc_type, exc_value, exc_tb) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        details = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        log_error("Exception non interceptée", details)

    sys.excepthook = _handle_uncaught
    return log_path

def log_error(context: str, details: str = "") -> None:
    """Ajoute une entrée d'erreur horodatée dans le journal système."""
    # Horodatage lisible et écriture atomique dans le journal
    log_path = get_log_file_path()
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    block = f"[{stamp}] ERROR — {context}\n{details.strip()}\n\n"
    try:
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(block)
    except OSError:
        _ = None  # Ignoré intentionnellement
def read_system_log() -> tuple[str, bool]:
    """Lit le contenu du journal et indique si au moins une erreur est présente."""
    # Lecture du fichier .log et détection des mots-clés d'erreur
    log_path = get_log_file_path()
    if not log_path.exists():
        return "✅ Journal effacé.", False
    try:
        content = log_path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return "✅ Journal effacé.", False
    if not content or content == "✅ Journal effacé.":
        return "✅ Journal effacé.", False

    lower = content.lower()
    has_error = any(
        token in lower
        for token in ("error", "erreur", "traceback", "fatal python error", "segmentation fault", "exception")
    )
    return content, has_error

def clear_system_log() -> None:
    """Efface le journal et inscrit le marqueur d'état sain."""
    # Réinitialisation propre du journal système
    log_path = get_log_file_path()
    try:
        log_path.write_text("✅ Journal effacé.\n", encoding="utf-8")
    except OSError:
        _ = None  # Ignoré intentionnellement