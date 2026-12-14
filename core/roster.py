"""Analyse des listes officielles d'élèves (CSV ou texte libre) et normalisation."""

import csv
from dataclasses import dataclass
import io
from pathlib import Path
import re
import unicodedata


@dataclass(frozen=True)
class StudentRecord:
    """Représente un élève issu de la liste officielle de la classe."""

    last_name: str
    first_name: str

    @property
    def full_name(self) -> str:
        """Retourne le nom complet formaté."""
        return f"{self.last_name} {self.first_name}".strip()

    @property
    def normalized_key(self) -> str:
        """Clé canonique sans accents ni casse pour la comparaison robuste."""
        raw = f"{self.last_name} {self.first_name}".strip()
        return normalize_text(raw)


def normalize_text(value: str) -> str:
    """Supprime les accents, met en minuscules et normalise les espaces."""
    decomposed = unicodedata.normalize("NFD", value)
    without_accents = "".join(
        ch for ch in decomposed if unicodedata.category(ch) != "Mn"
    )
    cleaned = re.sub(r"[^a-zA-Z0-9\s-]", " ", without_accents).lower()
    return re.sub(r"\s+", " ", cleaned).strip()


def parse_roster_text(raw_text: str) -> list[StudentRecord]:
    """Parse une liste d'élèves depuis un texte copier-coller ou contenu CSV."""
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    if not lines:
        return []

    delimiter = ";" if ";" in lines[0] else ("," if "," in lines[0] else "\t")
    students: list[StudentRecord] = []
    seen_keys: set[str] = set()

    reader = csv.reader(io.StringIO("\n".join(lines)), delimiter=delimiter)
    for row in reader:
        cells = [c.strip() for c in row if c.strip()]
        if not cells:
            continue
        header_probe = normalize_text(" ".join(cells))
        if header_probe in {"nom prenom", "prenom nom", "eleve", "nom", "name"}:
            continue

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
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            content = csv_path.read_text(encoding=encoding)
            return parse_roster_text(content)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Impossible de décoder le fichier CSV : {csv_path}")


def _extract_name_pair(cells: list[str]) -> tuple[str, str]:
    """Extrait (Nom, Prénom) depuis une ligne CSV ou une chaîne libre."""
    if len(cells) >= 2:
        return cells[0].upper(), cells[1].title()

    tokens = cells[0].split()
    if len(tokens) == 1:
        return tokens[0].upper(), ""

    upper_tokens = [t for t in tokens if t.isupper() and len(t) > 1]
    other_tokens = [t for t in tokens if t not in upper_tokens]
    if upper_tokens and other_tokens:
        return " ".join(upper_tokens), " ".join(other_tokens).title()

    return tokens[0].upper(), " ".join(tokens[1:]).title()
