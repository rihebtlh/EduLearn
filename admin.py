from flask import Blueprint, redirect, url_for
from auth import role_required
from models import db, User, Course

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@role_required('admin')
def delete_user(user_id):
    user = db.get_or_404(User, user_id)
    if user.role != 'admin':  # on ne supprime pas un administrateur
        db.session.delete(user)
        db.session.commit()
    return redirect(url_for('courses.dashboard_admin'))


@admin_bp.route('/courses/<int:course_id>/delete', methods=['POST'])
@role_required('admin')
def delete_course(course_id):
    db.session.delete(db.get_or_404(Course, course_id))
    db.session.commit()
    return redirect(url_for('courses.dashboard_admin'))
