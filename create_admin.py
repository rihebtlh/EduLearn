from app import create_app
from models import db, User
from werkzeug.security import generate_password_hash

app = create_app()
with app.app_context():
    if not User.query.filter_by(email='admin@edulearn.dz').first():
        db.session.add(User(nom='Admin', email='admin@edulearn.dz', role='admin',
                            password_hash=generate_password_hash('admin123')))
        db.session.commit()
        print('Admin créé : admin@edulearn.dz / admin123')
    else:
        print('Admin déjà existant.')
