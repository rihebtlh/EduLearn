"""Exercices : l'enseignant publie un sujet, les étudiants rendent un fichier, l'enseignant note."""
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, abort, flash
from flask_login import current_user
from auth import role_required
from courses import own_course_or_403, is_enrolled
from files import save_upload
from i18n import t
from models import db, Exercise, Submission

exercises_bp = Blueprint('exercises', __name__)


def parse_deadline(value):
    """Lit la valeur d'un champ <input type="datetime-local"> (ex. 2026-12-01T23:59)."""
    try:
        return datetime.strptime((value or '').strip(), '%Y-%m-%dT%H:%M')
    except ValueError:
        return None


def exercise_or_403(exercise_id):
    exercise = db.get_or_404(Exercise, exercise_id)
    if current_user.role == 'teacher' and exercise.course.teacher_id != current_user.id:
        abort(403)
    if current_user.role == 'student' and not is_enrolled(exercise.course_id):
        abort(403)
    return exercise


def is_closed(exercise):
    return exercise.date_limite is not None and datetime.now() > exercise.date_limite


@exercises_bp.route('/courses/<int:course_id>/exercises/new', methods=['GET', 'POST'])
@role_required('teacher')
def create_exercise(course_id):
    course = own_course_or_403(course_id)
    if request.method == 'POST':
        exercise = Exercise(titre=request.form['titre'].strip(),
                            consigne=request.form.get('consigne', '').strip(),
                            date_limite=parse_deadline(request.form.get('date_limite')),
                            course_id=course.id)
        exercise.file = save_upload(request.files.get('fichier'), course.id)
        db.session.add(exercise)
        db.session.commit()
        flash(t('flash_exercise_created'))
        return redirect(url_for('exercises.view_exercise', exercise_id=exercise.id))
    return render_template('teacher/exercise_form.html', course=course)


@exercises_bp.route('/exercises/<int:exercise_id>')
@role_required('student', 'teacher')
def view_exercise(exercise_id):
    exercise = exercise_or_403(exercise_id)
    mine, submissions, missing = None, [], []
    if current_user.role == 'student':
        mine = Submission.query.filter_by(exercise_id=exercise.id, student_id=current_user.id).first()
    else:
        submissions = (Submission.query.filter_by(exercise_id=exercise.id)
                       .order_by(Submission.date_depot.desc()).all())
        done = {s.student_id for s in submissions}
        missing = [e.student for e in exercise.course.enrollments if e.student_id not in done]
    return render_template('exercise.html', exercise=exercise, closed=is_closed(exercise),
                           mine=mine, submissions=submissions, missing=missing)


@exercises_bp.route('/exercises/<int:exercise_id>/submit', methods=['POST'])
@role_required('student')
def submit(exercise_id):
    exercise = exercise_or_403(exercise_id)
    back = redirect(url_for('exercises.view_exercise', exercise_id=exercise.id))
    if is_closed(exercise):
        flash(t('flash_deadline_passed'))
        return back
    submission = Submission.query.filter_by(exercise_id=exercise.id, student_id=current_user.id).first()
    if submission is not None and submission.note is not None:
        flash(t('flash_already_graded'))
        return back
    upload = request.files.get('fichier')
    if submission is None and not (upload and upload.filename):
        flash(t('flash_file_required'))
        return back
    new_file = save_upload(upload, exercise.course_id, owner_id=current_user.id)
    if submission is None:
        submission = Submission(exercise_id=exercise.id, student_id=current_user.id)
        db.session.add(submission)
    if new_file is not None:
        old_file = submission.file
        submission.file = new_file
        if old_file is not None:
            db.session.delete(old_file)
    submission.commentaire = request.form.get('commentaire', '').strip()
    submission.date_depot = datetime.now()
    db.session.commit()
    flash(t('flash_submitted'))
    return back


@exercises_bp.route('/exercises/<int:exercise_id>/grade/<int:submission_id>', methods=['POST'])
@role_required('teacher')
def grade(exercise_id, submission_id):
    exercise = exercise_or_403(exercise_id)
    submission = db.get_or_404(Submission, submission_id)
    if submission.exercise_id != exercise.id:
        abort(404)
    try:
        note = float(request.form.get('note', '').replace(',', '.'))
    except ValueError:
        note = None
    if note is None or not 0 <= note <= 20:
        flash(t('flash_bad_grade'))
    else:
        submission.note = round(note, 2)
        submission.feedback = request.form.get('feedback', '').strip()
        submission.date_note = datetime.now()
        db.session.commit()
        flash(t('flash_graded'))
    return redirect(url_for('exercises.view_exercise', exercise_id=exercise.id) + f'#sub-{submission.id}')


@exercises_bp.route('/exercises/<int:exercise_id>/delete', methods=['POST'])
@role_required('teacher')
def delete_exercise(exercise_id):
    exercise = exercise_or_403(exercise_id)
    course_id = exercise.course_id
    for submission in exercise.submissions:
        if submission.file is not None:
            db.session.delete(submission.file)
    if exercise.file is not None:
        db.session.delete(exercise.file)
    db.session.delete(exercise)
    db.session.commit()
    return redirect(url_for('courses.view_course', course_id=course_id))
