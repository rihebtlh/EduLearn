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
    course_ids = [e.course_id for e in inscrits]
    attempts = (Attempt.query.join(Quiz, Attempt.quiz_id == Quiz.id)
                .filter(Attempt.student_id == current_user.id)
                .order_by(Attempt.date_passage.desc()).all())
    scores = [a.score for a in attempts]
    stats = {'courses': len(inscrits), 'quizzes': len(attempts),
             'average': round(sum(scores) / len(scores), 2) if scores else None}
    # nombre de quiz différents déjà passés, par cours (barre de progression des cartes)
    done_sets = {}
    for a in attempts:
        done_sets.setdefault(a.quiz.course_id, set()).add(a.quiz_id)
    done_map = {cid: len(ids) for cid, ids in done_sets.items()}
    posts = []
    if course_ids:
        posts = (Post.query.filter(Post.course_id.in_(course_ids))
                 .order_by(Post.date_post.desc()).limit(4).all())
    return render_template('student/dashboard.html', inscriptions=inscrits, stats=stats,
                           done_map=done_map, recent_attempts=attempts[:4], posts=posts)


@courses_bp.route('/teacher')
@role_required('teacher')
def dashboard_teacher():
    courses = current_user.courses_enseignes
    course_ids = [c.id for c in courses]
    attempts, posts = [], []
    if course_ids:
        attempts = (Attempt.query.join(Quiz, Attempt.quiz_id == Quiz.id)
                    .filter(Quiz.course_id.in_(course_ids))
                    .order_by(Attempt.date_passage.desc()).all())
        posts = (Post.query.filter(Post.course_id.in_(course_ids))
                 .order_by(Post.date_post.desc()).limit(4).all())
    scores = [a.score for a in attempts]
    stats = {'courses': len(courses),
             'students': sum(len(c.enrollments) for c in courses),
             'quizzes': sum(len(c.quizzes) for c in courses),
             'average': round(sum(scores) / len(scores), 2) if scores else None}
    top = sorted(courses, key=lambda c: len(c.enrollments), reverse=True)[:3]
    latest = [{'student': db.session.get(User, a.student_id).nom, 'quiz': a.quiz.titre,
               'score': a.score, 'date': a.date_passage} for a in attempts[:5]]
    return render_template('teacher/dashboard.html', courses=courses, stats=stats,
                           top=top, latest=latest, posts=posts)


@courses_bp.route('/admin')
@role_required('admin')
def dashboard_admin():
    return render_template('admin/dashboard.html', users=User.query.all(), courses=Course.query.all(),
                           new_users=User.query.order_by(User.id.desc()).limit(5).all(),
                           new_courses=Course.query.order_by(Course.date_creation.desc()).limit(5).all())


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
        titre = request.form['titre'].strip()
        file = request.files.get('fichier')
        url = request.form.get('url', '').strip()
        if file and file.filename:                      # fichier téléversé
            saved = save_upload(file)
            if not saved:
                flash('Fichier refusé : extensions autorisées : ' + ', '.join(sorted(ALLOWED_EXTENSIONS)))
                return render_template('teacher/resource_form.html', course=course)
            stored, original = saved
            res = Resource(titre=titre or original, type='fichier', url=stored, course_id=course.id)
        elif url:                                       # lien externe
            res = Resource(titre=titre or url, type=request.form.get('type') or 'lien',
                           url=url, course_id=course.id)
        else:
            flash('Ajoutez un fichier ou un lien.')
            return render_template('teacher/resource_form.html', course=course)
        db.session.add(res)
        db.session.commit()
        return redirect(url_for('courses.view_course', course_id=course.id))
    return render_template('teacher/resource_form.html', course=course)
def own_resource_or_403(resource_id):
    res = db.get_or_404(Resource, resource_id)
    if res.course.teacher_id != current_user.id:
        abort(403)
    return res


def remove_file(res):
    """Supprime du disque le fichier d'une ressource de type 'fichier'."""
    if res.type == 'fichier':
        try:
            os.remove(os.path.join(upload_dir(), res.url))
        except OSError:
            pass


@courses_bp.route('/resources/<int:resource_id>/edit', methods=['GET', 'POST'])
@role_required('teacher')
def edit_resource(resource_id):
    res = own_resource_or_403(resource_id)
    if request.method == 'POST':
        res.titre = request.form['titre'].strip() or res.titre
        file = request.files.get('fichier')
        if file and file.filename:                      # remplacement du fichier
            saved = save_upload(file)
            if not saved:
                flash('Fichier refusé : extension non autorisée.')
                return render_template('teacher/resource_edit.html', res=res)
            remove_file(res)                            # supprime l'ancien fichier
            res.type, res.url = 'fichier', saved[0]
        db.session.commit()
        flash('Ressource modifiée.')
        return redirect(url_for('courses.view_course', course_id=res.course_id))
    return render_template('teacher/resource_edit.html', res=res)


@courses_bp.route('/resources/<int:resource_id>/delete', methods=['POST'])
@role_required('teacher')
def delete_resource(resource_id):
    res = own_resource_or_403(resource_id)
    course_id = res.course_id
    remove_file(res)
    db.session.delete(res)
    db.session.commit()
    flash('Ressource supprimée.')
    return redirect(url_for('courses.view_course', course_id=course_id))

@courses_bp.route('/resources/<int:resource_id>/download')
@role_required('student', 'teacher', 'admin')
def download_resource(resource_id):
    res = db.get_or_404(Resource, resource_id)
    if res.type != 'fichier':
        return redirect(res.url)
    course = res.course
    if current_user.role == 'student' and not is_enrolled(course.id):
        abort(403)
    if current_user.role == 'teacher' and course.teacher_id != current_user.id:
        abort(403)
    ext = res.url.rsplit('.', 1)[-1]
    nom = secure_filename(res.titre) or 'fichier'
    return send_from_directory(upload_dir(), res.url, as_attachment=True,
                               download_name=nom if nom.endswith('.' + ext) else f'{nom}.{ext}')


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

@courses_bp.route('/courses/<int:course_id>/edit', methods=['GET', 'POST'])
@role_required('teacher')
def edit_course(course_id):
    course = own_course_or_403(course_id)
    if request.method == 'POST':
        course.titre = request.form['titre'].strip()
        course.description = request.form['description']
        db.session.commit()
        flash('Cours modifié.')
        return redirect(url_for('courses.view_course', course_id=course.id))
    return render_template('teacher/course_edit.html', course=course)


@courses_bp.route('/courses/<int:course_id>/delete', methods=['POST'])
@role_required('teacher')
def delete_course(course_id):
    course = own_course_or_403(course_id)
    for r in course.resources:                      # supprime aussi les fichiers téléversés
        if r.type == 'fichier':
            try:
                os.remove(os.path.join(upload_dir(), r.url))
            except OSError:
                pass
    db.session.delete(course)
    db.session.commit()
    flash('Cours supprimé.')
    return redirect(url_for('courses.dashboard_teacher'))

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
