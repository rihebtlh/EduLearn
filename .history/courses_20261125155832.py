from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, abort, flash
from flask_login import current_user
from auth import role_required
from files import save_upload
from i18n import t
from models import db, User, Course, Enrollment, Resource, Attempt, Quiz, Post, Exercise, Submission

courses_bp = Blueprint('courses', __name__)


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
    # dernières publications du forum dans les cours de l'étudiant
    posts = []
    if course_ids:
        posts = (Post.query.filter(Post.course_id.in_(course_ids))
                 .order_by(Post.date_post.desc()).limit(4).all())
    # à faire : exercices pas encore rendus (non expirés, les plus proches d'abord), puis quiz pas encore passés
    now = datetime.now()
    rendus = {sub.exercise_id for sub in Submission.query.filter_by(student_id=current_user.id).all()}
    exercices = [(ex, e.course) for e in inscrits for ex in e.course.exercises
                 if ex.id not in rendus and (ex.date_limite is None or ex.date_limite > now)]
    exercices.sort(key=lambda pair: (pair[0].date_limite is None, pair[0].date_limite or now))
    todo = [{'kind': 'exercise', 'title': ex.titre, 'course': c.titre,
             'url': url_for('exercises.view_exercise', exercise_id=ex.id),
             'extra': (t('due_on', date=ex.date_limite.strftime('%d/%m %H:%M')) if ex.date_limite
                       else t('no_deadline'))} for ex, c in exercices]
    done_ids = {a.quiz_id for a in attempts}
    todo += [{'kind': 'quiz', 'title': q.titre, 'course': e.course.titre,
              'url': url_for('quiz.passer_quiz', quiz_id=q.id),
              'extra': t('n_questions', n=len(q.questions))}
             for e in inscrits for q in e.course.quizzes if q.id not in done_ids]
    # cours proposés : ceux auxquels l'étudiant n'est pas encore inscrit
    query = Course.query
    if course_ids:
        query = query.filter(~Course.id.in_(course_ids))
    suggested = query.order_by(Course.date_creation.desc()).limit(3).all()
    return render_template('student/dashboard.html', inscriptions=inscrits, stats=stats,
                           done_map=done_map, recent_attempts=attempts[:4], posts=posts,
                           todo=todo[:6], todo_count=len(todo), suggested=suggested)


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
        kind = request.form.get('type', 'fichier')
        if kind == 'fichier':
            stored = save_upload(request.files.get('fichier'), course.id)
            if stored is None:
                flash(t('flash_file_required'))
                return render_template('teacher/resource_form.html', course=course)
            resource = Resource(titre=titre, type='fichier', course_id=course.id, file=stored)
        else:
            url = request.form.get('url', '').strip()
            if not url:
                flash(t('flash_url_required'))
                return render_template('teacher/resource_form.html', course=course)
            if url.lower().startswith(('javascript:', 'data:', 'vbscript:')):
                flash(t('flash_url_invalid'))
                return render_template('teacher/resource_form.html', course=course)
            resource = Resource(titre=titre, type=kind, url=url, course_id=course.id)
        db.session.add(resource)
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
            stored = save_upload(file, res.course_id)
            if stored is None:
                flash('Fichier refusé : extension non autorisée.')
                return render_template('teacher/resource_edit.html', res=res)
            old_file = res.file
            res.type, res.file, res.url = 'fichier', stored, None
            if old_file is not None:                    # supprime l'ancien fichier
                db.session.delete(old_file)
        db.session.commit()
        flash('Ressource modifiée.')
        return redirect(url_for('courses.view_course', course_id=res.course_id))
    return render_template('teacher/resource_edit.html', res=res)


@courses_bp.route('/resources/<int:resource_id>/delete', methods=['POST'])
@role_required('teacher')
def delete_resource(resource_id):
    res = own_resource_or_403(resource_id)
    course_id = res.course_id
    if res.file is not None:
        db.session.delete(res.file)
    db.session.delete(res)
    db.session.commit()
    flash('Ressource supprimée.')
    return redirect(url_for('courses.view_course', course_id=course_id))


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
        if r.file is not None:
            db.session.delete(r.file)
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
    my_subs = {}
    if current_user.role == 'student':
        rows = (Submission.query.join(Exercise, Submission.exercise_id == Exercise.id)
                .filter(Submission.student_id == current_user.id, Exercise.course_id == course.id).all())
        my_subs = {sub.exercise_id: sub for sub in rows}
    return render_template('course.html', course=course, my_subs=my_subs, now=datetime.now())