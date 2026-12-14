# Documentation utilisateur et technique — `bulletin-rgpd` v1.4.0

## 1. Guide d'utilisation
1. **Sélectionner le PDF source** : Cliquez sur *Parcourir PDF...* pour charger le fichier regroupant les bulletins de la classe. Le chemin de sortie (`*_RGPD.pdf`) est proposé automatiquement.
2. **Configurer les règles RGPD** :
   * Cochez ou décochez *Conserver le prénom de l'élève* selon le niveau d'anonymisation souhaité.
   * Vérifiez la liste des mots-clés permettant d'identifier l'en-tête de l'établissement (ex. : `Collège`, `Lycée`, `Académie`, `Rue`, etc.).
3. **Renseigner la liste officielle de la classe** :
   * Collez directement les élèves au format `NOM Prénom` (un par ligne) ou cliquez sur *Importer CSV...*.
4. **Lancer le traitement** :
   * Cliquez sur *Anonymiser le PDF et vérifier la classe*.
   * Consultez le rapport d'audit en bas de fenêtre pour vérifier le nombre de doublons retirés, d'images purgées, de zones caviardées et l'éventuelle liste d'élèves manquants.

## 2. Garanties techniques RGPD
* Contrairement à un simple rectangle noir dessiné par-dessus le texte, `bulletin-rgpd` utilise l'API `apply_redactions()` de PyMuPDF qui détruit les opérateurs texte et les glyphes dans le flux interne du PDF.
* Les métadonnées du document (auteur, titre, créateur) sont effacées (`set_metadata({})`) et le fichier est réécrit proprement avec ramasse-miettes (`garbage=4`).
