import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import pytest
from werkzeug.security import generate_password_hash
from app import create_app
from models import db, User, Course, Quiz, Question, Enrollment, Attempt
from quiz import corriger


@pytest.fixture
def app():
    app = create_app({'TESTING': True, 'WTF_CSRF_ENABLED': False,
                      'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'})
    with app.app_context():
        db.drop_all(); db.create_all()
        for nom, email, role in [('Ali', 'ali@test.dz', 'student'),
                                 ('Prof', 'prof@test.dz', 'teacher'),
                                 ('Admin', 'admin@test.dz', 'admin')]:
            db.session.add(User(nom=nom, email=email, role=role, password_hash=generate_password_hash('1234')))
        db.session.commit()
        c = Course(titre='IA', description='Cours IA', teacher_id=2)
        db.session.add(c); db.session.commit()
        q = Quiz(titre='Quiz 1', course_id=c.id)
        q.questions = [Question(enonce=f'Q{i}', bonne_reponse='a') for i in range(4)]
        db.session.add(q); db.session.commit()
    return app


def login(client, email, pwd='1234'):
    return client.post('/login', data={'email': email, 'password': pwd})


def test_register(app):
    c = app.test_client()
    r = c.post('/register', data={'nom': 'Neo', 'email': 'neo@test.dz', 'password': 'x', 'role': 'student'})
    assert r.status_code == 302
    with app.app_context():
        u = User.query.filter_by(email='neo@test.dz').first()
        assert u and u.password_hash != 'x'


def test_register_admin_refused(app):
    r = app.test_client().post('/register', data={'nom': 'H', 'email': 'h@t.dz', 'password': 'x', 'role': 'admin'})
    assert r.status_code == 400


def test_login_ok_and_ko(app):
    c = app.test_client()
    assert login(c, 'ali@test.dz').status_code == 302
    assert 'Identifiants incorrects' in login(app.test_client(), 'ali@test.dz', 'faux').get_data(as_text=True)


def test_student_cannot_create_course(app):
    c = app.test_client(); login(c, 'ali@test.dz')
    assert c.get('/courses/new').status_code == 403
    assert c.get('/admin').status_code == 403


def test_teacher_can_create_course(app):
    c = app.test_client(); login(c, 'prof@test.dz')
    assert c.post('/courses/new', data={'titre': 'NLP', 'description': 'd'}).status_code == 302
    with app.app_context():
        assert Course.query.filter_by(titre='NLP').count() == 1


def test_enroll_no_duplicate(app):
    c = app.test_client(); login(c, 'ali@test.dz')
    c.post('/courses/1/enroll'); c.post('/courses/1/enroll')
    with app.app_context():
        assert Enrollment.query.count() == 1


def test_correction_quiz(app):
    with app.app_context():
        quiz = db.session.get(Quiz, 1)
        ids = [q.id for q in quiz.questions]
        rep = {f'q{ids[0]}': 'a', f'q{ids[1]}': 'a', f'q{ids[2]}': 'a', f'q{ids[3]}': 'b'}
        assert corriger(quiz, rep) == 15.0


def test_quiz_flow_and_progress(app):
    s = app.test_client(); login(s, 'ali@test.dz')
    assert s.get('/quiz/1').status_code == 403          # pas inscrit
    s.post('/courses/1/enroll')
    assert s.get('/quiz/1').status_code == 200
    with app.app_context():
        ids = [q.id for q in db.session.get(Quiz, 1).questions]
    s.post('/quiz/1', data={f'q{i}': 'a' for i in ids})
    with app.app_context():
        assert Attempt.query.one().score == 20.0
    t = app.test_client(); login(t, 'prof@test.dz')
    assert '20.0' in t.get('/courses/1/progress').get_data(as_text=True)


def test_forum(app):
    s = app.test_client(); login(s, 'ali@test.dz')
    assert s.get('/courses/1/forum').status_code == 403
    s.post('/courses/1/enroll')
    s.post('/courses/1/forum', data={'contenu': 'Bonjour le cours'})
    assert 'Bonjour le cours' in s.get('/courses/1/forum').get_data(as_text=True)


def test_admin_delete_user(app):
    a = app.test_client(); login(a, 'admin@test.dz')
    assert a.get('/admin').status_code == 200
    a.post('/admin/users/1/delete')
    with app.app_context():
        assert db.session.get(User, 1) is None
