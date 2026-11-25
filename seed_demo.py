"""Remplit la base avec des données de démonstration (enseignants, étudiants, cours,
ressources, quiz, inscriptions, résultats, messages de forum).

Usage :  python seed_demo.py
Tous les comptes de démo ont le mot de passe : demo1234
Le script ne fait rien si les données de démo existent déjà.
"""
# pylint: disable=line-too-long
import random
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
import os
import uuid
from flask import current_app
from app import create_app
from models import (db, User, Course, Enrollment, Resource, Quiz, Question, Attempt, Post,
                    Exercise, Submission, StoredFile)

PASSWORD = 'demo1234'

TEACHERS = [
    ('Karim Benali', 'karim.benali@demo.dz'),
    ('Samira Haddad', 'samira.haddad@demo.dz'),
    ('Yacine Merabet', 'yacine.merabet@demo.dz'),
]
STUDENTS = [
    ('Amina Boukhalfa', 'amina.boukhalfa@demo.dz'),
    ('Mohamed Cherif', 'mohamed.cherif@demo.dz'),
    ('Lina Hamidi', 'lina.hamidi@demo.dz'),
    ('Sofiane Kaci', 'sofiane.kaci@demo.dz'),
    ('Nour Belkacem', 'nour.belkacem@demo.dz'),
    ('Rania Meziane', 'rania.meziane@demo.dz'),
    ('Walid Taleb', 'walid.taleb@demo.dz'),
    ('Imane Saadi', 'imane.saadi@demo.dz'),
]

# (titre, description, index enseignant, ressources, quiz)
# ressource = (titre, type, url) ; quiz = (titre, [(énoncé, [a, b, c, d], bonne réponse)])
COURSES = [
    ('Introduction à Python',
     "Les bases du langage Python : variables, fonctions, listes, dictionnaires, boucles et conditions.",
     0,
     [('Tutoriel officiel Python', 'lien', 'https://docs.python.org/fr/3/tutorial/'),
      ('Fiche mémo Python', 'pdf', 'https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf'),
      ('Vidéos : Python pour débutants', 'video', 'https://www.youtube.com/results?search_query=python+tutoriel+debutant')],
     [('Quiz 1 — Les bases', [
         ('Quel mot-clé définit une fonction en Python ?', ['func', 'def', 'function', 'lambda'], 'b'),
         ('Quel est le type de [1, 2, 3] ?', ['tuple', 'dict', 'list', 'set'], 'c'),
         ('Que renvoie len("EduLearn") ?', ['7', '8', '9', '6'], 'b'),
         ('Quelle structure associe des clés à des valeurs ?', ['list', 'dict', 'tuple', 'range'], 'b')]),
      ('Quiz 2 — Boucles et conditions', [
         ('Quelle boucle parcourt une séquence ?', ['for', 'if', 'def', 'import'], 'a'),
         ('Que produit range(3) ?', ['1, 2, 3', '0, 1, 2', '0, 1, 2, 3', '3'], 'b'),
         ("Quel opérateur teste l'égalité ?", ['=', '==', '===', '!='], 'b'),
         ('Que fait le mot-clé break ?', ["Saute l'itération", 'Quitte la boucle', 'Relance la boucle', 'Ferme le programme'], 'b')])]),
    ('Développement web avec Flask',
     "Créer une application web : routes, templates Jinja2, formulaires, authentification et base de données.",
     0,
     [('Documentation Flask', 'lien', 'https://flask.palletsprojects.com/'),
      ('Documentation Bootstrap 5', 'lien', 'https://getbootstrap.com/docs/5.3/')],
     [('Quiz — Les bases de Flask', [
         ("Quel objet représente l'application ?", ['Flask', 'Blueprint', 'Request', 'Session'], 'a'),
         ('Quel décorateur définit une route ?', ['@app.route', '@app.view', '@route.app', '@url'], 'a'),
         ('Quel moteur de templates utilise Flask ?', ['Django', 'Jinja2', 'Mako', 'Twig'], 'b'),
         ('Quelle méthode HTTP envoie un formulaire ?', ['GET', 'POST', 'HEAD', 'TRACE'], 'b')])]),
    ('Bases de données SQL',
     "Modéliser et interroger une base relationnelle : tables, clés, requêtes SELECT, jointures.",
     1,
     [('Exercices SQL interactifs', 'lien', 'https://sqlbolt.com/'),
      ('Documentation SQLite', 'lien', 'https://www.sqlite.org/docs.html')],
     [('Quiz — Requêtes SQL', [
         ('Quelle commande lit des données ?', ['INSERT', 'SELECT', 'UPDATE', 'DELETE'], 'b'),
         ('Quelle clause filtre les lignes ?', ['WHERE', 'ORDER BY', 'GROUP BY', 'LIMIT'], 'a'),
         ('Quelle clé identifie une ligne de façon unique ?', ['Étrangère', 'Primaire', 'Secondaire', 'Externe'], 'b'),
         ('À quoi sert un JOIN ?', ['Trier', 'Combiner des tables', 'Supprimer', 'Créer un index'], 'b')])]),
    ('Apprentissage automatique',
     "Introduction au machine learning : apprentissage supervisé, évaluation des modèles et premiers algorithmes.",
     1,
     [('Guide utilisateur scikit-learn', 'lien', 'https://scikit-learn.org/stable/user_guide.html')],
     [('Quiz — Notions de base', [
         ("L'apprentissage supervisé utilise des données…", ['Sans étiquettes', 'Étiquetées', 'Aléatoires', 'Uniquement des images'], 'b'),
         ('Le sur-apprentissage, c\'est quand le modèle…', ['Est trop simple', 'Mémorise les données et généralise mal', 'Est trop lent', "N'a pas de données"], 'b'),
         ('Quelle métrique sert à la classification ?', ['Accuracy', 'RMSE', 'R²', 'MAE'], 'a'),
         ("L'algorithme k-means est…", ['Supervisé', 'Non supervisé', 'Par renforcement', 'Une régression'], 'b')])]),
    ('Statistiques pour la data science',
     "Statistiques descriptives, probabilités et notions essentielles pour analyser des données.",
     2,
     [('Cours de statistiques (Khan Academy)', 'lien', 'https://fr.khanacademy.org/math/statistics-probability')],
     [('Quiz — Statistiques descriptives', [
         ('Quelle est la moyenne de 2, 4 et 6 ?', ['3', '4', '5', '6'], 'b'),
         ('Quelle mesure indique la dispersion ?', ['Médiane', 'Écart-type', 'Mode', 'Moyenne'], 'b'),
         ('La médiane est…', ['La valeur la plus fréquente', 'La valeur centrale après tri', 'La somme', 'Le maximum'], 'b'),
         ('Une probabilité est comprise entre…', ['-1 et 1', '0 et 1', '0 et 100', '1 et 10'], 'b')])]),
    ('UML et conception logicielle',
     "Analyser un besoin et le modéliser : cas d'utilisation, diagrammes de classes, de séquence et d'activité.",
     2,
     [('Site officiel UML', 'lien', 'https://www.uml.org/')],
     [('Quiz — Diagrammes UML', [
         ('Quel diagramme montre les acteurs et leurs fonctions ?', ['Classes', "Cas d'utilisation", 'Séquence', 'Activité'], 'b'),
         ('Le diagramme de séquence représente…', ['La structure', 'Les échanges de messages dans le temps', 'La base de données', 'Le déploiement'], 'b'),
         ('Un diagramme de classes montre…', ['Les classes et leurs relations', "L'horloge", 'Les acteurs', 'La mémoire'], 'a'),
         ('Un acteur est…', ["Une entité externe qui interagit avec le système", 'Une table', 'Une fonction', 'Une variable'], 'a')])]),
]

STUDENT_POSTS = [
    "Bonjour, quelqu'un a-t-il compris le dernier chapitre ?",
    "Merci pour les ressources, elles sont très utiles !",
    "Pouvez-vous préciser la question 3 du quiz ?",
    "Est-ce que le quiz compte pour la note finale ?",
    "J'ai un doute sur la différence entre les deux dernières notions.",
    "Super cours, vivement la suite !",
]
TEACHER_POSTS = [
    "Bonjour à tous, n'hésitez pas à poser vos questions ici.",
    "Un nouveau quiz est disponible, bon courage !",
    "Les ressources ont été mises à jour, pensez à les consulter.",
]

EXERCISES = [  # (titre du cours, titre de l'exercice, consigne, jours avant/après aujourd'hui pour la date limite)
    ('Introduction à Python', 'TP 1 — Manipuler des listes', "Écrivez un programme qui trie une liste de notes et affiche la moyenne.", 5),
    ('Introduction à Python', 'TP 0 — Premier script', "Écrivez un script qui affiche votre nom. (Exercice déjà terminé.)", -3),
    ('Développement web avec Flask', 'Mini-projet — Page de connexion', "Réalisez une page de connexion avec Flask et envoyez le code en archive.", 9),
    ('Bases de données SQL', 'TD — Requêtes de jointure', "Répondez aux 5 questions du sujet et rendez un fichier avec vos requêtes.", 7),
    ('UML et conception logicielle', "Diagramme de cas d'utilisation", "Modélisez les acteurs et les cas d'utilisation d'une bibliothèque.", 12),
]


def make_demo_file(course_id, name, text, owner_id=None):
    """Crée un petit fichier de démonstration sur disque et son enregistrement."""
    folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(folder, exist_ok=True)
    stored = uuid.uuid4().hex
    path = os.path.join(folder, stored)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    record = StoredFile(original_name=name, stored_name=stored, size=os.path.getsize(path),
                        mimetype='text/plain', course_id=course_id, owner_id=owner_id)
    db.session.add(record)
    return record


def seed_exercises():
    """Ajoute des exercices (avec sujets et rendus notés) aux cours de démonstration."""
    now = datetime.now()
    random.seed(11)
    created = 0
    for course_title, title, text, days in EXERCISES:
        course = Course.query.filter_by(titre=course_title).first()
        if course is None:
            continue
        ex = Exercise(titre=title, consigne=text, date_limite=now + timedelta(days=days), course_id=course.id,
                      date_creation=now - timedelta(days=10))
        ex.file = make_demo_file(course.id, 'sujet.txt', f'{title}\n\n{text}\n')
        db.session.add(ex)
        db.session.flush()
        created += 1
        for enrollment in course.enrollments:
            if random.random() < 0.6:
                sub = Submission(exercise_id=ex.id, student_id=enrollment.student_id,
                                 commentaire=random.choice(['', 'Voici mon travail.', 'Merci pour le sujet !']),
                                 date_depot=now - timedelta(days=random.randint(0, 4), hours=random.randint(0, 12)))
                sub.file = make_demo_file(course.id, f'rendu_{enrollment.student.nom.split()[0].lower()}.txt',
                                          'Travail de démonstration.\n', owner_id=enrollment.student_id)
                if random.random() < 0.6:
                    sub.note = random.choice([9, 11.5, 13, 14.5, 16, 17.5])
                    sub.feedback = random.choice(['Bon travail.', 'À approfondir.', 'Très bien, continuez !'])
                    sub.date_note = now
                db.session.add(sub)
    db.session.commit()
    print(f'{created} exercices de démonstration créés (avec sujets et rendus).')


def main():
    app = create_app()
    with app.app_context():
        if User.query.filter_by(email=TEACHERS[0][1]).first():
            if Exercise.query.count() == 0:
                print('Les données de démo existent déjà : ajout des exercices seulement.')
                seed_exercises()
            else:
                print('Les données de démo existent déjà : rien à faire.')
            return
        random.seed(7)
        now = datetime.utcnow()
        pwd = generate_password_hash(PASSWORD)

        teachers = [User(nom=n, email=e, role='teacher', password_hash=pwd) for n, e in TEACHERS]
        students = [User(nom=n, email=e, role='student', password_hash=pwd) for n, e in STUDENTS]
        db.session.add_all(teachers + students)
        db.session.commit()

        courses = []
        for titre, desc, ti, resources, quizzes in COURSES:
            c = Course(titre=titre, description=desc, teacher_id=teachers[ti].id,
                       date_creation=now - timedelta(days=random.randint(20, 60)))
            for rt, rtype, url in resources:
                c.resources.append(Resource(titre=rt, type=rtype, url=url))
            for qt, questions in quizzes:
                quiz = Quiz(titre=qt)
                for enonce, opts, good in questions:
                    quiz.questions.append(Question(enonce=enonce, bonne_reponse=good,
                                                   option_a=opts[0], option_b=opts[1],
                                                   option_c=opts[2], option_d=opts[3]))
                c.quizzes.append(quiz)
            db.session.add(c)
            courses.append(c)
        db.session.commit()

        # inscriptions, résultats et messages
        n_att = n_posts = 0
        for s in students:
            for c in random.sample(courses, random.randint(2, 4)):
                db.session.add(Enrollment(student_id=s.id, course_id=c.id,
                                          date_inscription=now - timedelta(days=random.randint(5, 30))))
                for quiz in c.quizzes:
                    if random.random() < 0.75:
                        n_q = len(quiz.questions)
                        good = random.choices(range(n_q + 1), weights=[1, 2, 4, 6, 5][:n_q + 1])[0]
                        db.session.add(Attempt(score=round(20 * good / n_q, 2), student_id=s.id, quiz_id=quiz.id,
                                               date_passage=now - timedelta(days=random.randint(0, 25),
                                                                            hours=random.randint(0, 20))))
                        n_att += 1
                if random.random() < 0.45:
                    db.session.add(Post(contenu=random.choice(STUDENT_POSTS), author_id=s.id, course_id=c.id,
                                        date_post=now - timedelta(days=random.randint(0, 14),
                                                                  hours=random.randint(0, 20))))
                    n_posts += 1
        for c in courses:
            db.session.add(Post(contenu=random.choice(TEACHER_POSTS), author_id=c.teacher_id, course_id=c.id,
                                date_post=now - timedelta(days=random.randint(0, 10), hours=random.randint(0, 20))))
            n_posts += 1
        db.session.commit()

        print(f'Données de démo créées : {len(teachers)} enseignants, {len(students)} étudiants, '
              f'{len(courses)} cours, {n_att} résultats de quiz, {n_posts} messages.')
        seed_exercises()
        print(f'Exemples de comptes (mot de passe : {PASSWORD}) :')
        print(f'  Étudiant   : {STUDENTS[0][1]}')
        print(f'  Enseignant : {TEACHERS[0][1]}')


if __name__ == '__main__':
    main()
