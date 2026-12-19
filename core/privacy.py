"""Mode discret : masque les noms de fichiers et de personnes affichés par l'interface.

Utile pour les captures d'écran, la projection et les demandes d'aide. L'état est global au
processus (une seule fenêtre) ; il n'a aucun effet sur les fichiers produits.
"""

from pathlib import Path, PurePath
import re

MASK = "•" * 6
_discreet = False
_SUFFIX = re.compile(r"((?:_RGPD)?(?:_page_\d+)?)$")


def set_discreet(enabled: bool) -> None:
    """Active ou désactive le mode discret."""
    global _discreet
    _discreet = bool(enabled)


def is_discreet() -> bool:
    """Retourne l'état courant du mode discret."""
    return _discreet


def display_name(filename: str) -> str:
    """Nom de fichier à afficher : masqué en mode discret, avec extension et suffixes techniques conservés."""
    if not _discreet:
        return filename
    p = PurePath(filename)
    suffix = _SUFFIX.search(p.stem).group(1)  # type: ignore[union-attr]
    return f"{MASK}{suffix}{p.suffix}"


def display_path(path: Path) -> str:
    """Chemin à afficher : en mode discret, seul le nom masqué est montré (le dossier peut contenir un nom)."""
    return display_name(path.name) if _discreet else str(path)


def hide_names(names: list[str], label: str = "Élève") -> list[str]:
    """Remplace des noms de personnes par « Élève n°1 », « Élève n°2 »... en mode discret."""
    if not _discreet:
        return list(names)
    return [f"{label} n°{i}" for i in range(1, len(names) + 1)]


def hide_detail(item: str) -> str:
    """Retire la donnée personnelle d'un constat « Page N · catégorie : texte » ou « Page N (NOM Prénom) »."""
    if not _discreet:
        return item
    item = item.split(" : ", 1)[0]
    return re.sub(r"\s*\([^)]*\)$", "", item)
