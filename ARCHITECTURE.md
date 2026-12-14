# Architecture technique — `bulletin-rgpd`

## Vue d'ensemble
`bulletin-rgpd` est structuré selon une séparation stricte entre la configuration portable, le moteur de traitement PDF et l'interface graphique PyQt6.

## Arborescence
* `main.py` : Point d'entrée léger initialisant `QApplication` et `MainWindow`.
* `config.py` : Définition de `APP_VERSION` (`v1.0.0`), gestion des chemins agnostiques (`pathlib.Path`, détection `sys.frozen` pour le mode portable Windows) et persistance JSON des préférences.
* `core/roster.py` : Parsing tolérant des listes d'élèves (CSV `;`, `,`, tabulation ou copier-coller brut) et normalisation Unicode sans accents.
* `core/pdf_anonymizer.py` :
  * Calcul d'empreinte SHA-256 par page pour éliminer les doublons.
  * Identification des zones sensibles (identité, adresses, établissement).
  * Suppression physique des images intégrées (`delete_image` / purge XObject).
  * Caviardage destructif via `add_redact_annot()` et `apply_redactions()` avec nettoyage des métadonnées et recompression (`garbage=4, deflate=True, clean=True`).
* `ui/main_window.py` : Interface PyQt6 complète permettant de paramétrer les règles, charger la liste de classe et consulter le rapport d'audit.
* `build_windows.bat` : Script autonome PyInstaller générant un exécutable portable sans droits administrateur.
