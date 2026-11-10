from datetime import datetime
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
