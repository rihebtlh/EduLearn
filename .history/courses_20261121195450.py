import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, abort, flash, current_app, send_from_directory
from werkzeug.utils import secure_filename
from flask_login import current_user
from auth import role_required
from i18n import t
from models import db, User, Course, Enrollment, Resource, Attempt, Quiz, Post

courses_bp = Blueprint('courses', __name__)

# Extensions autorisées pour les fichiers téléversés
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx', 'txt', 'zip',
                      'png', 'jpg', 'jpeg', 'mp4'}


def upload_dir():
    folder = os.path.join(current_app.instance_path, 'uploads')
    os.makedirs(folder, exist_ok=True)
    return folder

def save_upload(file):
    """Enregistre le fichier sous un nom unique ; retourne (nom_stocké, nom_original) ou None si refusé."""
    original = secure_filename(file.filename or '')
    ext = original.rsplit('.', 1)[-1].lower() if '.' in original else ''
    if not original or ext not in ALLOWED_EXTENSIONS:
        return None
    stored = f'{uuid.uuid4().hex}.{ext}'
    file.save(os.path.join(upload_dir(), stored))
    return stored, original


def own_course_or_403(course_id):
    """Retourne le cours s'il appartient à l'enseignant connecté, sinon 403."""
    course = db.get_or_404(Course, course_id)
    if course.teacher_id != current_user.id:
        abort(403)
    return course


def is_enrolled(course_id):
    return Enrollment.query.filter_by(student_id=current_user.id, course_id=course_id).first() is not None


# ---------- Tableaux de bord (un par rôle) ----------
@courses_bp.route('/student')
@role_required('student')
def dashboard_student():
    inscrits = Enrollment.query.filter_by(student_id=current_user.id).all()
    return render_template('student/dashboard.html', inscriptions=inscrits)


@courses_bp.route('/teacher')
@role_required('teacher')
def dashboard_teacher():
    return render_template('teacher/dashboard.html', courses=current_user.courses_enseignes)


@courses_bp.route('/admin')
@role_required('admin')
def dashboard_admin():
    return render_template('admin/dashboard.html', users=User.query.all(), courses=Course.query.all())


# ---------- Enseignant ----------
@courses_bp.route('/courses/new', methods=['GET', 'POST'])
@role_required('teacher')
def create_course():
    if request.method == 'POST':
        db.session.add(Course(titre=request.form['titre'], description=request.form['description'],
                              teacher_id=current_user.id))
        db.session.commit()
        return redirect(url_for('courses.dashboard_teacher'))
    return render_template('teacher/course_form.html')


@courses_bp.route('/courses/<int:course_id>/resources/new', methods=['GET', 'POST'])
@role_required('teacher')
def add_resource(course_id):
    course = own_course_or_403(course_id)
    if request.method == 'POST':
        db.session.add(Resource(titre=request.form['titre'], type=request.form['type'],
                                url=request.form['url'], course_id=course.id))
        db.session.commit()
        return redirect(url_for('courses.view_course', course_id=course.id))
    return render_template('teacher/resource_form.html', course=course)


@courses_bp.route('/courses/<int:course_id>/progress')
@role_required('teacher')
def course_progress(course_id):
    course = own_course_or_403(course_id)
    stats = []
    for e in course.enrollments:
        notes = [a.score for a in Attempt.query.join(Quiz, Attempt.quiz_id == Quiz.id)
                 .filter(Attempt.student_id == e.student_id, Quiz.course_id == course.id)]
        stats.append({'etudiant': e.student.nom, 'nb_quiz': len(notes),
                      'moyenne': round(sum(notes) / len(notes), 2) if notes else None})
    return render_template('teacher/progress.html', course=course, stats=stats)


# ---------- Étudiant ----------
@courses_bp.route('/catalog')
@role_required('student')
def catalog():
    deja = {e.course_id for e in Enrollment.query.filter_by(student_id=current_user.id)}
    return render_template('student/catalog.html', courses=Course.query.all(), deja=deja)


@courses_bp.route('/courses/<int:course_id>/enroll', methods=['POST'])
@role_required('student')
def enroll(course_id):
    db.get_or_404(Course, course_id)
    if not is_enrolled(course_id):
        db.session.add(Enrollment(student_id=current_user.id, course_id=course_id))
        db.session.commit()
        flash(t('flash_enrolled'))
    else:
        flash(t('flash_already'))
    return redirect(url_for('courses.dashboard_student'))


@courses_bp.route('/student/progress')
@role_required('student')
def my_progress():
    rows = []
    for e in Enrollment.query.filter_by(student_id=current_user.id):
        notes = [a.score for a in Attempt.query.join(Quiz, Attempt.quiz_id == Quiz.id)
                 .filter(Attempt.student_id == current_user.id, Quiz.course_id == e.course_id)]
        rows.append({'cours': e.course.titre, 'nb_quiz': len(notes),
                     'moyenne': round(sum(notes) / len(notes), 2) if notes else None})
    return render_template('student/progress.html', rows=rows)


# ---------- Commun étudiant / enseignant ----------
@courses_bp.route('/courses/<int:course_id>')
@role_required('student', 'teacher')
def view_course(course_id):
    course = db.get_or_404(Course, course_id)
    if current_user.role == 'student' and not is_enrolled(course_id):
        abort(403)
    if current_user.role == 'teacher' and course.teacher_id != current_user.id:
        abort(403)
    return render_template('course.html', course=course)
