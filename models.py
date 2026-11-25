import os
from datetime import datetime
from sqlalchemy import event
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(10), nullable=False)  # student / teacher / admin


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    teacher = db.relationship('User', backref=db.backref('courses_enseignes', cascade='all, delete'))
    enrollments = db.relationship('Enrollment', backref='course', cascade='all, delete')
    resources = db.relationship('Resource', backref='course', cascade='all, delete')
    quizzes = db.relationship('Quiz', backref='course', cascade='all, delete')
    posts = db.relationship('Post', backref='course', cascade='all, delete')
    files = db.relationship('StoredFile', backref='course', cascade='all, delete')
    exercises = db.relationship('Exercise', backref='course', cascade='all, delete')


class Enrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    date_inscription = db.Column(db.DateTime, default=datetime.utcnow)
    student = db.relationship('User')
    __table_args__ = (db.UniqueConstraint('student_id', 'course_id'),)


class Resource(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(120), nullable=False)
    type = db.Column(db.String(20))  # pdf / video / lien
    url = db.Column(db.String(300))
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    file_id = db.Column(db.Integer, db.ForeignKey('stored_file.id'))  # fichier téléversé (sinon : lien dans url)
    file = db.relationship('StoredFile', foreign_keys=[file_id])


class Quiz(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(120), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    questions = db.relationship('Question', backref='quiz', cascade='all, delete')
    attempts = db.relationship('Attempt', backref='quiz', cascade='all, delete')


class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    enonce = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(200))
    option_b = db.Column(db.String(200))
    option_c = db.Column(db.String(200))
    option_d = db.Column(db.String(200))
    bonne_reponse = db.Column(db.String(1), nullable=False)  # a/b/c/d
    quiz_id = db.Column(db.Integer, db.ForeignKey('quiz.id'), nullable=False)


class Attempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    score = db.Column(db.Float, nullable=False)
    date_passage = db.Column(db.DateTime, default=datetime.utcnow)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quiz.id'), nullable=False)


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    contenu = db.Column(db.Text, nullable=False)
    date_post = db.Column(db.DateTime, default=datetime.utcnow)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    author = db.relationship('User')


class StoredFile(db.Model):
    """Fichier téléversé (n'importe quelle extension). Le contenu est sur disque, sous un nom aléatoire."""
    id = db.Column(db.Integer, primary_key=True)
    original_name = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(64), unique=True, nullable=False)
    size = db.Column(db.Integer, default=0)
    mimetype = db.Column(db.String(120))
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # renseigné => fichier privé (rendu d'un étudiant)
    date_upload = db.Column(db.DateTime, default=datetime.now)


@event.listens_for(StoredFile, 'after_delete')
def _remove_file_from_disk(mapper, connection, target):
    """Supprime aussi le fichier sur disque quand sa ligne est supprimée."""
    try:
        from flask import current_app
        os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], target.stored_name))
    except (OSError, RuntimeError):
        pass


class Exercise(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(120), nullable=False)
    consigne = db.Column(db.Text)
    date_limite = db.Column(db.DateTime)  # facultative
    date_creation = db.Column(db.DateTime, default=datetime.now)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    file_id = db.Column(db.Integer, db.ForeignKey('stored_file.id'))  # sujet (facultatif)
    file = db.relationship('StoredFile', foreign_keys=[file_id])
    submissions = db.relationship('Submission', backref='exercise', cascade='all, delete')


class Submission(db.Model):
    """Travail rendu par un étudiant pour un exercice (un seul rendu par étudiant, remplaçable avant la note)."""
    id = db.Column(db.Integer, primary_key=True)
    exercise_id = db.Column(db.Integer, db.ForeignKey('exercise.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    commentaire = db.Column(db.Text)
    file_id = db.Column(db.Integer, db.ForeignKey('stored_file.id'))
    date_depot = db.Column(db.DateTime, default=datetime.now)
    note = db.Column(db.Float)  # sur 20, vide tant que non noté
    feedback = db.Column(db.Text)
    date_note = db.Column(db.DateTime)
    student = db.relationship('User')
    file = db.relationship('StoredFile', foreign_keys=[file_id])
    __table_args__ = (db.UniqueConstraint('exercise_id', 'student_id'),)
