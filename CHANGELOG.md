# Journal des modifications (CHANGELOG)

## [Non publié]

### Barre des étapes sans défilement
- Plus de boutons de défilement blancs : si la place manque, les titres s'abrègent avec « … ». Les boutons éventuels suivent le thème (survol à la couleur d'accent).

### Taille de police : flèches rétablies
- Les boutons ▲▼ du champ numérique (Préférences) avaient disparu avec les thèmes ; ils sont redessinés à la couleur du thème, avec survol à la couleur d'accent.

### Titres des étapes plus lisibles
- Les titres des onglets d'étape passent de 13 px à la taille de police des préférences + 1 px (16 px par défaut) et suivent ce réglage.

### Thèmes : fenêtres secondaires
- Aide, À propos, journal, visionneuses d'audit, éditeur de zones, bilan séparé, progression et boîte « fichiers manquants » suivent le thème et l'accent (fond, cartes, champs, boutons, étiquettes, schéma animé). Le HTML du guide rapide adapte ses couleurs au thème.
- Suppression de deux définitions de `HelpDialog` en double (code mort) dans `ui/dialogs.py`.
- Restent hors thème : mini-jeux et boîte « Signaler un bug ».

### Thèmes : zones de dépôt, pastilles, bilan et Étape 4
- Les zones de dépôt PDF/CSV, les pastilles d'icône, les tuiles et la barre de progression du bilan, le bilan HTML et le panneau d'exploitation suivent le thème et l'accent **en direct** (règles par nom d'objet dans `ui/theme.py`, plus de couleurs claires fixes).
- Blocs du bilan lisibles en mode Sombre.
- Reste à migrer : éditeur de zones, aide, journal, visionneuses et boîtes d'audit séparées.

### Thème conservé au redémarrage
- Le thème visuel et la couleur d'accentuation choisis dans Préférences étaient enregistrés mais jamais relus au démarrage : corrigé.

### Mode sombre cohérent dans la fenêtre principale
- Le volet des étapes, les cartes et les libellés suivent désormais le thème (fini le fond beige et les libellés illisibles en Sombre) ; le volet est réappliqué à chaque changement dans Préférences.

### Identité visuelle et thèmes
- Nouveau module `ui/theme.py` : une palette unique par thème, appliquée en direct depuis Préférences à la fenêtre principale, au dialogue Préférences, aux infobulles, aux menus et aux boîtes système (messages, saisie du mot de passe, fichiers).
- 5ᵉ thème **Papier Chaud (Sépia)**.
- Le texte des boutons principaux s'adapte à la couleur d'accentuation (blanc, ou foncé sur ambre et émeraude) pour rester lisible.
- Le bouton par défaut de chaque boîte prend la couleur d'accentuation.
- Barre des étapes : texte et couleurs calculés d'après le thème et l'accent (fini le blanc fixe sur l'ambre) ; l'accent utilisé comme couleur de texte (onglets des préférences) est assombri ou éclairci pour rester lisible.
- Limite connue : les fenêtres du bilan, de l'éditeur de zones, de l'aide et du journal gardent encore des couleurs claires fixes (prochain lot).

### PDF protégé : mot de passe demandé dans l'interface
- Un PDF protégé par mot de passe d'ouverture (export Pronote « Protégé ») ouvre désormais une boîte de saisie (3 essais, masquée, jamais enregistrée) avant le prétraitement et le traitement. Auparavant, seule la ligne de commande acceptait le mot de passe.

## [v3.12.1] - 2026-12-19

### Bilan d'audit plus lisible
- Le verdict **Contrôle final** s'affiche en tête du bilan (visible sans défilement).
- La détection générique est résumée par catégorie, avec 5 lignes de détail au plus.
- Texte d'attente corrigé avant le traitement.

### Outil de capture
- `tools/capture.py` : captures hors écran des Étapes 1 à 4 avec un PDF entièrement fictif et un HOME isolé (aucune donnée réelle, vos réglages ne sont pas touchés).

### Noms des listes toujours masqués
- Un nom présent dans vos listes (élèves, collègues) est désormais **toujours** caviardé, même s'il ressemble à un mot courant (« Fort », « Lemaître », « Enseignant »). La liste de mots courants ne s'applique plus qu'aux détections automatiques. Le contrôle final applique la même règle. Contrepartie : un tel nom est aussi masqué quand il apparaît comme simple mot dans le texte.

## [v3.12.0] - 2026-12-19

### Mode discret
- Nouvelle option **« Mode discret »** (Paramètres › Apparence, ou **Ctrl+Maj+D**) : masque les noms de fichiers (PDF, CSV), les chemins et les listes nominatives à l'écran, ainsi que les noms d'élèves dans les bilans d'audit, pour les captures d'écran et la projection. Les fichiers produits ne sont pas modifiés.
- Module `core/privacy.py` (sans Qt) et tests dédiés.

### Mises à jour désactivables
- Nouvelle case **« Vérifier les nouvelles versions sur GitHub au démarrage »** (Paramètres › Apparence, activée par défaut). Décochée, l'application n'effectue plus aucune connexion réseau.

### Mode ligne de commande
- `python main.py --pdf bulletins.pdf --eleves eleves.csv ...` : anonymisation sans interface (module `core/cli.py`, sans PyQt6), bilan `--audit-json` anonyme, codes de retour 0/1/2.

## [v3.11.0] - 2026-12-19

### Détection générique (option, désactivée par défaut)
- Nouvelle case **« Détection générique »** (Étape 2) : masque aussi les noms hors listes (`M./Mme X`, `NOM Prénom`, `Prénom NOM`), les numéros **INE**, les **dates de naissance** et les variantes d'écriture des noms des listes (tirets, accents).
- Chaque élément masqué est détaillé dans le bilan d'audit (page, catégorie, texte) pour repérer les faux positifs ; le contrôle final relit aussi ces motifs.
- Module `core/generic_detector.py` et tests dédiés.

### Fiabilité RGPD & nettoyage
- **Contrôle final** (`verify_output_pdf`) : le PDF produit est relu ; tout reste de nom de famille, téléphone, e-mail, métadonnée ou pièce jointe est signalé dans le bilan d'audit (sans jamais afficher la donnée).
- **Purge des extras PDF** : métadonnées Info/XMP, signets, pièces jointes, annotations et liens.
- **Détection des scans** : les pages sans couche texte (images seules) sont signalées.
- Nettoyage du dépôt (fichiers parasites, copies `docs/DOCUMENTATION_v*.md`), `requirements-dev.txt`, documentation alignée sur le code.

## [v3.10.1] - 2026-12-17

### Correctif binaire Windows & Linux (`--onefile`) & Stabilité
- Cycle de vie sécurisé des threads arrière-plan (`QThread` / `deleteLater` / `closeEvent`) et commentaires documentaires enrichis (`19/19 ✅` à l'audit statique).
- Embarquement automatique des compteurs `CODEBASE_LINES` et `CODEBASE_FILES` dans `config.py` avant compilation PyInstaller afin d'afficher le volume exact de code dans **À propos** même dans l'exécutable autonome Windows (`.exe`).

## [v3.9.9] - 2026-12-17

### Détection de mise à jour & Finitions visuelles
- **Badge de mise à jour mauve royal (`QFrame#VerCapsuleUpdate`, `#7c3aed`)** : détection automatique au démarrage et au survol de la capsule de version (`releases/latest` + `tags`), cliquable vers les Releases GitHub.
- **Harmonie du bandeau supérieur** : pilules arrondies symétriques **☕ Faire un don** (3 mini-jeux d'arcade vectoriels) et **🐞 Signaler un bug**.

## [v3.9.8] - 2026-12-17

### Correctif Détection Mise à Jour
- Construction propre de l'URL API GitHub via `urllib.parse.urlparse(RELEASES_URL)` et passage de la capsule de version au **mauve/violet royal (`⬆ vX.Y.Z dispo !`)** dès détection d'une nouvelle Release au démarrage ou au survol.

## [v3.9.7] - 2026-12-17

### Finition visuelle
- Harmonisation en pilule arrondie symétrique du bouton **☕ Faire un don** avec **🐞 Signaler un bug** dans le bandeau supérieur.

## [v3.9.6] - 2026-12-17

### Nouveautés, Sécurité du parcours & Finitions
- **Vérification automatique des mises à jour GitHub** au démarrage et au survol de la capsule de version (`VerCapsule`), qui passe au **vert émeraude cliquable** (`⬆ vX.Y.Z dispo !`) dès qu'une nouvelle Release est publiée.
- **Sélecteur de 3 mini-jeux d'arcade vectoriels** dans *« ☕ Faire un don »* (`ui/mini_games_extra.py` & `ui/coffee_easter_egg.py`) : *🎅 Mission RGPD de Noël*, *🏓 Pong Salle des Profs* et *🧱 Casse-Briques RGPD*, chacun avec son record enregistré.
- **Verrouillage strict de la navigation (`v3.9.4`)** : impossible de quitter l'Étape 1 sans PDF source valide, ni d'accéder à l'Étape 4 · Exploitation tant que `*_RGPD.pdf` n'existe pas sur le disque (avec dialogue animé à 3 cartes dédié).
- **Précision chirurgicale du moteur RGPD (`v3.9.2`–`v3.9.3`)** : suppression du mot générique `Établissement` des déclencheurs automatiques, protection des libellés administratifs se terminant par `:` et vérification de mot entier exact (`\b`).
- **Correctif verrou Windows (`v3.9.1`)** : libération immédiate du descripteur PyMuPDF dans `done()` à la fermeture de l'éditeur d'aperçu (`WinError 32` résolu).

## [v3.9.5] - 2026-12-17

### Notification de mise à jour
- **Détection automatique des nouvelles Releases GitHub** en arrière-plan (`core/update_checker.py`) : dès qu'une version plus récente est publiée, la capsule de version dans le bandeau supérieur passe automatiquement au **vert émeraude cliquable** (`⬆ vX.Y.Z dispo !`).

## [v3.9.4] - 2026-12-17

### Sécurité du parcours & Ergonomie
- **Verrouillage strict des étapes** : impossible de quitter l'Étape 1 sans PDF source valide, et impossible d'accéder à l'Étape 4 · Exploitation tant que le fichier `*_RGPD.pdf` n'existe pas sur le disque (avec dialogue animé à 3 cartes dédié).

## [v3.9.3] - 2026-12-17

### Précision du moteur RGPD
- Retrait du mot générique `Établissement` des déclencheurs automatiques et exclusion des libellés administratifs se terminant par `:` (ex. *« Durée de formation requise dans l’établissement de formation : »*).

## [v3.9.2] - 2026-12-17

### Précision du moteur RGPD
- **Suppression des faux positifs dans les appréciations** : les mots-clés établissement génériques (comme *« établissement »*) ne déclenchent plus le caviardage d'une phrase d'appréciation, et chaque correspondance est vérifiée sur **mot entier exact** (`\b`) avec exclusion des mots-outils français courts.

## [v3.9.1] - 2026-12-17

### Correctif Windows (`.exe`)
- Libération immédiate du verrou fichier PyMuPDF (`done()` / `close_doc()`) à la validation ou l'annulation de l'éditeur de zones visuelles (`WinError 32` résolu sous Windows).

## [v3.8.9] - 2026-12-16

### Qualité & Audit AST
- Correction du délimiteur dans `ui/dialogs.py`, nettoyage des imports et blocs `except` explicites (`100 %` conforme à l'audit statique).

## [v3.8.8] - 2026-12-16

### Finitions Mini-jeu & À propos
- Découpage strict (`setClipRect`) de la scène enneigée du mini-jeu de Noël (aucun débordement sous le cadre) et bouton *« 😏 On verra si j'ai le temps ! »*.

## [v3.8.3] - 2026-12-16

### Fenêtre À propos & Mises à jour
- **Compteur dynamique de lignes de code** (`📏 X lignes (Y fichiers)`) affiché en pilule technique dans la fenêtre **À propos**.
- **Bouton `🚀 Nouvelles versions`** relié à la constante portable `RELEASES_URL` (`config.py`) pour accéder directement aux dernières Releases Windows & Linux.

## [v3.8.2] - 2026-12-16

### Architecture & Portabilité
- **Constante centralisée `ISSUES_URL`** en tête de `config.py` pour le bouton **🐞 Signaler un bug** (100 % portable dans les exécutables Windows `.exe` et Linux sans dossier `.git`).
- **Rendu vectoriel `QPainter` pur** pour le mini-jeu **« 🎅 Mission RGPD de Noël »** (traîneau du Père Noël et icônes garantis sur tous les environnements Linux/Windows).

## [v3.8.0] - 2026-12-16

### Nouveautés & Clin d'œil aux collègues
- **Pilule `☕ Faire un don`** dans le bandeau supérieur : ouvre le message clin d'œil aux collègues accompagné du mini-jeu d'arcade vectoriel **« 🎅 Mission RGPD de Noël »** (traîneau du Père Noël, score et record sauvegardé).
- **Pilule `🐞 Signaler un bug`** : génère en un clic un diagnostic technique sans donnée personnelle et ouvre directement [`https://github.com`](https://github.com).

## [v3.7.2] - 2026-12-16

### Finitions Ergonomiques & UX
- **Infobulles blanches unifiées (`ui/tooltips.py`)** avec icône, titre en gras et bordure arrondie colorée sur l'ensemble des boutons, zones de dépôt, cases à cocher et onglets (compatible KDE/X11 sans cadre sombre).
- **Volet actif en relief (`+7 px`)** avec cadre coloré continu et passage automatique au vert `✅` dès validation de chaque étape.
- **Guide rapide HTML (`❓`)** enrichi avec titres soulignés, mots-clés en gras et présentation pédagogique des **4 étapes** pour les enseignants.
- **Étape 4 · Exploitation** : grille 2×2 / 1+2 équilibrée et largeur de fenêtre verrouillée quelle que soit la longueur du nom de fichier.

## [v3.6.8] - 2026-12-16

### Documentation & Ergonomie
- **Guide rapide (`❓`)** réécrit de façon claire et pédagogique pour les enseignants sur l'ensemble des **4 étapes** (Données, Réglages, Traitement, Exploitation).
- Boîte de dialogue **À propos** ajustée au plus près de son contenu (`SetFixedSize`).

## [v3.6.7] - 2026-12-16

### Finitions visuelles
- Hauteur minimale et espacement de l'encadré Auteurs dans la boîte de dialogue **À propos**.
- Vignette colorée modernisée dans **Paramètres généraux**.

## [v3.6.5] - 2026-12-16

### Finitions visuelles
- Infobulles forcées en thème clair lisible (`QToolTip` global) sous KDE/X11.
- Disposition en grille 2×2 / 1+2 des boutons de l'Étape 4 · Exploitation (aucun libellé tronqué).

## [v3.6.4] - 2026-12-16

### Nouveautés & Améliorations majeures
- **Parcours guidé en 4 volets connectés** avec flèches de progression `➔`, cadre coloré continu et passage automatique au **vert `✅`** dès validation de chaque étape :
  1. **Étape 1 · Données** : PDF source/sortie avec badge vert, mémorisation automatique des listes élèves/collègues/établissement et glisser-déposer dédié pour l'établissement.
  2. **Étape 2 · Réglages** : options RGPD, carte **6. Aperçu & Masquage visuel** avec **motif des zones visuelles dédié (`[ZONE MASQUÉE]`)** et carte **7. Récapitulatif en direct avant traitement**.
  3. **Étape 3 · Traitement** : pipeline et bilan HTML intégrés directement dans l'onglet.
  4. **Étape 4 · Exploitation** : copie page par page (texte brut, image HD, PDF mono-page) et document intégral (texte structuré pour IA et fichier PDF complet), sans élargissement de fenêtre sur les noms longs.
- **Préférences modernisées** : 4 thèmes visuels, 5 couleurs d'accentuation et accès direct à l'onglet **🔑 Mots-clés**.

## [v3.4.3] - 2026-12-16

### Corrections & CI
- Découplage des fonctions d'export PDF/texte dans `core/pdf_anonymizer.py` (tests `pytest` compatibles sans serveur graphique `libEGL`).
- Nettoyage AST (`18/18 Parfait` au Bilan de santé).

## [v3.4.1] - 2026-12-16

### Nouveautés & Améliorations UX
- **Parcours guidé en 4 étapes** avec onglets pilules dynamiques (passage au vert `✅` dès validation de chaque étape) :
  1. **Étape 1 · Données** : PDF source/sortie, élèves, collègues et glisser-déposer dédié pour les données établissement.
  2. **Étape 2 · Réglages** : règles RGPD, carte **6. Aperçu & Masquage visuel** avec **motif des zones visuelles dédié (`[ZONE MASQUÉE]`)** et carte **7. Récapitulatif en direct avant traitement**.
  3. **Étape 3 · Traitement** : panneau d'exécution et bilan HTML intégrés directement dans l'onglet.
  4. **Étape 4 · Exploitation** : copie page par page (texte brut, image HD, PDF mono-page) et document intégral (texte structuré pour IA et fichier PDF complet).
- **Stabilité** : protection contre la double fermeture du document PDF dans l'éditeur de zones visuelles.

Toutes les évolutions notables de **Bulletin RGPD** sont documentées dans ce fichier.

## [v2.9.1] — 2026-12-15

### ✨ Nouveautés & Améliorations
- **Éditeur visuel multi-formes** : dessin de **rectangles**, **cercles / ellipses**, **polygones libres**, **gomme vectorielle** (optimisée 20×) et **suppression individuelle au clic** ou **réinitialisation rapide (`🗑️`)**.
- **Persistance automatique des collègues** : sauvegarde et restauration automatique de la liste des enseignants dans `config_user.json`.
- **Dialogue d'exécution & audit unifié** : progression séquentielle en direct des 5 étapes (orange en cours → vert à 100 %) avec bilan HTML structuré et tuiles statistiques.
- **Dialogue pédagogique animé** : schéma de flux interactif (`PDF Source ➔ Moteur RGPD ➔ PDF Sortie`) en cas de fichier manquant.
- **Ergonomie Drag & Drop** : isolation stricte du survol en pointillés verts (`#16a34a`) et bouton d'effacement rapide (`✕`) sur les zones PDF et CSV.
- **Qualité & Packaging multi-plateforme** : suite de tests automatisés `pytest` sur les 5 étapes RGPD, lanceur bureau KDE Plasma (`install_desktop.sh`), compilation Linux autonome (`build_linux.sh`) et pipeline GitHub Actions (Windows `.exe` & Linux `x86_64`).

### 📋 Détail des correctifs & ajustements intégrés

* ✨ Ajout du **Journal système** (`core/sys_logger.py` + `ui/log_dialog.py`) avec `faulthandler`, capture des exceptions et indicateur cliquable en bas de fenêtre (`Journal : OK 🟢` / `Erreur détectée 🔴`).
* ✨ Ajout du **Journal système** (`core/sys_logger.py` + `ui/log_dialog.py`) avec `faulthandler`, capture des exceptions et indicateur cliquable en bas de fenêtre (`Journal : OK 🟢` / `Erreur détectée 🔴`).
* 🐛 Correction de l'erreur `xref not an image` lors de la suppression des images embarquées dans des Form XObjects (`core/pdf_anonymizer.py` v1.6.1).
* ✨ Ajout de l'**Éditeur visuel de gabarit sur page type** (`ui/template_editor.py` — `v2.0.0`) : ouvrez l'aperçu d'une page du PDF et tracez à la souris les rectangles rouges (en-tête établissement, adresse, photo...) qui seront automatiquement caviardés sur l'ensemble du document.
* ✨ Ajout de l'**Éditeur visuel de gabarit sur page type** (`ui/template_editor.py` — `v2.0.0`) : ouvrez l'aperçu d'une page du PDF et tracez à la souris les rectangles rouges (en-tête établissement, adresse, photo...) qui seront automatiquement caviardés sur l'ensemble du document.
* ✨ Refonte du workflow en **5 étapes séquentielles** (`v2.1.0`) : pages en double, doublons d'un même élève (2e/3e+), noms élèves & collègues, images, téléphones/emails/établissement.
* ✨ Réorganisation des sections (`2. Liste officielle des élèves`, `3. Liste des collègues`, `4. Données établissement`, `5. Règles & Prétraitement avant aperçu`, `6. Rapport + 👁️ Vérifier le PDF anonymisé`).
* ✨ Ajout d'une **zone dédiée de glisser-déposer CSV/TXT pour la liste des collègues** (`v2.2.0`) dans la section *3. Liste des collègues (enseignants)* avec compteur d'effectif chargé.
* 🐛 Correction de la zone de dépôt PDF qui repassait en gris lors du dépôt d'un CSV (`ui/drop_zone.py`), restauration de la visibilité du bouton Terracotta principal et stylisation des ascenseurs et cases à cocher (`v2.3.0`).
* ✨ Fenêtre principale compacte sans défilement vertical, déplacement des mots-clés dans **⚙️ Paramètres généraux** (avec bouton rapide **🔑 Mots-clés...**) et ouverture d'un dialogue moderne de **Rapport d'audit RGPD** (`ui/audit_report_dialog.py`).
* ✨ Ajout d'un **dialogue de progression en temps réel** (`ui/progress_dialog.py` — `v2.4.0`) affichant l'avancement (`0–100 %`) et la validation en direct des **5 étapes RGPD**.
* 🧹 Suppression des options redondantes dans **⚙️ Paramètres généraux**, ajout d'une coche blanche `✓` sur les cases à cocher et correction de l'affichage des `&` (`&&`).
* ✨ Fusion de la **progression en direct (5 étapes)** et du **Rapport d'audit RGPD** dans une fenêtre unifiée large et sans troncature (`ui/execution_audit_dialog.py` — `v2.5.0`).
* ✨ Restauration du champ **⬛ Motif de caviardage** (`[ANONYMISÉ RGPD]`) directement dans la carte *5. Règles d'anonymisation & Aperçu*.
* 🎨 Remplacement de l'indicateur du motif par un sous-libellé décalé (`↳ Motif de caviardage :`) et nettoyage de l'esperluette du titre de la carte 5 (`v2.5.3`).
* 🎨 Remplacement effectif du carré noir par une flèche décalée (`↳ Motif de caviardage :`) dans la carte 5 (`v2.5.4`).
* ✨ Remplacement de l'alerte brute « Fichiers requis » par un **dialogue interactif animé avec schéma de flux** (`ui/missing_files_dialog.py` — `v2.6.0`) mettant en évidence l'étape manquante et proposant la sélection directe du PDF.
* 🐛 Isolation stricte du survol Drag & Drop entre fichiers `.pdf` et `.csv`/`.txt` (`ui/drop_zone.py`, `ui/main_window.py` — `v2.6.1`) : le survol d'un CSV n'altère plus le cadre vert du PDF chargé.
* ✨ Ajout d'un bouton **✕** d'effacement rapide directement dans les zones de dépôt PDF et CSV (`ui/drop_zone.py`, `ui/main_window.py` — `v2.6.2`) pour réinitialiser ou remplacer facilement un fichier erroné.
* 🐛 Suppression de l'interception Drag & Drop au niveau de la fenêtre principale (`v2.6.3`) : chaque zone (`PdfDropZone`, `CsvDropZone` élèves et collègues) gère exclusivement ses propres extensions sans rebond de survol sous Wayland.
* 🐛 Gestion native du protocole **KDE Wayland** (`text/uri-list` sans URL avant le relâchement) et verrouillage visuel du cadre vert une fois un PDF ou CSV chargé (`v2.6.4`).
* 🎨 Passage du survol Drag & Drop en **pointillés verts accueillants** (`#16a34a` sur fond `#f0fdf4`) et suppression des handlers parents de `MainWindow` afin que seule la zone directement sous le curseur s'active (`v2.6.5`).
* ✨ Enrichissement de l'**Éditeur visuel sur page type** (`ui/template_editor.py` — `v2.7.0`) avec 5 outils complets : **▭ Rectangle**, **◯ Cercle / Ellipse**, **⬠ Polygone** (clics + double-clic / clic droit pour fermer), **🧽 Gomme** à taille réglable et **🖱️ Suppression individuelle d'une forme** au clic.
* ⚡ **Accélération 20× de l'outil Gomme** (`core/pdf_anonymizer.py` — `v2.8.0`) par regroupement en boîte englobante et tracé polyligne unique.
* 🎨 Progression **orange vif pendant l'exécution puis verte à 100 %** et **compte rendu HTML structuré** avec encadrés colorés et listes à puces lisibles (`ui/execution_audit_dialog.py`).
* 🎨 Exécution séquentielle distincte des **5 étapes** (`3 → 4 → 5`) avec surbrillance orange pastel sur l'étape active au fur et à mesure de l'avancement (`v2.8.1`).
* 💾 **Persistance automatique de la liste des collègues** (`teachers_lines` dans `config_user.json` — `v2.9.0`) : la liste des enseignants importée ou saisie manuellement est conservée d'une session à l'autre et mise à jour automatiquement lors de l'import, de l'effacement (**✕**) ou de la fermeture.
* 🗑️ Ajout d'un **bouton de réinitialisation rapide (`🗑️`)** à côté du compteur de formes dans la carte 5 (`ui/main_window.py` — `v2.9.1`) pour supprimer toutes les zones tracées en un clic (avec confirmation).

## [v2.5.0] — Édition Pure Daylight & Audit RGPD
- Interface claire ergonomique en 5 cartes numérotées avec info-bulles riches.
- Déduplication exacte (SHA-256) et par élève (suppression des 2e/3e+ bulletins).
- Caviardage irréversible PyMuPDF (`apply_redactions`) et purge physique des images embarquées.
- Visionneuse d'audit côte à côte (Original vs Anonymisé) et journal technique consultable.
