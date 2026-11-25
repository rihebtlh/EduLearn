"""Téléversement et téléchargement de fichiers (toutes extensions acceptées).

Sécurité :
- le contenu est stocké hors de static/, sous un nom aléatoire (jamais le nom envoyé) ;
- un fichier n'est servi qu'aux personnes autorisées (voir can_access) ;
- seuls quelques types sans risque (PDF, images, audio/vidéo, texte) s'ouvrent dans le
  navigateur ; tout le reste (html, svg, exe, py...) est forcé en téléchargement.
"""
import os
import re
import uuid
import mimetypes
from flask import Blueprint, current_app, abort, send_from_directory
from flask_login import login_required, current_user
from models import db, StoredFile, Course, Enrollment

files_bp = Blueprint('files', __name__)

INLINE_EXTENSIONS = {'.pdf', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.mp4', '.webm', '.mp3', '.txt'}


def clean_name(filename):
    """Nom affiché : on garde le nom d'origine (accents, arabe...) sans chemin ni caractères de contrôle."""
    name = os.path.basename((filename or '').replace('\\', '/'))
    name = re.sub(r'[\x00-\x1f\x7f]', '', name).strip().strip('.')
    return name[:255] or 'fichier'


def human_size(num_bytes):
    size = float(num_bytes or 0)
    for unit in ('o', 'Ko', 'Mo', 'Go'):
        if size < 1024 or unit == 'Go':
            return f'{int(size)} {unit}' if unit == 'o' else f'{size:.1f} {unit}'
        size /= 1024


def save_upload(file_storage, course_id, owner_id=None):
    """Enregistre un fichier envoyé et renvoie son StoredFile (ajouté à la session, sans commit).
    Renvoie None si aucun fichier n'a été choisi."""
    if file_storage is None or not file_storage.filename:
        return None
    folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(folder, exist_ok=True)
    stored_name = uuid.uuid4().hex
    path = os.path.join(folder, stored_name)
    file_storage.save(path)
    name = clean_name(file_storage.filename)
    record = StoredFile(original_name=name, stored_name=stored_name, size=os.path.getsize(path),
                        mimetype=mimetypes.guess_type(name)[0] or 'application/octet-stream',
                        course_id=course_id, owner_id=owner_id)
    db.session.add(record)
    return record


def can_access(stored_file):
    """Admin : tout. Enseignant : les fichiers de ses cours. Étudiant : fichiers des cours où il est inscrit,
    sauf les rendus des autres étudiants (fichiers privés)."""
    course = db.session.get(Course, stored_file.course_id)
    if course is None:
        return False
    role = current_user.role
    if role == 'admin':
        return True
    if role == 'teacher':
        return course.teacher_id == current_user.id
    if role == 'student':
        if stored_file.owner_id is not None and stored_file.owner_id != current_user.id:
            return False
        return Enrollment.query.filter_by(student_id=current_user.id, course_id=course.id).first() is not None
    return False


@files_bp.route('/files/<int:file_id>')
@login_required
def download(file_id):
    stored = db.get_or_404(StoredFile, file_id)
    if not can_access(stored):
        abort(403)
    inline = os.path.splitext(stored.original_name)[1].lower() in INLINE_EXTENSIONS
    response = send_from_directory(
        current_app.config['UPLOAD_FOLDER'], stored.stored_name,
        mimetype=stored.mimetype if inline else 'application/octet-stream',
        as_attachment=not inline, download_name=stored.original_name)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response
