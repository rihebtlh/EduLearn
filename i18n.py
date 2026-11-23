"""Traductions FR / EN / AR + changement de langue (stocké en session)."""
from flask import Blueprint, session, request, redirect

LANGS = {'fr': 'Français', 'en': 'English', 'ar': 'العربية'}
DEFAULT = 'fr'
_ORDER = ('fr', 'en', 'ar')

TR = {
    # --- navigation ---
    'nav_my_courses': ('Mes cours', 'My courses', 'دوراتي'),
    'nav_catalog': ('Catalogue', 'Catalog', 'الفهرس'),
    'nav_progress': ('Ma progression', 'My progress', 'تقدّمي'),
    'nav_taught': ('Mes cours enseignés', 'Courses I teach', 'الدورات التي أدرّسها'),
    'nav_new_course': ('Nouveau cours', 'New course', 'دورة جديدة'),
    'nav_admin': ('Administration', 'Administration', 'الإدارة'),
    'logout': ('Déconnexion', 'Log out', 'تسجيل الخروج'),
    'menu': ('Menu', 'Menu', 'القائمة'),
    'theme': ('Changer de thème', 'Toggle theme', 'تبديل المظهر'),
    'language': ('Langue', 'Language', 'اللغة'),
    'role_student': ('Étudiant', 'Student', 'طالب'),
    'role_teacher': ('Enseignant', 'Teacher', 'أستاذ'),
    'role_admin': ('Admin', 'Admin', 'مشرف'),
    # --- mots communs ---
    'email': ('Email', 'Email', 'البريد الإلكتروني'),
    'password': ('Mot de passe', 'Password', 'كلمة المرور'),
    'name': ('Nom', 'Name', 'الاسم'),
    'title': ('Titre', 'Title', 'العنوان'),
    'description': ('Description', 'Description', 'الوصف'),
    'no_desc': ('Pas de description.', 'No description.', 'لا يوجد وصف.'),
    'open': ('Ouvrir', 'Open', 'فتح'),
    'cancel': ('Annuler', 'Cancel', 'إلغاء'),
    'delete': ('Supprimer', 'Delete', 'حذف'),
    'action': ('Action', 'Action', 'إجراء'),
    'role': ('Rôle', 'Role', 'الدور'),
    'users': ('Utilisateurs', 'Users', 'المستخدمون'),
    'students': ('Étudiants', 'Students', 'الطلاب'),
    'student': ('Étudiant', 'Student', 'الطالب'),
    'teachers': ('Enseignants', 'Teachers', 'الأساتذة'),
    'courses': ('Cours', 'Courses', 'الدورات'),
    'teacher_label': ('Enseignant :', 'Teacher:', 'الأستاذ:'),
    'n_resources': ('{n} ressource(s)', '{n} resource(s)', '{n} مورد'),
    'n_quizzes': ('{n} quiz', '{n} quiz(es)', '{n} اختبار'),
    'n_questions': ('{n} question(s)', '{n} question(s)', '{n} سؤال'),
    'n_students': ('{n} étudiant(s)', '{n} student(s)', '{n} طالب'),
    'forum': ('Forum', 'Forum', 'المنتدى'),
    'back_course': ('Retour au cours', 'Back to course', 'العودة إلى الدورة'),
    'res_video': ('Vidéo', 'Video', 'فيديو'),
    'res_link': ('Lien', 'Link', 'رابط'),
    # --- auth ---
    'login_title': ('Connexion', 'Log in', 'تسجيل الدخول'),
    'login_sub': ('Retrouvez vos cours et votre progression.', 'Find your courses and your progress.', 'تابع دوراتك وتقدّمك.'),
    'login_btn': ('Se connecter', 'Log in', 'دخول'),
    'no_account': ('Pas encore de compte ?', 'No account yet?', 'ليس لديك حساب؟'),
    'create_account': ('Créer un compte', 'Create an account', 'إنشاء حساب'),
    'register_sub': ("Rejoignez EduLearn en tant qu'étudiant ou enseignant.", 'Join EduLearn as a student or a teacher.', 'انضم إلى EduLearn كطالب أو أستاذ.'),
    'full_name': ('Nom complet', 'Full name', 'الاسم الكامل'),
    'i_am': ('Je suis', 'I am', 'أنا'),
    'register_btn': ('Créer le compte', 'Create account', 'إنشاء الحساب'),
    'have_account': ('Déjà inscrit ?', 'Already registered?', 'لديك حساب؟'),
    'flash_email_used': ('Cet email est déjà utilisé.', 'This email is already in use.', 'هذا البريد الإلكتروني مستخدم بالفعل.'),
    'flash_account_created': ('Compte créé, vous pouvez vous connecter.', 'Account created, you can now log in.', 'تم إنشاء الحساب، يمكنك الآن تسجيل الدخول.'),
    'flash_bad_creds': ('Identifiants incorrects.', 'Incorrect email or password.', 'البريد الإلكتروني أو كلمة المرور غير صحيحة.'),
    'flash_enrolled': ('Inscription réussie.', 'Enrollment successful.', 'تم التسجيل بنجاح.'),
    'flash_already': ('Vous êtes déjà inscrit à ce cours.', 'You are already enrolled in this course.', 'أنت مسجّل بالفعل في هذه الدورة.'),
    # --- cours / ressources / quiz (page cours) ---
    'resources': ('Ressources', 'Resources', 'الموارد'),
    'add_resource': ('+ Ressource', '+ Resource', '+ مورد'),
    'no_resources': ('Aucune ressource pour le moment.', 'No resources yet.', 'لا توجد موارد حاليًا.'),
    'quiz': ('Quiz', 'Quizzes', 'الاختبارات'),
    'add_quiz': ('+ Quiz', '+ Quiz', '+ اختبار'),
    'no_quiz': ('Aucun quiz pour le moment.', 'No quizzes yet.', 'لا توجد اختبارات حاليًا.'),
    'take_quiz': ('Passer le quiz', 'Take the quiz', 'اجتياز الاختبار'),
    'course_forum': ('Forum du cours', 'Course forum', 'منتدى الدورة'),
    'track_students': ('Suivi des étudiants', 'Student tracking', 'متابعة الطلاب'),
    # --- forum ---
    'post_prompt': ('Poser une question ou partager une idée', 'Ask a question or share an idea', 'اطرح سؤالًا أو شارك فكرة'),
    'publish': ('Publier', 'Post', 'نشر'),
    'no_posts': ('Aucun message. Lancez la discussion !', 'No messages yet. Start the discussion!', 'لا توجد رسائل. ابدأ النقاش!'),
    # --- admin ---
    'admin_sub': ('Gérez les comptes et les cours de la plateforme.', "Manage the platform's accounts and courses.", 'أدِر حسابات المنصة ودوراتها.'),
    'confirm_delete_user': ('Supprimer cet utilisateur ? Cette action est définitive.', 'Delete this user? This cannot be undone.', 'حذف هذا المستخدم؟ لا يمكن التراجع عن هذا الإجراء.'),
    'confirm_delete_course': ('Supprimer ce cours et tout son contenu ?', 'Delete this course and all its content?', 'حذف هذه الدورة وكل محتواها؟'),
    'no_courses_admin': ("Aucun cours n'a encore été créé.", 'No course has been created yet.', 'لم يتم إنشاء أي دورة بعد.'),
    # --- étudiant ---
    'hello': ('Bonjour {name}, reprenez là où vous vous êtes arrêté.', 'Hello {name}, pick up where you left off.', 'مرحبًا {name}، أكمل من حيث توقفت.'),
    'browse_catalog': ('Parcourir le catalogue', 'Browse the catalog', 'تصفّح الفهرس'),
    'no_enrollment': ("Vous n'êtes inscrit à aucun cours.", 'You are not enrolled in any course.', 'لست مسجّلًا في أي دورة.'),
    'catalog_title': ('Catalogue des cours', 'Course catalog', 'فهرس الدورات'),
    'catalog_sub': ('Inscrivez-vous aux cours qui vous intéressent.', 'Enroll in the courses that interest you.', 'سجّل في الدورات التي تهمّك.'),
    'enrolled': ('Inscrit', 'Enrolled', 'مسجّل'),
    'enroll': ("S'inscrire", 'Enroll', 'التسجيل'),
    'no_catalog': ('Aucun cours disponible pour le moment. Revenez bientôt.', 'No course available yet. Check back soon.', 'لا توجد دورات متاحة حاليًا. عاود الزيارة قريبًا.'),
    'progress_sub': ('Votre moyenne aux quiz, cours par cours.', 'Your quiz average, course by course.', 'معدّلك في الاختبارات، دورة بدورة.'),
    'course': ('Cours', 'Course', 'الدورة'),
    'quizzes_taken': ('Quiz passés', 'Quizzes taken', 'الاختبارات المنجزة'),
    'average': ('Moyenne /20', 'Average /20', 'المعدل /20'),
    'no_quiz_taken': ('Aucun quiz passé', 'No quiz taken', 'لم يُنجز أي اختبار'),
    'enroll_to_track': ('Inscrivez-vous à un cours pour suivre votre progression.', 'Enroll in a course to track your progress.', 'سجّل في دورة لتتابع تقدّمك.'),
    'quiz_meta': ('{n} question(s) · une seule bonne réponse par question', '{n} question(s) · one correct answer per question', '{n} سؤال · إجابة صحيحة واحدة لكل سؤال'),
    'submit_answers': ('Valider mes réponses', 'Submit my answers', 'تأكيد إجاباتي'),
    'result': ('Résultat', 'Result', 'النتيجة'),
    'msg_excellent': ('Excellent travail, vous maîtrisez le sujet.', 'Excellent work, you know this topic well.', 'عمل ممتاز، أنت متمكّن من الموضوع.'),
    'msg_pass': ('Bien joué, vous avez la moyenne.', 'Well done, you passed.', 'أحسنت، لقد نجحت.'),
    'msg_fail': ('Pas encore la moyenne : relisez les ressources du cours et réessayez.', 'Not a pass yet: review the course resources and try again.', 'لم تبلغ المعدل بعد: راجع موارد الدورة وحاول مجددًا.'),
    'retake': ('Repasser le quiz', 'Retake the quiz', 'أعد الاختبار'),
    # --- enseignant ---
    'teacher_sub': ('{n} cours · gérez vos contenus et suivez vos étudiants.', '{n} course(s) · manage your content and follow your students.', '{n} دورة · أدِر محتواك وتابع طلابك.'),
    'new_course_btn': ('+ Nouveau cours', '+ New course', '+ دورة جديدة'),
    'tracking': ('Suivi', 'Tracking', 'المتابعة'),
    'no_teacher_courses': ("Vous n'avez pas encore créé de cours.", "You haven't created any course yet.", 'لم تُنشئ أي دورة بعد.'),
    'create_first': ('Créer mon premier cours', 'Create my first course', 'أنشئ أول دورة لك'),
    'no_students': ("Aucun étudiant n'est inscrit à ce cours.", 'No student is enrolled in this course.', 'لا يوجد طلاب مسجّلون في هذه الدورة.'),
    'course_form_sub': ("Donnez un titre clair : il apparaît dans le catalogue des étudiants.", "Choose a clear title: it appears in the students' catalog.", 'اختر عنوانًا واضحًا: سيظهر في فهرس الطلاب.'),
    'course_title': ('Titre du cours', 'Course title', 'عنوان الدورة'),
    'create_course': ('Créer le cours', 'Create course', 'إنشاء الدورة'),
    'add_resource_title': ('Ajouter une ressource', 'Add a resource', 'إضافة مورد'),
    'type': ('Type', 'Type', 'النوع'),
    'url_label': ('Adresse (URL)', 'Address (URL)', 'الرابط (URL)'),
    'add_resource_btn': ('Ajouter la ressource', 'Add resource', 'إضافة المورد'),
    'new_quiz': ('Nouveau quiz', 'New quiz', 'اختبار جديد'),
    'quiz_form_sub': ("{c} · jusqu'à 5 questions, les questions vides sont ignorées.", '{c} · up to 5 questions, empty questions are ignored.', '{c} · حتى 5 أسئلة، تُتجاهل الأسئلة الفارغة.'),
    'quiz_title': ('Titre du quiz', 'Quiz title', 'عنوان الاختبار'),
    'question': ('Question', 'Question', 'السؤال'),
    'question_text': ('Énoncé de la question', 'Question text', 'نص السؤال'),
    'option': ('Option', 'Option', 'الخيار'),
    'correct_answer': ('Bonne réponse', 'Correct answer', 'الإجابة الصحيحة'),
    'create_quiz': ('Créer le quiz', 'Create quiz', 'إنشاء الاختبار'),
    # --- tableaux de bord (stats, cartes latérales) ---
    'stat_enrolled': ('Cours suivis', 'Courses enrolled', 'الدورات المسجّلة'),
    'stat_overall_avg': ('Moyenne générale', 'Overall average', 'المعدل العام'),
    'stat_students_total': ('Étudiants inscrits', 'Enrolled students', 'الطلاب المسجّلون'),
    'stat_quizzes_created': ('Quiz créés', 'Quizzes created', 'الاختبارات المنشأة'),
    'stat_students_avg': ('Moyenne des étudiants', "Students' average", 'معدل الطلاب'),
    'quizzes_done': ('{done}/{total} quiz terminés', '{done}/{total} quizzes done', '{done}/{total} اختبارات منجزة'),
    'no_quiz_yet': ('Pas encore de quiz', 'No quiz yet', 'لا توجد اختبارات بعد'),
    'latest_results': ('Derniers résultats', 'Latest results', 'آخر النتائج'),
    'latest_student_results': ('Derniers résultats des étudiants', 'Latest student results', 'آخر نتائج الطلاب'),
    'recent_posts': ('Derniers messages du forum', 'Latest forum messages', 'آخر رسائل المنتدى'),
    'top_courses': ('Cours les plus suivis', 'Most popular courses', 'الدورات الأكثر متابعة'),
    'newest_users': ('Derniers inscrits', 'Newest users', 'أحدث المستخدمين'),
    'newest_courses': ('Derniers cours', 'Newest courses', 'أحدث الدورات'),
    'nothing_yet': ('Rien à afficher pour le moment.', 'Nothing to show yet.', 'لا شيء لعرضه حاليًا.'),
    'by_teacher': ('par {name}', 'by {name}', 'من {name}'),
    # --- page d'accueil publique ---
    'land_title': ('Apprenez, pratiquez, progressez.', 'Learn, practice, progress.', 'تعلّم، تدرّب، تقدّم.'),
    'land_sub': ("EduLearn réunit vos cours, vos quiz et vos discussions au même endroit, pour les étudiants comme pour les enseignants.",
                 'EduLearn brings your courses, quizzes and discussions together in one place, for students and teachers alike.',
                 'تجمع EduLearn دوراتك واختباراتك ونقاشاتك في مكان واحد، للطلاب والأساتذة على حد سواء.'),
    'feat_courses_t': ('Cours et ressources', 'Courses and resources', 'الدورات والموارد'),
    'feat_courses_d': ("Les enseignants publient leurs cours avec des PDF, des vidéos et des liens ; les étudiants s'inscrivent en un clic.",
                       'Teachers publish courses with PDFs, videos and links; students enroll in one click.',
                       'ينشر الأساتذة دوراتهم مع ملفات PDF وفيديوهات وروابط، ويسجّل الطلاب بنقرة واحدة.'),
    'feat_quiz_t': ('Quiz corrigés automatiquement', 'Auto-graded quizzes', 'اختبارات تُصحَّح تلقائيًا'),
    'feat_quiz_d': ("Chaque quiz est noté sur 20 dès la validation, et le résultat est enregistré.",
                    'Every quiz is scored out of 20 as soon as it is submitted, and the result is saved.',
                    'يُنقَّط كل اختبار من 20 فور إرساله، وتُحفظ النتيجة.'),
    'feat_track_t': ('Suivi et forum', 'Tracking and forum', 'المتابعة والمنتدى'),
    'feat_track_d': ("Les étudiants suivent leur moyenne, les enseignants suivent leur classe, et chaque cours a son forum.",
                     'Students follow their average, teachers follow their class, and every course has its forum.',
                     'يتابع الطلاب معدلاتهم، ويتابع الأساتذة صفوفهم، ولكل دورة منتداها.'),
    'cta_title': ('Prêt à commencer ?', 'Ready to get started?', 'هل أنت مستعد للبدء؟'),
    'cta_sub': ("Créez votre compte en moins d'une minute.", 'Create your account in under a minute.', 'أنشئ حسابك في أقل من دقيقة.'),
    # --- tableau de bord étudiant (bannière, à faire, suggestions) ---
    'welcome_title': ('Bonjour {name}', 'Hello {name}', 'مرحبًا {name}'),
    'welcome_new': ('Choisissez un premier cours pour commencer à apprendre.', 'Pick a first course to start learning.', 'اختر دورتك الأولى لتبدأ التعلّم.'),
    'welcome_todo': ('Il vous reste {n} quiz à passer. Continuez sur votre lancée !', 'You have {n} quiz(es) left to take. Keep up the momentum!', 'بقي لديك {n} اختبار(ات) لإنجازها. واصل التقدّم!'),
    'welcome_done': ('Vous avez tout terminé. Bravo !', "You're all caught up. Well done!", 'لقد أنهيت كل شيء. أحسنت!'),
    'btn_next_quiz': ('Passer le prochain quiz', 'Take the next quiz', 'اجتز الاختبار التالي'),
    'todo_title': ('À faire', 'To do', 'المهام'),
    'todo_empty': ('Aucun quiz en attente. Bravo !', 'No pending quiz. Well done!', 'لا توجد اختبارات معلّقة. أحسنت!'),
    'todo_not_enrolled': ('Inscrivez-vous à un cours pour voir vos quiz ici.', 'Enroll in a course to see your quizzes here.', 'سجّل في دورة لتظهر اختباراتك هنا.'),
    'suggested_title': ('Cours à découvrir', 'Courses to explore', 'دورات للاستكشاف'),
}


def current_lang():
    lang = session.get('lang')
    return lang if lang in LANGS else DEFAULT


def t(key, **kw):
    entry = TR.get(key)
    if entry is None:
        return key
    text = entry[_ORDER.index(current_lang())]
    return text.format(**kw) if kw else text


i18n_bp = Blueprint('i18n', __name__)


@i18n_bp.route('/lang/<code>')
def set_lang(code):
    if code in LANGS:
        session['lang'] = code
    back = request.referrer or ''
    if not back.startswith(request.host_url):  # évite les redirections externes
        back = '/'
    return redirect(back)
