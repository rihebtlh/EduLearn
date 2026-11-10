from flask import Blueprint, render_template, request, redirect, url_for, abort
from flask_login import login_required, current_user
from models import db, Post, Course, Enrollment

forum_bp = Blueprint('forum', __name__)


@forum_bp.route('/courses/<int:course_id>/forum', methods=['GET', 'POST'])
@login_required
def forum(course_id):
    course = db.get_or_404(Course, course_id)
    # accès : enseignant du cours, étudiant inscrit ou admin
    ok = (current_user.role == 'admin'
          or (current_user.role == 'teacher' and course.teacher_id == current_user.id)
          or (current_user.role == 'student' and Enrollment.query.filter_by(
              student_id=current_user.id, course_id=course_id).first()))
    if not ok:
        abort(403)
    if request.method == 'POST' and request.form.get('contenu', '').strip():
        db.session.add(Post(contenu=request.form['contenu'], author_id=current_user.id, course_id=course_id))
        db.session.commit()
        return redirect(url_for('forum.forum', course_id=course_id))
    posts = Post.query.filter_by(course_id=course_id).order_by(Post.date_post.desc()).all()
    return render_template('forum.html', course=course, posts=posts)
