from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User

auth_bp = Blueprint('auth', __name__)


def role_required(*roles):
    """N'autorise que les utilisateurs connectés ayant l'un des rôles donnés."""
    def decorator(f):
        @wraps(f)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return wrapper
    return decorator


@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for(f'courses.dashboard_{current_user.role}'))
    return redirect(url_for('auth.login'))


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        role = request.form.get('role')
        if role not in ('student', 'teacher'):  # l'admin ne peut pas s'auto-créer
            abort(400)
        email = request.form['email'].strip().lower()
        if User.query.filter_by(email=email).first():
            flash('Cet email est déjà utilisé.')
            return render_template('register.html')
        db.session.add(User(nom=request.form['nom'].strip(), email=email, role=role,
                            password_hash=generate_password_hash(request.form['password'])))
        db.session.commit()
        flash('Compte créé, vous pouvez vous connecter.')
        return redirect(url_for('auth.login'))
    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(email=request.form['email'].strip().lower()).first()
        if user and check_password_hash(user.password_hash, request.form['password']):
            login_user(user)
            return redirect(url_for(f'courses.dashboard_{user.role}'))
        flash('Identifiants incorrects.')
    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))
