"""Analyse des listes officielles d'élèves (CSV ou texte libre) et normalisation."""

# Imports de la bibliothèque standard Python
import csv
from dataclasses import dataclass
import io
from pathlib import Path
import re
import unicodedata


@dataclass(frozen=True)
class StudentRecord:
    """Représente un élève issu de la liste officielle de la classe."""

    # Nom de famille normalisé en majuscules
    last_name: str
    # Prénom normalisé avec initiale majuscule
    first_name: str

    @property
    def full_name(self) -> str:
        """Retourne le nom complet formaté."""
        # Concaténation propre du nom et du prénom sans espaces parasites
        return f"{self.last_name} {self.first_name}".strip()

    @property
    def normalized_key(self) -> str:
        """Clé canonique sans accents ni casse pour la comparaison robuste."""
        # Génération d'une clé insensible aux accents et à la casse
        raw = f"{self.last_name} {self.first_name}".strip()
        return normalize_text(raw)


def normalize_text(value: str) -> str:
    """Supprime les accents, met en minuscules et normalise les espaces."""
    # Décomposition Unicode NFD pour isoler les signes diacritiques
    decomposed = unicodedata.normalize("NFD", value)
    # Suppression des caractères diacritiques (catégorie Unicode Mn)
    without_accents = "".join(
        ch for ch in decomposed if unicodedata.category(ch) != "Mn"
    )
    # Remplacement de la ponctuation par des espaces et passage en minuscules
    cleaned = re.sub(r"[^a-zA-Z0-9\s-]", " ", without_accents).lower()
    # Fusion des espaces consécutifs en un seul espace
    return re.sub(r"\s+", " ", cleaned).strip()


def parse_roster_text(raw_text: str) -> list[StudentRecord]:
    """Parse une liste d'élèves depuis un texte copier-coller ou contenu CSV."""
    # Filtrage des lignes vides ou composées uniquement d'espaces
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    if not lines:
        return []

    # Détection automatique du séparateur CSV (; puis , sinon tabulation)
    delimiter = ";" if ";" in lines[0] else ("," if "," in lines[0] else "\t")
    students: list[StudentRecord] = []
    seen_keys: set[str] = set()

    # Lecture ligne par ligne via le module csv standard
    reader = csv.reader(io.StringIO("\n".join(lines)), delimiter=delimiter)
    for row in reader:
        # Suppression des cellules vides sur la ligne courante
        cells = [c.strip() for c in row if c.strip()]
        if not cells:
            continue
        # Exclusion des lignes d'en-tête classiques (Nom, Prénom...)
        header_probe = normalize_text(" ".join(cells))
        if header_probe in {"nom prenom", "prenom nom", "eleve", "nom", "name"}:
            continue

        # Extraction du couple (Nom, Prénom) et déduplication
        last_name, first_name = _extract_name_pair(cells)
        if not last_name:
            continue
        record = StudentRecord(last_name=last_name, first_name=first_name)
        if record.normalized_key not in seen_keys:
            seen_keys.add(record.normalized_key)
            students.append(record)

    return students


def load_roster_csv(csv_path: Path) -> list[StudentRecord]:
    """Charge et parse un fichier CSV encodé en UTF-8 ou Latin-1."""
    # Tentative successive des encodages courants sous Linux et Windows
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            # Lecture du contenu complet du fichier CSV
            content = csv_path.read_text(encoding=encoding)
            return parse_roster_text(content)
        except UnicodeDecodeError:
            # Repli sur l'encodage suivant en cas d'erreur de décodage
            continue
    # Levée d'une exception explicite si aucun encodage ne fonctionne
    raise ValueError(f"Impossible de décoder le fichier CSV : {csv_path}")


def _extract_name_pair(cells: list[str]) -> tuple[str, str]:
    """Extrait (Nom, Prénom) depuis une ligne CSV ou une chaîne libre."""
    # Cas 1 : fichier CSV avec colonnes séparées (ex. DUPONT;Camille)
    if len(cells) >= 2:
        return cells[0].upper(), cells[1].title()

    # Cas 2 : chaîne unique contenant nom et prénom séparés par des espaces
    tokens = cells[0].split()
    if len(tokens) == 1:
        return tokens[0].upper(), ""

    # Séparation entre mots en MAJUSCULES (Nom) et mots en casse mixte (Prénom)
    upper_tokens = [t for t in tokens if t.isupper() and len(t) > 1]
    other_tokens = [t for t in tokens if t not in upper_tokens]
    if upper_tokens and other_tokens:
        return " ".join(upper_tokens), " ".join(other_tokens).title()

    # Cas par défaut : premier mot = Nom, le reste = Prénom
    return tokens[0].upper(), " ".join(tokens[1:]).title()
