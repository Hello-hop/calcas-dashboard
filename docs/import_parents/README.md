# 📥 Importation des contacts parents (Annuel)

**Contexte** : Cette procédure est utilisée une fois par an pour importer la liste des inscriptions des parents (formaté depuis le fichier LibreOffice de l'école).

## 🛠 Procédure

1. Récupérer le fichier `.odt` de l'école.
2. Convertir le fichier en JSON en respectant la structure définie dans [**schema.json**](./schema.json).
3. Exécuter la commande Django :
   ```bash
   python manage.py import_parents --file path/to/file.json
   ```

## 📋 Spécification des données

Le fichier doit impérativement respecter le format JSON suivant :

* **`enfants`** : (Array) Une liste d'objets représentant chaque enfant. Chaque objet contient uniquement son `prenom` et son `nom`.
* **`mere`** : (Object) Les informations de la mère.
    * `prenom` : (String)
    * `nom` : (String)
    * `tel` : (String)
    * `email` : (String)
    * `adresse` : (String)
* **`pere`** : (Object) Les informations du père.
    * `prenom` : (String)
    * `nom` : (String)
    * `tel` : (String)
    * `email` : (String)
    * `adresse` : (String, optionnel)

## 🧪 Tester le fichier

Avant de lancer l'import en production, vérifiez votre fichier avec les tests unitaires :

`python manage.py test tests.test_import_parents` (qui utilise la fixture `import_parents_sample.json`).
