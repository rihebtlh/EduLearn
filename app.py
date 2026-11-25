from flask import Flask
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from models import db, User
from auth import auth_bp
from courses import courses_bp
from quiz import quiz_bp
from forum import forum_bp
from admin import admin_bp
from i18n import i18n_bp, t, current_lang, LANGS


def create_app(config=None):
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'changer-cette-cle-en-production'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///edulearn.db'
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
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

    for bp in (auth_bp, courses_bp, quiz_bp, forum_bp, admin_bp, i18n_bp):
        app.register_blueprint(bp)

    with app.app_context():
        db.create_all()
    return app


if __name__ == '__main__':
    create_app().run(debug=True)
