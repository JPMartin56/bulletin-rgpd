# `bulletin-rgpd` (v2.9.1)

Application desktop multiplateforme (**Linux** & **Windows portable**) permettant d'anonymiser conformément au **RGPD** des fichiers PDF multi-pages de bulletins scolaires et de vérifier l'intégralité d'une classe.

## Fonctionnalités clés
* **Caviardage irréversible** : suppression réelle des caractères sous-jacents dans le flux PDF (nom de famille, prénom en option, adresse de l'élève, nom et adresse de l'établissement).
* **Suppression définitive des images** : retrait physique de la photo de l'élève et du logo de l'établissement.
* **Déduplication automatique** : détection et suppression des pages de bulletins en double.
* **Contrôle de complétude de classe** : comparaison avec une liste officielle (import CSV ou copier-coller) pour signaler immédiatement tout élève absent du PDF.
* **Mode portable Windows** : exécutable autonome `.exe` sans installation ni droits administrateur.

## Installation et lancement (Linux / Développement)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Compilation portable Windows
Exécuter `build_windows.bat` sur Windows pour générer `dist\bulletin-rgpd.exe`. Le fichier `config_user.json` est enregistré automatiquement à côté de l'exécutable.

## 📜 Historique des versions
Consultez le fichier [CHANGELOG.md](CHANGELOG.md) pour le détail complet des évolutions.
