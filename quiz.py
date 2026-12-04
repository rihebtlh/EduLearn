from flask import Blueprint, render_template, request, redirect, url_for, abort, flash
from flask_login import current_user
from auth import role_required
from courses import own_course_or_403, is_enrolled
from i18n import t
from models import db, Quiz, Question, Attempt

quiz_bp = Blueprint('quiz', __name__)


def corriger(quiz, reponses):
    """Note sur 20 = 20 * (bonnes réponses / nombre de questions)."""
    if not quiz.questions:
        return 0.0
    bonnes = sum(1 for q in quiz.questions if reponses.get(f'q{q.id}') == q.bonne_reponse)
    return round(20 * bonnes / len(quiz.questions), 2)


def own_quiz_or_403(quiz_id):
    """Retourne le quiz s'il appartient à un cours de l'enseignant connecté, sinon 403."""
    quiz = db.get_or_404(Quiz, quiz_id)
    if quiz.course.teacher_id != current_user.id:
        abort(403)
    return quiz


@quiz_bp.route('/courses/<int:course_id>/quiz/new', methods=['GET', 'POST'])
@role_required('teacher')
def create_quiz(course_id):
    course = own_course_or_403(course_id)
    if request.method == 'POST':
        quiz = Quiz(titre=request.form['titre'], course_id=course.id)
        for i in range(1, 6):
            enonce = request.form.get(f'enonce{i}', '').strip()
            bonne = request.form.get(f'bonne{i}', '')
            if enonce and bonne in ('a', 'b', 'c', 'd'):
                quiz.questions.append(Question(
                    enonce=enonce, bonne_reponse=bonne,
                    option_a=request.form.get(f'a{i}'), option_b=request.form.get(f'b{i}'),
                    option_c=request.form.get(f'c{i}'), option_d=request.form.get(f'd{i}')))
        db.session.add(quiz)
        db.session.commit()
        return redirect(url_for('courses.view_course', course_id=course.id))
    return render_template('teacher/quiz_form.html', course=course)


@quiz_bp.route('/quiz/<int:quiz_id>/edit', methods=['GET', 'POST'])
@role_required('teacher')
def edit_quiz(quiz_id):
    quiz = own_quiz_or_403(quiz_id)
    if request.method == 'POST':
        quiz.titre = request.form['titre'].strip()
        for q in list(quiz.questions):              # on remplace toutes les questions
            db.session.delete(q)
        for i in range(1, 21):
            enonce = request.form.get(f'enonce{i}', '').strip()
            bonne = request.form.get(f'bonne{i}', '')
            if enonce and bonne in ('a', 'b', 'c', 'd'):
                db.session.add(Question(
                    enonce=enonce, bonne_reponse=bonne, quiz_id=quiz.id,
                    option_a=request.form.get(f'a{i}'), option_b=request.form.get(f'b{i}'),
                    option_c=request.form.get(f'c{i}'), option_d=request.form.get(f'd{i}')))
        db.session.commit()
        flash(t('flash_quiz_edited'))
        return redirect(url_for('courses.view_course', course_id=quiz.course_id))
    return render_template('teacher/quiz_edit.html', quiz=quiz)


@quiz_bp.route('/quiz/<int:quiz_id>/delete', methods=['POST'])
@role_required('teacher')
def delete_quiz(quiz_id):
    quiz = own_quiz_or_403(quiz_id)
    course_id = quiz.course_id
    db.session.delete(quiz)
    db.session.commit()
    flash(t('flash_quiz_deleted'))
    return redirect(url_for('courses.view_course', course_id=course_id))


@quiz_bp.route('/quiz/<int:quiz_id>', methods=['GET', 'POST'])
@role_required('student')
def passer_quiz(quiz_id):
    quiz = db.get_or_404(Quiz, quiz_id)
    if not is_enrolled(quiz.course_id):
        abort(403)
    if request.method == 'POST':
        score = corriger(quiz, request.form)
        db.session.add(Attempt(score=score, student_id=current_user.id, quiz_id=quiz.id))
        db.session.commit()
        return render_template('student/result.html', quiz=quiz, score=score)
    return render_template('student/quiz.html', quiz=quiz)