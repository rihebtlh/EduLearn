> 🇫🇷 **Vous préférez le français ?** Lisez la [version française](README.fr.md).

# TP PFEL Report Summary — EduLearn

**Module:** PFEL — M2 IAA
**Students:** TALHI Hadjira Riheb | DERKAOUI Narimene — USTO-MB

**Subject:** design and development of an eLearning platform (Flask + SQLAlchemy/SQLite + Bootstrap 5, tests with pytest) that manages courses, teacher–student interaction and learning progress.

## Analysis and design

| Item | Content |
| --- | --- |
| **Actors** | Student, Teacher, Administrator, System (quiz grading and progress calculation) |
| **Functional requirements** | 11 requirements (BF1 to BF11): accounts, courses, resources, enrollment, auto-graded quizzes, forum, progress tracking, administration |
| **Non-functional requirements** | Security (hashing, roles, CSRF), performance (< 2 s for 100 users), responsive design, reliability (foreign keys), maintainability (MVC, blueprints), portability |
| **UML** | Use case, class (8 classes), sequence (taking a quiz) and activity (course enrollment) diagrams |
| **Relational model** | 8 tables: USER, COURSE, ENROLLMENT, RESOURCE, QUIZ, QUESTION, ATTEMPT, POST |

## Development

- **MVC architecture:** SQLAlchemy models, Jinja2 templates separated by role, Flask routes split into blueprints (`auth`, `courses`, `quiz`, `forum`, `admin`, `i18n`).
- **Authentication:** hashed passwords (Werkzeug), `role_required` decorator that returns a 403 error to unauthorized roles, redirection to the dashboard matching the role.
- **Courses:** created by the teacher, student enrollment with a uniqueness constraint, progress tracking (number of quizzes and average per student).
- **Quizzes:** the `corriger()` function computes the score out of 20 and stores it in `Attempt`.
- **Forum:** messages linked to a course and an author, accessible to students and teachers.
- **Role-based interfaces:** three distinct interfaces (student, teacher, admin), protected on the server side and adapted on the display side. The first admin is created by script (`create_admin.py`).
- **Application factory:** `create_app()` makes it possible to use a separate test database.
- **Languages:** French, English and Arabic (right-to-left layout), switchable from the navbar. All interface texts are in `i18n.py` and templates call `t('key')`.
- **Dark mode:** toggle in the navbar; the choice is remembered, and the system setting is used by default.
- **Offline use:** Bootstrap and fonts are served from `static/`. Run `download_assets.bat` once, while online, to download them.

## How to run

```bash
# 1. Install the dependencies
pip install -r requirements.txt

# 2. (Optional) Create the administrator account, once
python create_admin.py

# 3. Start the application
python app.py
```

Then open <http://127.0.0.1:5000>. Students and teachers create their own accounts from the registration page.

- **Administrator account:** the registration page cannot create admins, so `create_admin.py` creates the first one (`admin@edulearn.dz` / `admin123`). It is only needed to use the administration interface, and running it twice is harmless.
- **Offline files:** Bootstrap and the fonts are already included in `static/`. If those folders are ever empty, run `download_assets.bat` once while online.
- **Tests:** run `pytest` from the project root.

## Tests and validation

7 planned tests (T1 to T7): registration, wrong password, forbidden access (403), duplicate enrollment, quiz grading (3/4 gives 15/20), forum, teacher-side average. The pytest suite currently contains 10 tests, all passing, including: successful login, failed login, 403 access, quiz grading.

## Conclusion

EduLearn meets the six objectives of the TP. Possible improvements: file uploads, email notifications, graphical dashboards, AI-based course recommendations.

## Points to check in the report

- **Tests T1, T4, T6, T7:** check that each one has a matching pytest function, since they appear in the plan.
- **Secret key:** `SECRET_KEY` is hardcoded, to be replaced in production.
- **Default admin account:** `create_admin.py` creates `admin@edulearn.dz` / `admin123`; change it outside of a demo.
