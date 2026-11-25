import os
from flask import Flask, flash, redirect, request, url_for
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import inspect, text
from models import db, User
from auth import auth_bp
from courses import courses_bp
from quiz import quiz_bp
from forum import forum_bp
from admin import admin_bp
from files import files_bp, human_size
from exercises import exercises_bp
from i18n import i18n_bp, t, current_lang, LANGS

MAX_UPLOAD_MB = 50


def upgrade_schema():
    """Ajoute les colonnes apparues après la création de la base (SQLite ne le fait pas tout seul)."""
    columns = {c['name'] for c in inspect(db.engine).get_columns('resource')}
    if 'file_id' not in columns:
        with db.engine.begin() as conn:
            conn.execute(text('ALTER TABLE resource ADD COLUMN file_id INTEGER'))


def create_app(config=None):
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'changer-cette-cle-en-production'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///edulearn.db'
    app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'uploads')
    app.config['MAX_CONTENT_LENGTH'] = MAX_UPLOAD_MB * 1024 * 1024
    if config:
        app.config.update(config)

    db.init_app(app)
    CSRFProtect(app)
    login = LoginManager(app)
    login.login_view = 'auth.login'

    @login.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.context_processor
    def inject_i18n():
        lang = current_lang()
        return dict(t=t, lang=lang, LANGS=LANGS, text_dir='rtl' if lang == 'ar' else 'ltr')

    app.add_template_filter(human_size, 'filesize')

    @app.errorhandler(413)
    def file_too_large(_error):
        flash(t('flash_file_too_big', mb=app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024)))
        return redirect(request.referrer or url_for('auth.index'))

    for bp in (auth_bp, courses_bp, quiz_bp, forum_bp, admin_bp, i18n_bp, files_bp, exercises_bp):
        app.register_blueprint(bp)

    with app.app_context():
        db.create_all()
        upgrade_schema()
    return app


if __name__ == '__main__':
    create_app().run(debug=True)
