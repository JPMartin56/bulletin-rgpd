"""Détection générique (optionnelle) de données personnelles absentes des listes fournies.

Complète le caviardage par listes : civilités, « NOM Prénom » / « Prénom NOM », numéros INE,
dates de naissance et variantes d'écriture (tirets, accents) des noms des listes.
Cette détection est heuristique : elle peut produire des faux positifs, d'où son caractère
optionnel (option « detect_generic_names », désactivée par défaut) et le détail fourni dans le bilan.
"""

from dataclasses import dataclass
from datetime import date
import re
import unicodedata

from config import AppSettings
from core.roster import StudentRecord, normalize_text

_CAP = "A-ZÀ-ÖØ-Ý"
_LOW = "a-zà-öø-ÿ"
_UPPER_WORD = rf"[{_CAP}]{{2,}}(?:-[{_CAP}]{{2,}})*"
_CAP_WORD = rf"[{_CAP}][{_LOW}]+(?:-[{_CAP}][{_LOW}]+)*"
_ANY_WORD = rf"(?:{_UPPER_WORD}|{_CAP_WORD})"

NOM_PRENOM_REGEX = re.compile(rf"(?<![\w-])({_UPPER_WORD})[ \t]+({_CAP_WORD})(?![\w-])")
PRENOM_NOM_REGEX = re.compile(rf"(?<![\w-])({_CAP_WORD})[ \t]+({_UPPER_WORD})(?![\w-])")
CIVILITY_REGEX = re.compile(
    rf"(?<!\w)(?:M\.|Mme|Mlle|Mr|Monsieur|Madame|Mademoiselle)[ \t]+({_ANY_WORD})(?:[ \t]+({_ANY_WORD}))?"
)
# INE / BEA : 9 chiffres + 2 lettres (format récent) ou 10 chiffres + 1 lettre (ancien format)
INE_REGEX = re.compile(r"(?<![\w])(?:\d{9}[A-Za-z]{2}|\d{10}[A-Za-z])(?![\w])")
DATE_NUM_REGEX = re.compile(
    r"(?<![\d/.-])(0?[1-9]|[12]\d|3[01])[/.-](0?[1-9]|1[0-2])[/.-]((?:19|20)\d{2})(?!\d)"
)
BIRTH_TEXT_REGEX = re.compile(
    r"(?i)\bn[ée]e?(?:\(e\))?[ \t]+le[ \t]+(\d{1,2}(?:er)?[ \t]+"
    r"(?:janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[ée]cembre)"
    r"[ \t]+(?:19|20)\d{2})"
)
BIRTH_CONTEXT_REGEX = re.compile(r"(?i)naissance|\bn[ée]e?\b")

# Mots courants (forme normalisée) qui ressemblent à un nom en capitales ou capitalisé
_STOP = set(
    """bulletin trimestre trimestriel trimestrielle semestre semestriel annexe college lycee ecole etablissement
    classe eleve eleves professeur professeurs enseignant principal principale appreciation appreciations
    moyenne moyennes bilan conseil vie scolaire scolaires mathematiques maths francais histoire geographie
    anglais espagnol allemand italien latin physique chimie svt eps sti technologie musique arts plastiques
    education civique emc lv lv1 lv2 ap ds dm sciences sport tres bon bien assez excellent satisfaisant
    insuffisant fragile moyen correct travail resultats resultat ensemble niveau encouragements felicitations
    avertissement comportement assiduite absences retards absence retard le la les de des du un une et ou en au
    aux par pour sur sous avec sans dans notes note date page total rue avenue boulevard place allee chemin
    impasse route cedex academie ministere republique nationale monsieur madame mademoiselle mme mlle mr
    directeur directrice cpe documentation orientation parents famille responsable legal annee periode matiere
    matieres discipline disciplines coefficient competences competence maitrise acquis evalue absent dispense
    oral ecrit controle devoir devoirs participation attitude methode efforts progres progression regulier
    reguliers serieux serieuse bavardages bavardage terminale seconde premiere sixieme cinquieme quatrieme
    troisieme generales generale general generaux""".split()
)


@dataclass(frozen=True)
class Detection:
    """Donnée détectée : catégorie lisible et texte exact à caviarder."""

    category: str
    text: str


def _is_stop(*tokens: str) -> bool:
    """Vrai si l'un des mots (ou sous-mots séparés par tiret/apostrophe) est un mot courant."""
    for tok in tokens:
        for part in re.split(r"[-\s']", tok):
            if normalize_text(part) in _STOP:
                return True
    return False


def _strip_accents(value: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", value) if unicodedata.category(c) != "Mn")


def _name_variants(value: str) -> set[str]:
    """Variantes d'écriture d'un nom : tiret/espace et sans accents."""
    out = {value, value.replace("-", " "), value.replace(" ", "-")}
    out |= {_strip_accents(v) for v in list(out)}
    out.discard(value)
    return {v for v in out if len(v) >= 3 and not _is_stop(v)}


def _line_detections(line: str, max_birth_year: int) -> list[Detection]:
    found: list[Detection] = []
    for m in CIVILITY_REGEX.finditer(line):
        g1, g2 = m.group(1), m.group(2)
        if _is_stop(g1):
            continue
        end = m.end(1)
        if g2 and (g1.isupper() or g2.isupper()) and not _is_stop(g2):
            end = m.end(2)
        found.append(Detection("nom après civilité", line[m.start(1):end]))
    for regex, label in ((NOM_PRENOM_REGEX, "NOM Prénom"), (PRENOM_NOM_REGEX, "Prénom NOM")):
        for m in regex.finditer(line):
            if not _is_stop(m.group(1), m.group(2)):
                found.append(Detection(label, m.group(0)))
    for m in INE_REGEX.finditer(line):
        found.append(Detection("numéro INE", m.group(0)))
    for m in BIRTH_TEXT_REGEX.finditer(line):
        found.append(Detection("date de naissance", m.group(1)))
    near_birth = bool(BIRTH_CONTEXT_REGEX.search(line))
    for m in DATE_NUM_REGEX.finditer(line):
        if near_birth or int(m.group(3)) <= max_birth_year:
            found.append(Detection("date de naissance", m.group(0)))
    return found


def detect_generic_personal_data(
    raw_text: str,
    roster: list[StudentRecord],
    teachers: list[StudentRecord],
    settings: AppSettings,
) -> list[Detection]:
    """Détecte les données personnelles probables d'une page, hors correspondances exactes des listes.

    Une date numérique est considérée comme date de naissance si la ligne évoque la naissance,
    ou si son année est antérieure d'au moins 5 ans à l'année en cours.
    """
    max_year = date.today().year - 5
    results: dict[str, Detection] = {}
    for line in raw_text.splitlines():
        for det in _line_detections(line, max_year):
            results.setdefault(det.text.lower(), det)
    # Variantes d'écriture des noms des listes (Jean-Pierre / Jean Pierre, accents)
    people = [(p, settings.keep_first_name) for p in roster] + [
        (p, settings.keep_teacher_first_name) for p in teachers
    ]
    for person, keep_first in people:
        values = [person.last_name] + ([] if keep_first else [person.first_name])
        for value in values:
            for variant in _name_variants(value.strip()):
                if re.search(rf"(?<![\w]){re.escape(variant)}(?![\w])", raw_text, re.IGNORECASE):
                    results.setdefault(variant.lower(), Detection("variante d'un nom de liste", variant))
    return list(results.values())
