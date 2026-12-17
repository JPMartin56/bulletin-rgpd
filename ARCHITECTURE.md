# 🏗️ Architecture Technique — `bulletin-rgpd` (`v3.9.9`)

## 1. Vue d'ensemble modulaire
`bulletin-rgpd` sépare strictement le moteur de traitement PDF (`core/`), la configuration persistante (`config.py`), l'interface graphique PyQt6 (`ui/`) et la suite de tests automatisés (`tests/`).

```text
bulletin-rgpd/
├── main.py                      # Point d'entrée PyQt6, thème global et hook d'erreurs
├── config.py                    # Constantes (APP_VERSION, ISSUES_URL, RELEASES_URL) & AppSettings JSON
├── core/
│   ├── pdf_anonymizer.py        # Moteur RGPD PyMuPDF (5 passes, double motif, dédoublonnage, export)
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
Lors de l'exécution à l'Étape 3, chaque document PDF traverse 5 passes séquentielles :
1. **Dédoublonnage des pages** : calcul de l'empreinte `SHA-256` du texte normalisé de chaque page pour écarter les doublons stricts, complété par le filtrage par identité d'élève (`deduplicate_by_student`).
2. **Purge des images** (`remove_all_images`) : suppression physique de tous les objets images intégrés (`page.delete_image(xref)`).
3. **Application des masques visuels** : application des zones normalisées tracées à l'Étape 2 sur chaque page avec le motif dédié `zone_redaction_label` (`[ZONE MASQUÉE]`).
4. **Caviardage textuel RGPD** : détection et masquage via `page.add_redact_annot` + `page.apply_redactions` avec `redaction_label` (`[ANONYMISÉ RGPD]`) :
   - Noms et prénoms (optionnels) des élèves et des enseignants,
   - Lignes exactes et mots-clés de l'établissement (`school_lines`, `school_keywords`),
   - Coordonnées personnelles (téléphones, courriels, adresses postales).
5. **Contrôle de complétude & Export** : génération de l'`AuditReport` (effectif attendu, élèves trouvés, élèves manquants, doublons retirés) et écriture du PDF nettoyé (`garbage=4, deflate=True`).

---

## 3. Chaîne d'intégration continue & Releases (`.github/workflows/release.yml`)
Chaque poussée d'un tag `v*` déclenche automatiquement sur GitHub Actions :
- L'exécution complète de la suite `pytest -v`,
- La compilation d'un binaire autonome **Linux (`x86_64`)** sous Ubuntu,
- La compilation d'un exécutable portable **Windows (`x86_64 .exe`)** sous Windows Server,
- La publication automatique de la **GitHub Release** avec les notes extraites de `CHANGELOG.md`.
