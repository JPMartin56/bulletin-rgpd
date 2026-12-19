# 📋 Cahier des Charges — `bulletin-rgpd` (`v3.12.0`)

## 1. Contexte et Objectif
Les enseignants utilisent de plus en plus d'assistants d'Intelligence Artificielle pour synthétiser les appréciations trimestrielles en vue des conseils de classe. Or, les bulletins scolaires PDF contiennent des données à caractère personnel protégées par le **RGPD** (noms, prénoms, adresses postales, téléphones, courriels, photographies d'identité, coordonnées de l'établissement et noms des professeurs).

L'objectif de **`bulletin-rgpd`** est de fournir un outil graphique **100 % local, intuitif et irréversible** permettant à tout enseignant de produire en quelques secondes un fichier `*_RGPD.pdf` et son texte brut structuré totalement exempts de données nominatives.

---

## 2. Exigences Fonctionnelles

### EF-01 · Parcours guidé en 4 volets connectés
L'interface principale organise le travail en 4 étapes séquentielles avec indicateurs d'état visuels (orange en cours, vert `✅` validé) :
1. **Étape 1 · Données** : sélection/glisser-déposer du PDF source, auto-complétion du chemin de sortie `*_RGPD.pdf`, import CSV/TXT ou collage des listes (**élèves**, **collègues**, **établissement**) avec sauvegarde persistante.
2. **Étape 2 · Réglages** : configuration granulaire des règles RGPD, éditeur graphique de masques visuels sur aperçu PDF et panneau de récapitulatif en direct avant exécution.
3. **Étape 3 · Traitement** : exécution du pipeline de caviardage irréversible, journal d'audit en temps réel et rapport HTML de complétude par élève.
4. **Étape 4 · Exploitation** : navigation page par page, ouverture dans le lecteur système, copie presse-papiers (texte brut page/intégral, image HD, PDF mono-page ou intégral) et export unitaire.

### EF-02 · Double motif de caviardage & Masquage visuel
- **Motif textuel général** (par défaut `[ANONYMISÉ RGPD]`) appliqué aux noms, adresses, contacts et mots-clés établissement.
- **Motif dédié aux zones visuelles** (par défaut `[ZONE MASQUÉE]`) appliqué aux rectangles, ellipses et tracés libres dessinés manuellement par l'utilisateur sur l'aperçu (toutes pages).

### EF-03 · Dédoublonnage & Contrôle de complétude
- Détection et suppression des **pages strictement identiques** (empreinte cryptographique `SHA-256`).
- Détection et suppression des **bulletins en double d'un même élève** (conservation du premier bulletin).
- Comparaison automatique entre l'effectif attendu (liste CSV/TXT) et les bulletins effectivement traités (signalement immédiat des élèves manquants).

### EF-04 · Ergonomie, Accessibilité & Portabilité
- 4 thèmes visuels, 5 couleurs d'accentuation et taille de police dynamique (`11–22 px`).
- Configuration externalisée (`~/.config/bulletin-rgpd/settings.json` et constantes centralisées dans `config.py`).
- Distribution en binaires autonomes **Windows (`.exe`)** et **Linux** sans dépendance externe.

---

## 3. Exigences Non-Fonctionnelles & Sécurité RGPD
- **Destruction physique irréversible** : utilisation exclusive de `page.add_redact_annot(...)` suivie de `page.apply_redactions(...)` sous PyMuPDF afin de supprimer définitivement les glyphes et bitmaps sous-jacents.
- **Aucune donnée de bulletin ne quitte le poste** : ni fichier, ni statistique, ni télémétrie. Seule la vérification de mise à jour interroge l'API publique GitHub (aucune donnée utilisateur transmise). Cette vérification est désactivable (Paramètres › Apparence, option `check_updates`).
- **Maintenabilité** : découpage strict entre moteur métier (`core/`), interface graphique (`ui/`) et tests automatisés (`tests/` via `pytest`).
