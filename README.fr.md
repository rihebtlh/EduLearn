# Résumé du rapport TP PFEL — EduLearn

**Module :** PFEL — M2 IAA
**Étudiante :** TALHI Hadjira Riheb | DERKAOUI Narimene — USTO-MB

**Objet :** conception et développement d'une plateforme d'eLearning (Flask + SQLAlchemy/SQLite + Bootstrap 5, tests avec pytest) qui gère les cours, les échanges enseignants-étudiants et le suivi des apprentissages.

🇬🇧 [English version](README.md)

## Analyse et conception

| Élément | Contenu |
| --- | --- |
| **Acteurs** | Étudiant, Enseignant, Administrateur, Système (correction des quiz et calcul de progression) |
| **Besoins fonctionnels** | 11 besoins (BF1 à BF11) : comptes, cours, ressources, inscription, quiz auto-corrigés, forum, suivi de progression, administration |
| **Besoins non fonctionnels** | Sécurité (hash, rôles, CSRF), performance (< 2 s pour 100 utilisateurs), ergonomie responsive, fiabilité (clés étrangères), maintenabilité (MVC, blueprints), portabilité |
| **UML** | Diagrammes de cas d'utilisation, de classes (8 classes), de séquence (passage d'un quiz) et d'activité (inscription à un cours) |
| **Modèle relationnel** | 8 tables : USER, COURSE, ENROLLMENT, RESOURCE, QUIZ, QUESTION, ATTEMPT, POST |

## Développement

- **Architecture MVC :** modèles SQLAlchemy, templates Jinja2 séparés par rôle, routes Flask en blueprints (`auth`, `courses`, `quiz`, `forum`, `admin`, `i18n`).
- **Authentification :** mots de passe hachés (Werkzeug), décorateur `role_required` qui renvoie une erreur 403 aux rôles non autorisés, redirection vers le tableau de bord selon le rôle.
- **Cours :** création par l'enseignant, inscription de l'étudiant avec contrainte d'unicité, suivi de progression (nombre de quiz et moyenne par étudiant).
- **Quiz :** la fonction `corriger()` calcule la note sur 20 et la stocke dans `Attempt`.
- **Forum :** messages liés à un cours et à un auteur, accessibles aux étudiants et aux enseignants.
- **Interfaces par rôle :** trois interfaces distinctes (étudiant, enseignant, admin), protégées côté serveur et adaptées côté affichage. Le premier admin est créé par script (`create_admin.py`).
- **Application factory :** `create_app()` permet d'utiliser une base de test séparée.
- **Langues :** français, anglais et arabe (affichage de droite à gauche), à choisir dans la barre de navigation. Tous les textes de l'interface sont dans `i18n.py` et les templates appellent `t('clé')`.
- **Mode sombre :** bouton dans la barre de navigation ; le choix est mémorisé, et le réglage du système est utilisé par défaut.
- **Utilisation hors ligne :** Bootstrap et les polices sont servis depuis `static/`. Exécuter `download_assets.bat` une fois, avec internet, pour les télécharger.

## Lancer le projet

```bash
# 1. Installer les dépendances
pip install -r requirements.txt

# 2. (Facultatif) Créer le compte administrateur, une seule fois
python create_admin.py

# 3. Démarrer l'application
python app.py
```

Ouvrir ensuite <http://127.0.0.1:5000>. Les étudiants et les enseignants créent eux-mêmes leur compte depuis la page d'inscription.

- **Compte administrateur :** la page d'inscription ne peut pas créer d'admin, c'est donc `create_admin.py` qui crée le premier (`admin@edulearn.dz` / `admin123`). Il n'est nécessaire que pour utiliser l'interface d'administration, et l'exécuter deux fois est sans danger.
- **Fichiers hors ligne :** Bootstrap et les polices sont déjà inclus dans `static/`. Si ces dossiers sont vides, exécuter `download_assets.bat` une fois avec internet.
- **Tests :** lancer `pytest` depuis la racine du projet.

## Tests et validation

7 tests planifiés (T1 à T7) : inscription, mauvais mot de passe, accès interdit (403), doublon d'inscription, correction de quiz (3/4 donne 15/20), forum, moyenne côté enseignant. La suite pytest contient actuellement 10 tests, tous réussis, dont : connexion OK, connexion KO, accès 403, correction du quiz.

## Conclusion

EduLearn remplit les six objectifs du TP. Pistes d'amélioration : téléversement de fichiers, notifications email, tableaux de bord graphiques, recommandation de cours par IA.

## Points à vérifier dans le rapport

- **Tests T1, T4, T6, T7 :** vérifier que chacun a bien une fonction pytest correspondante, car ils figurent dans le plan.
- **Clé secrète :** `SECRET_KEY` est en dur, à remplacer en production.
- **Compte admin par défaut :** `create_admin.py` crée `admin@edulearn.dz` / `admin123` ; à changer en dehors d'une démonstration.
