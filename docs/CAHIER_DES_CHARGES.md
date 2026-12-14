# Cahier des charges — `bulletin-rgpd`

## 1. Contexte et besoin
Les exports PDF de bulletins scolaires contiennent des données à caractère personnel directement identifiantes (nom, prénom, adresse, photographie) ainsi que l'identité de l'établissement. Avant tout partage analytique, pédagogique ou statistique hors environnement sécurisé, le document doit être rendu strictement anonyme au sens du RGPD.

## 2. Exigences fonctionnelles
* **EF-01 (Caviardage réel)** : Les textes caviardés doivent être supprimés du flux PDF (aucun copier-coller ni extraction de texte résiduel possible).
* **EF-02 (Granularité identité)** : Possibilité de masquer uniquement le nom de famille en conservant le prénom, ou de masquer les deux.
* **EF-03 (Établissement & adresses)** : Suppression de l'adresse de l'élève ainsi que du nom et des coordonnées de l'établissement.
* **EF-04 (Purge des médias)** : Suppression complète des objets images embarqués (photo d'identité, logos).
* **EF-05 (Qualité — Doublons)** : Suppression automatique des bulletins présents en double exemplaire.
* **EF-06 (Qualité — Exhaustivité)** : Vérification par rapport à la liste officielle de la classe (CSV ou texte collé) avec alerte explicite sur les élèves manquants.

## 3. Exigences non fonctionnelles
* **ENF-01 (Multiplateforme)** : Compatibilité native Linux (openSUSE Tumbleweed / KDE Plasma) et Windows 10/11.
* **ENF-02 (Portabilité)** : Fonctionnement sans installation ni privilèges administrateur sous Windows (`--onefile`), configuration stockée localement à côté de l'exécutable.
* **ENF-03 (Qualité logicielle)** : Code modulaire (< 1 200 lignes par fichier), documenté (≥ 8 % de commentaires/docstrings) et conforme aux contrôles AST de `Git & Backup Manager`.
