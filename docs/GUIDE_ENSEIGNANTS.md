# 👩‍🏫 Guide Pratique Enseignants — `bulletin-rgpd` (`v3.9.6`)

Ce guide résume en **4 étapes simples** comment anonymiser les bulletins de votre classe avant de les utiliser avec une Intelligence Artificielle (préparation de conseil de classe, synthèse des appréciations) ou de les partager.

---

## 📂 Étape 1 · Rassembler les données de la classe
1. **Glissez-déposez le fichier PDF** contenant tous les bulletins de la classe dans le cadre **1**. Le nom du fichier de sortie (`*_RGPD.pdf`) est créé automatiquement.
2. **Importez la liste des élèves** (cadre **2**) par glisser-déposer d'un fichier CSV/TXT (`NOM Prénom`) ou par copier-coller.
3. **Importez la liste des collègues** (cadre **3**) et les **coordonnées de l'établissement** (cadre **4** : nom du lycée/collège, adresse, téléphone, e-mail).
   > 💡 *Astuce : ces trois listes sont mémorisées automatiquement d'une session à l'autre.*

---

## ⚙️ Étape 2 · Ajuster les réglages & zones de masquage
1. **Cochez vos préférences RGPD** :
   - *Conserver le prénom des élèves* : très pratique pour que l'IA distingue chaque élève (« Léa progresse en mathématiques... ») tout en supprimant son nom de famille.
   - *Supprimer les doublons d'un même élève* : évite qu'un élève ayant 2 bulletins soit compté deux fois.
   - *Supprimer toutes les images* : efface les photos d'identité et logos.
2. **Masquage visuel sur aperçu (optionnel)** : cliquez sur **🎯 Prétraiter & Définir les zones sur aperçu** pour dessiner à la souris un rectangle noir sur un en-tête, un tampon ou une signature. Ce masque sera appliqué sur toutes les pages avec le motif `[ZONE MASQUÉE]`.

---

## 🛡️ Étape 3 · Lancer l'anonymisation & vérifier le bilan
1. Cliquez sur **⚡ Lancer l'anonymisation RGPD complète**.
2. En quelques secondes, le **bilan de complétude** s'affiche :
   - Vérifiez que le nombre d'élèves traités correspond bien à l'effectif de votre classe et qu'aucun élève n'est signalé manquant.
   - Les données personnelles sont **physiquement détruites** dans le PDF (impossible de sélectionner ou copier du texte sous les bandeaux noirs).

---

## 🚀 Étape 4 · Exploiter les bulletins (Conseil de classe & IA)
1. **Pour tout envoyer d'un coup à une IA** : cliquez sur **📋 Copier tout le texte intégral**, puis collez (`Ctrl+V`) directement dans votre assistant IA avec votre consigne (*« Rédige une synthèse globale de la classe et repère les élèves en difficulté ou méritants »*).
2. **Pour un élève précis** : naviguez avec **◀ Page préc.** / **Page suiv. ▶** et copiez au choix le **texte de la page**, l'**image HD** ou le **PDF d'une seule page**.
