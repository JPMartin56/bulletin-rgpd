# 🛡️ bulletin-rgpd (`v3.11.0`)

**Studio graphique multiplateforme (Linux & Windows) d'anonymisation irréversible de bulletins scolaires PDF avant exploitation par Intelligence Artificielle ou partage pédagogique.**

Conçu pour les enseignants et équipes pédagogiques (notamment pour la préparation des conseils de classe), `bulletin-rgpd` garantit une conformité **RGPD** stricte : toutes les données personnelles détectées (élèves, enseignants, établissement, adresses, téléphones, courriels, photos d'identité, logos et zones masquées à la souris) sont **physiquement détruites** dans la structure interne du PDF (`PyMuPDF apply_redactions`), sans aucun texte caché sous les bandeaux.

---

## ✨ Fonctionnalités clés (`v3.11.0`)

- **Parcours guidé en 4 volets connectés (`1 ➔ 2 ➔ 3 ➔ 4`)** avec validation visuelle automatique en vert (`✅`) :
  1. **📂 Étape 1 · Données** : import par glisser-déposer du PDF multi-pages, de la liste des élèves, des collègues et des coordonnées de l'établissement (mémorisés automatiquement entre deux sessions).
  2. **⚙️ Étape 2 · Réglages** : options RGPD fines (conservation ou masquage des prénoms, dédoublonnage SHA-256 ou par élève, suppression des photos/logos, adresses/contacts), **éditeur visuel sur aperçu** avec motif dédié (`[ZONE MASQUÉE]`) et **récapitulatif en direct**. Option expérimentale **« Détection générique »** (désactivée par défaut) : masque aussi les noms hors listes (`M./Mme X`, `NOM Prénom`), les numéros INE, les dates de naissance et les variantes d'écriture des noms.
  3. **🛡️ Étape 3 · Traitement** : pipeline d'anonymisation irréversible en 5 passes avec barre de progression, journal technique et **bilan complet de complétude** (effectif traité, doublons retirés, élèves manquants), **contrôle final** (relecture du PDF produit : reste de nom, téléphone, e-mail, métadonnée ou pièce jointe, et pages scannées sans texte) et détail des éléments masqués par la détection générique.
  4. **🚀 Étape 4 · Exploitation** : aperçu des pages anonymisées et copie en un clic (**page par page** : texte brut, image HD 2×, PDF mono-page ; ou **document intégral** : texte brut structuré prêt à coller dans une IA, fichier PDF complet).
- **Sécurité & Ergonomie (`v3.11.0`)** : verrouillage strict du parcours (impossibilité de dépasser l'Étape 1 sans PDF source ou d'ouvrir l'Étape 4 avant génération de `*_RGPD.pdf`), vérification automatique des mises à jour GitHub au démarrage et au survol de la capsule de version, et **3 mini-jeux d'arcade** dans *« ☕ Faire un don »* (*Mission RGPD de Noël*, *Pong Salle des Profs*, *Casse-Briques RGPD*).
- **Personnalisation & Ergonomie** : 4 thèmes visuels (*Clair*, *Ardoise Douce*, *Contraste Élevé*, *Sombre*), 5 couleurs d'accentuation, taille de police ajustable (`11–22 px`), infobulles illustrées et aide rapide HTML intégrée. **Mode discret** (Paramètres, ou `Ctrl+Maj+D`) : masque les noms de fichiers et d'élèves à l'écran, pour captures d'écran et projection.
- **100 % local & portable** : aucune donnée de bulletin ne quitte le poste (seule la vérification de mise à jour interroge GitHub) ; binaires autonomes **Windows (`.exe`)** et **Linux** compilés automatiquement via GitHub Actions.

---

## 🚀 Installation & Lancement rapide

### Depuis les Releases (recommandé pour les collègues)
Téléchargez directement l'exécutable correspondant à votre système depuis l'onglet **[Releases](https://github.com/JPMartin56/bulletin-rgpd/releases)** :
- **Windows** : `bulletin-rgpd-vX.Y.Z-windows.exe` (double-clic direct, sans installation Python).
- **Linux** : `bulletin-rgpd-vX.Y.Z-linux-x86_64` (`chmod +x` puis lancement).

### Depuis les sources (développement)
```bash
git clone https://github.com/JPMartin56/bulletin-rgpd
cd bulletin-rgpd
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt   # (développement : requirements-dev.txt)
python main.py
```

### En ligne de commande (sans interface)
```bash
python main.py --pdf bulletins.pdf --eleves eleves.csv --collegues profs.csv --masquer-prenoms --generique --audit-json audit.json
```
Produit `bulletins_RGPD.pdf`. Le bilan JSON ne contient aucun nom. Codes de retour : `0` terminé sans réserve, `1` erreur, `2` terminé mais points à vérifier. Toutes les options : `python main.py --help`.

---

## 📂 Architecture & Documentation complète
- [`docs/CAHIER_DES_CHARGES.md`](docs/CAHIER_DES_CHARGES.md) — Cahier des charges fonctionnel et exigences RGPD (`v3.11.0`).
- [`ARCHITECTURE.md`](ARCHITECTURE.md) — Architecture logicielle modulaire (`core/`, `ui/`, `tests/`).
- [`docs/GUIDE_ENSEIGNANTS.md`](docs/GUIDE_ENSEIGNANTS.md) — Guide pratique pas-à-pas pour la salle des profs.
- [`CHANGELOG.md`](CHANGELOG.md) — Historique détaillé des versions.

---

## 👥 Auteurs & Licence
- **Jean-Philippe MARTIN** *(Conception & Direction)* & **Gemini — alias « Jarvis »** *(Google)*
- Distribué sous licence **GNU GPL v3**.
