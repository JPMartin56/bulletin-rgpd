# 🏗️ Architecture Technique — `bulletin-rgpd` (`v3.12.1`)

## 1. Vue d'ensemble modulaire
`bulletin-rgpd` sépare strictement le moteur de traitement PDF (`core/`), la configuration persistante (`config.py`), l'interface graphique PyQt6 (`ui/`) et la suite de tests automatisés (`tests/`).

```text
bulletin-rgpd/
├── main.py                      # Point d'entrée PyQt6, thème global et hook d'erreurs
├── config.py                    # Constantes (APP_VERSION, ISSUES_URL, RELEASES_URL) & AppSettings JSON
├── core/
│   ├── pdf_anonymizer.py        # Moteur RGPD PyMuPDF (5 passes, double motif, dédoublonnage, export)
│   ├── cli.py                   # Mode ligne de commande (sans PyQt6) : python main.py --pdf ...
│   ├── generic_detector.py      # Détection heuristique optionnelle (civilités, NOM Prénom, INE, naissance)
│   ├── privacy.py               # Mode discret : masquage des noms de fichiers et de personnes à l'écran
│   ├── roster.py                # Analyseurs CSV/TXT tolérants (élèves & enseignants, UTF-8 / Latin-1)
│   ├── sys_logger.py            # Journalisation rotative dans ~/.local/state/bulletin-rgpd.log
│   └── update_checker.py        # Vérification asynchrone des mises à jour GitHub (releases & tags)
├── ui/
│   ├── main_window.py           # Fenêtre principale 4 volets connectés (StepTabBar) & thème dynamique
│   ├── drop_zone.py             # Zones de dépôt glisser-déposer PDF et CSV/TXT avec état vert ✅
│   ├── template_editor.py       # Éditeur graphique interactif de masques visuels (rectangles, cercles)
│   ├── execution_audit_dialog.py# Pipeline d'exécution Étape 3 et bilan d'audit HTML intégré
│   ├── exploitation_panel.py    # Étape 4 : aperçu, copie texte/image/PDF page par page et intégral
│   ├── settings_dialog.py       # Dialogue Préférences (4 thèmes, 5 accents, police, mots-clés)
│   ├── dialogs.py               # Boîtes de dialogue À propos (compteur LOC) et Guide rapide HTML
│   ├── coffee_easter_egg.py     # Clin d'œil collègues (sélecteur 3 mini-jeux) & signalement bug
│   ├── mini_games_extra.py      # Mini-jeux vectoriels Pong Salle des Profs & Casse-Briques RGPD
│   ├── theme.py                 # Palettes des 5 thèmes, accent adaptatif, feuilles de style, application en direct
│   ├── tooltips.py              # Formateur unifié d'infobulles blanches (compatible KDE/X11)
│   ├── audit_viewer.py          # Visionneuse de rapport d'audit détaillé
│   ├── log_dialog.py            # Console de consultation et purge du journal système
│   ├── missing_files_dialog.py  # Assistant de contrôle avant exécution
│   └── icon.py                  # Génération vectorielle de l'icône applicative et coches
└── tests/
    └── test_anonymizer.py       # Suite de tests unitaires pytest (caviardage, double motif, CSV)
```

---

## 2. Pipeline d'anonymisation (`core/pdf_anonymizer.py`)
Lors de l'exécution à l'Étape 3, le document traverse 5 passes séquentielles (ordre réel du code) :
1. **Dédoublonnage des pages identiques** : empreinte `SHA-256` du texte normalisé de chaque page.
2. **Dédoublonnage par élève** (`deduplicate_by_student`) : conservation du premier bulletin de chaque élève identifié.
3. **Caviardage des noms** des élèves et des collègues (`add_redact_annot` + `apply_redactions`, motif `[ANONYMISÉ RGPD]`).
4. **Purge des images** (photos, logos) si `remove_all_images`.
5. **Caviardage des coordonnées et de l'établissement** (téléphones, courriels, adresses, mots-clés), puis des zones dessinées à l'Étape 2 (motif `[ZONE MASQUÉE]`). Si `detect_generic_names` est activé, la détection générique (`core/generic_detector.py`) ajoute noms hors listes, INE, dates de naissance et variantes de noms ; chaque élément est listé dans `AuditReport.generic_detections`.

Avant l'écriture, le document est purgé de ses métadonnées (Info, XMP), signets, pièces jointes, annotations et liens.
Après l'écriture, **un contrôle final** (`verify_output_pdf`) relit le PDF produit et signale tout reste de nom de famille, téléphone ou courriel ; les résultats figurent dans `AuditReport.residual_findings`. Les pages « image seule » (scans sans couche texte) sont signalées dans `AuditReport.image_only_pages`.

---

## 3. Chaîne d'intégration continue & Releases (`.github/workflows/build-releases.yml`)
Chaque poussée d'un tag `v*` déclenche automatiquement sur GitHub Actions :
- L'exécution complète de la suite `pytest -v`,
- La compilation d'un binaire autonome **Linux (`x86_64`)** sous Ubuntu,
- La compilation d'un exécutable portable **Windows (`x86_64 .exe`)** sous Windows Server,
- La publication automatique de la **GitHub Release** avec les notes extraites de `CHANGELOG.md`.
