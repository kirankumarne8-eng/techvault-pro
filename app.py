from __future__ import annotations

import hashlib
import hmac
import json
import mimetypes
import os
import secrets
import sqlite3
import threading
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
DUMP_PATH = ROOT / 'data' / 'app_v2.sql'
UPLOADS_DIR = ROOT / 'uploads'
VIDEO_DIR = UPLOADS_DIR / 'videos'
RESUME_DIR = UPLOADS_DIR / 'resumes'
ADMIN_EMAIL = 'admin@techvaultpro.local'
ADMIN_PASSWORD = 'Admin@123'
PORT = int(os.environ.get('PORT', '8000'))
HOST = '0.0.0.0'
DB_LOCK = threading.RLock()
CONN: sqlite3.Connection | None = None

TEST_SEEDS = {
    'java': {
        'label': 'Java Screening Test',
        'pass_mark': 2,
        'questions': [
            {'question': 'Which concept allows a Java class to inherit features from another class?', 'options': ['Inheritance', 'Compilation', 'Deployment'], 'answer': 'Inheritance'},
            {'question': 'Which keyword is used to create an object in Java?', 'options': ['make', 'new', 'object'], 'answer': 'new'},
            {'question': 'Which is important for fresher Java roles?', 'options': ['OOP basics', 'Only Photoshop', 'Only blogging'], 'answer': 'OOP basics'},
        ],
    },
    'python': {
        'label': 'Python Screening Test',
        'pass_mark': 2,
        'questions': [
            {'question': 'Which keyword creates a function in Python?', 'options': ['def', 'fn', 'create'], 'answer': 'def'},
            {'question': 'Which data type stores a list of items?', 'options': ['list', 'route', 'class'], 'answer': 'list'},
            {'question': 'Which skill matters for a Python support role?', 'options': ['Scripting basics', 'Only poster design', 'Only sales calls'], 'answer': 'Scripting basics'},
        ],
    },
    'backend': {
        'label': 'Backend Developer Test',
        'pass_mark': 2,
        'questions': [
            {'question': 'What is a REST API used for?', 'options': ['Service communication', 'Video rendering only', 'Photo editing'], 'answer': 'Service communication'},
            {'question': 'Which Java framework is common for backend APIs?', 'options': ['Spring Boot', 'Bootstrap', 'Figma'], 'answer': 'Spring Boot'},
            {'question': 'What matters in backend development?', 'options': ['Scalability and debugging', 'Only color theory', 'Only reels editing'], 'answer': 'Scalability and debugging'},
        ],
    },
}

STATIC_ROUTES = {
    '/': ('index.html', 'text/html; charset=utf-8'),
    '/student': ('student.html', 'text/html; charset=utf-8'),
    '/admin': ('admin.html', 'text/html; charset=utf-8'),
    '/styles.css': ('styles.css', 'text/css; charset=utf-8'),
    '/student.js': ('student.js', 'application/javascript; charset=utf-8'),
    '/admin.js': ('admin.js', 'application/javascript; charset=utf-8'),
}


def get_connection() -> sqlite3.Connection:
    global CONN
    if CONN is None:
        raise RuntimeError('Database is not initialized.')
    return CONN


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 120000).hex()
    return f'{salt}${digest}'


def verify_password(password: str, stored_hash: str) -> bool:
    salt, digest = stored_hash.split('$', 1)
    candidate = hash_password(password, salt).split('$', 1)[1]
    return hmac.compare_digest(candidate, digest)


def slugify(value: str) -> str:
    pieces = ''.join(char.lower() if char.isalnum() else ' ' for char in value).split()
    return '-'.join(pieces) or f'item-{secrets.token_hex(4)}'


def now_iso() -> str:
    return datetime.utcnow().isoformat(timespec='seconds')


def init_db() -> None:
    global CONN
    DUMP_PATH.parent.mkdir(parents=True, exist_ok=True)
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    RESUME_DIR.mkdir(parents=True, exist_ok=True)
    CONN = sqlite3.connect(':memory:', check_same_thread=False)
    CONN.row_factory = sqlite3.Row
    with DB_LOCK:
        conn = get_connection()
        dump_exists = DUMP_PATH.exists() and DUMP_PATH.read_text(encoding='utf-8').strip()
        if dump_exists:
            conn.executescript(DUMP_PATH.read_text(encoding='utf-8'))
            return
        conn.executescript(
            '''
            CREATE TABLE IF NOT EXISTS admins (
                email TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS students (
                email TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                qualification TEXT NOT NULL,
                college_name TEXT NOT NULL,
                branch TEXT NOT NULL,
                graduation_year TEXT NOT NULL,
                phone TEXT NOT NULL,
                city TEXT NOT NULL,
                resume_name TEXT DEFAULT '',
                resume_path TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS student_track_progress (
                student_email TEXT NOT NULL,
                track TEXT NOT NULL,
                progress INTEGER NOT NULL DEFAULT 0,
                checkpoint_score INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (student_email, track)
            );
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                track TEXT NOT NULL,
                level TEXT NOT NULL,
                videos INTEGER NOT NULL,
                checkpoint_after INTEGER NOT NULL,
                topics_json TEXT NOT NULL,
                description TEXT NOT NULL,
                video_name TEXT DEFAULT '',
                video_path TEXT DEFAULT '',
                published INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT NOT NULL,
                type TEXT NOT NULL,
                track TEXT NOT NULL,
                salary TEXT NOT NULL,
                skills_json TEXT NOT NULL,
                apply_url TEXT NOT NULL,
                published INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS student_job_eligibility (
                student_email TEXT NOT NULL,
                job_id INTEGER NOT NULL,
                eligible INTEGER NOT NULL DEFAULT 0,
                last_score INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (student_email, job_id)
            );
            CREATE TABLE IF NOT EXISTS tests (
                test_key TEXT PRIMARY KEY,
                label TEXT NOT NULL,
                pass_mark INTEGER NOT NULL,
                questions_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS certificates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_email TEXT NOT NULL,
                title TEXT NOT NULL,
                issued_on TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS admin_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            '''
        )
        admin = conn.execute('SELECT email FROM admins WHERE email = ?', (ADMIN_EMAIL,)).fetchone()
        if not admin:
            conn.execute(
                'INSERT INTO admins (email, name, password_hash, created_at) VALUES (?, ?, ?, ?)',
                (ADMIN_EMAIL, 'TechVault Admin', hash_password(ADMIN_PASSWORD), now_iso()),
            )
        for key, config in TEST_SEEDS.items():
            existing = conn.execute('SELECT test_key FROM tests WHERE test_key = ?', (key,)).fetchone()
            if not existing:
                conn.execute(
                    'INSERT INTO tests (test_key, label, pass_mark, questions_json, created_at) VALUES (?, ?, ?, ?, ?)',
                    (key, config['label'], config['pass_mark'], json.dumps(config['questions']), now_iso()),
                )
        conn.commit()
        persist_database()


def persist_database() -> None:
    with DB_LOCK:
        conn = get_connection()
        dump = '\n'.join(conn.iterdump())
        DUMP_PATH.write_text(dump, encoding='utf-8')


def row_to_course(row: sqlite3.Row) -> dict:
    return {
        'id': row['id'],
        'slug': row['slug'],
        'title': row['title'],
        'track': row['track'],
        'level': row['level'],
        'videos': row['videos'],
        'checkpoint_after': row['checkpoint_after'],
        'topics': json.loads(row['topics_json']),
        'description': row['description'],
        'video_name': row['video_name'],
        'video_path': row['video_path'],
        'published': bool(row['published']),
    }


def row_to_job(row: sqlite3.Row) -> dict:
    return {
        'id': row['id'],
        'slug': row['slug'],
        'title': row['title'],
        'company': row['company'],
        'location': row['location'],
        'type': row['type'],
        'track': row['track'],
        'salary': row['salary'],
        'skills': json.loads(row['skills_json']),
        'apply_url': row['apply_url'],
        'published': bool(row['published']),
    }


def fetch_tests(conn: sqlite3.Connection, public: bool = True) -> dict:
    tests = {}
    rows = conn.execute('SELECT test_key, label, pass_mark, questions_json FROM tests').fetchall()
    for row in rows:
        questions = json.loads(row['questions_json'])
        if public:
            questions = [{'question': item['question'], 'options': item['options']} for item in questions]
        tests[row['test_key']] = {
            'label': row['label'],
            'pass_mark': row['pass_mark'],
            'questions': questions,
        }
    return tests


def ensure_progress_rows(conn: sqlite3.Connection, email: str) -> None:
    tracks = [row['track'] for row in conn.execute('SELECT DISTINCT track FROM courses').fetchall()]
    tracks.extend(fetch_tests(conn, public=False).keys())
    for track in sorted(set(tracks)):
        conn.execute(
            'INSERT OR IGNORE INTO student_track_progress (student_email, track, progress, checkpoint_score) VALUES (?, ?, 0, 0)',
            (email, track),
        )
    job_ids = [row['id'] for row in conn.execute('SELECT id FROM jobs').fetchall()]
    for job_id in job_ids:
        conn.execute(
            'INSERT OR IGNORE INTO student_job_eligibility (student_email, job_id, eligible, last_score) VALUES (?, ?, 0, 0)',
            (email, job_id),
        )


def create_or_update_student(conn: sqlite3.Connection, payload: dict) -> dict:
    email = payload.get('email', '').strip().lower()
    fields = (
        payload.get('name', '').strip(),
        email,
        payload.get('qualification', '').strip(),
        payload.get('college_name', '').strip(),
        payload.get('branch', '').strip(),
        payload.get('graduation_year', '').strip(),
        payload.get('phone', '').strip(),
        payload.get('city', '').strip(),
    )
    existing = conn.execute('SELECT email FROM students WHERE email = ?', (email,)).fetchone()
    if existing:
        conn.execute(
            '''
            UPDATE students
            SET name = ?, qualification = ?, college_name = ?, branch = ?, graduation_year = ?, phone = ?, city = ?
            WHERE email = ?
            ''',
            (fields[0], fields[2], fields[3], fields[4], fields[5], fields[6], fields[7], email),
        )
    else:
        conn.execute(
            '''
            INSERT INTO students (name, email, qualification, college_name, branch, graduation_year, phone, city, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            (*fields, now_iso()),
        )
    ensure_progress_rows(conn, email)
    conn.commit()
    return fetch_student(conn, email)


def fetch_student(conn: sqlite3.Connection, email: str | None) -> dict | None:
    if not email:
        return None
    row = conn.execute('SELECT * FROM students WHERE email = ?', (email.lower(),)).fetchone()
    if not row:
        return None
    progress_rows = conn.execute(
        'SELECT track, progress, checkpoint_score FROM student_track_progress WHERE student_email = ?',
        (email.lower(),),
    ).fetchall()
    eligibility_rows = conn.execute(
        '''
        SELECT jobs.slug, student_job_eligibility.eligible, student_job_eligibility.last_score
        FROM student_job_eligibility
        JOIN jobs ON jobs.id = student_job_eligibility.job_id
        WHERE student_job_eligibility.student_email = ?
        ''',
        (email.lower(),),
    ).fetchall()
    certificates = conn.execute(
        'SELECT title, issued_on FROM certificates WHERE student_email = ? ORDER BY id DESC',
        (email.lower(),),
    ).fetchall()
    return {
        'name': row['name'],
        'email': row['email'],
        'qualification': row['qualification'],
        'college_name': row['college_name'],
        'branch': row['branch'],
        'graduation_year': row['graduation_year'],
        'phone': row['phone'],
        'city': row['city'],
        'resume_name': row['resume_name'],
        'resume_path': row['resume_path'],
        'progress': {item['track']: item['progress'] for item in progress_rows},
        'checkpoint_scores': {item['track']: item['checkpoint_score'] for item in progress_rows},
        'job_eligibility': {item['slug']: bool(item['eligible']) for item in eligibility_rows},
        'job_scores': {item['slug']: item['last_score'] for item in eligibility_rows},
        'certificates': [{'title': cert['title'], 'issued_on': cert['issued_on']} for cert in certificates],
    }


def fetch_published_courses(conn: sqlite3.Connection) -> list[dict]:
    return [row_to_course(row) for row in conn.execute('SELECT * FROM courses WHERE published = 1 ORDER BY id DESC').fetchall()]


def fetch_published_jobs(conn: sqlite3.Connection) -> list[dict]:
    return [row_to_job(row) for row in conn.execute('SELECT * FROM jobs WHERE published = 1 ORDER BY id DESC').fetchall()]


def fetch_all_courses(conn: sqlite3.Connection) -> list[dict]:
    return [row_to_course(row) for row in conn.execute('SELECT * FROM courses ORDER BY id DESC').fetchall()]


def fetch_all_jobs(conn: sqlite3.Connection) -> list[dict]:
    return [row_to_job(row) for row in conn.execute('SELECT * FROM jobs ORDER BY id DESC').fetchall()]


def fetch_admin_activity(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute('SELECT message FROM admin_activity ORDER BY id DESC LIMIT 8').fetchall()
    return [row['message'] for row in rows]


def recruiter_shortlist(conn: sqlite3.Connection) -> list[dict]:
    students = conn.execute('SELECT email FROM students ORDER BY created_at DESC').fetchall()
    items = []
    for row in students:
        student = fetch_student(conn, row['email'])
        progress_values = list(student['progress'].values())
        score_values = list(student['checkpoint_scores'].values())
        avg_progress = round(sum(progress_values) / max(1, len(progress_values))) if progress_values else 0
        avg_score = round(sum(score_values) / max(1, len(score_values))) if score_values else 0
        if avg_score < 60 and not student['certificates']:
            continue
        items.append({
            'name': student['name'],
            'email': student['email'],
            'qualification': student['qualification'],
            'college_name': student['college_name'],
            'average_score': avg_score,
            'progress': avg_progress,
            'certified': bool(student['certificates']),
        })
    items.sort(key=lambda item: (item['certified'], item['average_score'], item['progress']), reverse=True)
    return items[:10]


def parse_json(handler: BaseHTTPRequestHandler) -> dict:
    length = int(handler.headers.get('Content-Length', '0'))
    body = handler.rfile.read(length).decode('utf-8')
    return json.loads(body or '{}')


def parse_multipart(handler: BaseHTTPRequestHandler) -> tuple[dict, dict]:
    content_type = handler.headers.get('Content-Type', '')
    if 'boundary=' not in content_type:
        return {}, {}
    boundary = content_type.split('boundary=', 1)[1].strip().strip('"')
    length = int(handler.headers.get('Content-Length', '0'))
    data = handler.rfile.read(length)
    delimiter = ('--' + boundary).encode('utf-8')
    fields: dict[str, str] = {}
    files: dict[str, dict] = {}
    for part in data.split(delimiter):
        part = part.strip()
        if not part or part == b'--':
            continue
        headers_blob, _, body = part.partition(b'\r\n\r\n')
        headers = headers_blob.decode('utf-8', errors='ignore').split('\r\n')
        disposition = next((header for header in headers if header.lower().startswith('content-disposition')), '')
        if 'name=' not in disposition:
            continue
        name = disposition.split('name="', 1)[1].split('"', 1)[0]
        body = body.rstrip(b'\r\n')
        if 'filename=' in disposition:
            filename = disposition.split('filename="', 1)[1].split('"', 1)[0]
            content_type_header = next((header for header in headers if header.lower().startswith('content-type')), 'Content-Type: application/octet-stream')
            content_type_value = content_type_header.split(':', 1)[1].strip()
            files[name] = {'filename': filename, 'content': body, 'content_type': content_type_value}
        else:
            fields[name] = body.decode('utf-8', errors='ignore')
    return fields, files


def save_uploaded_file(directory: Path, file_info: dict) -> tuple[str, str]:
    original = Path(file_info['filename']).name or 'upload.bin'
    safe_name = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(4)}-{original}"
    target = directory / safe_name
    target.write_bytes(file_info['content'])
    return original, f'/uploads/{directory.name}/{safe_name}'


class AppHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith('/uploads/'):
            return self.serve_upload(parsed.path)
        if parsed.path in STATIC_ROUTES:
            filename, content_type = STATIC_ROUTES[parsed.path]
            return self.serve_static(filename, content_type)
        if parsed.path == '/api/student/bootstrap':
            email = parse_qs(parsed.query).get('email', [''])[0]
            return self.handle_student_bootstrap(email)
        if parsed.path == '/api/admin/bootstrap':
            return self.handle_admin_bootstrap()
        self.send_error(HTTPStatus.NOT_FOUND, 'Not Found')

    def do_POST(self) -> None:
        if self.path == '/api/student/login':
            return self.handle_student_login(parse_json(self))
        if self.path == '/api/student/progress':
            return self.handle_student_progress(parse_json(self))
        if self.path == '/api/student/test':
            return self.handle_student_test(parse_json(self))
        if self.path == '/api/student/upload-resume':
            fields, files = parse_multipart(self)
            return self.handle_resume_upload(fields, files)
        if self.path == '/api/admin/login':
            return self.handle_admin_login(parse_json(self))
        if self.path == '/api/admin/course':
            fields, files = parse_multipart(self)
            return self.handle_admin_course(fields, files)
        if self.path == '/api/admin/job':
            return self.handle_admin_job(parse_json(self))
        if self.path == '/api/admin/course/delete':
            return self.handle_admin_course_delete(parse_json(self))
        if self.path == '/api/admin/job/delete':
            return self.handle_admin_job_delete(parse_json(self))
        if self.path == '/api/admin/test-rule':
            return self.handle_admin_test_rule(parse_json(self))
        self.send_error(HTTPStatus.NOT_FOUND, 'Not Found')

    def handle_student_bootstrap(self, email: str) -> None:
        with DB_LOCK:
            conn = get_connection()
            self.send_json({
                'student': fetch_student(conn, email),
                'courses': fetch_published_courses(conn),
                'jobs': fetch_published_jobs(conn),
                'tests': fetch_tests(conn, public=True),
                'recruiter_shortlist': recruiter_shortlist(conn),
            })

    def handle_admin_bootstrap(self) -> None:
        with DB_LOCK:
            conn = get_connection()
            self.send_json({
                'courses': fetch_all_courses(conn),
                'jobs': fetch_all_jobs(conn),
                'tests': fetch_tests(conn, public=True),
                'admin_activity': fetch_admin_activity(conn),
            })

    def handle_student_login(self, payload: dict) -> None:
        with DB_LOCK:
            conn = get_connection()
            student = create_or_update_student(conn, payload)
            persist_database()
            self.send_json({'student': student})

    def handle_student_progress(self, payload: dict) -> None:
        email = payload.get('email', '').strip().lower()
        track = payload.get('track', '').strip()
        increment = int(payload.get('increment', 0))
        with DB_LOCK:
            conn = get_connection()
            ensure_progress_rows(conn, email)
            current = conn.execute('SELECT progress FROM student_track_progress WHERE student_email = ? AND track = ?', (email, track)).fetchone()
            progress = min(100, (current['progress'] if current else 0) + increment)
            conn.execute('UPDATE student_track_progress SET progress = ? WHERE student_email = ? AND track = ?', (progress, email, track))
            conn.commit()
            persist_database()
            self.send_json({'student': fetch_student(conn, email)})

    def handle_student_test(self, payload: dict) -> None:
        email = payload.get('email', '').strip().lower()
        test_key = payload.get('test_key', '').strip()
        answers = payload.get('answers', [])
        job_slug = payload.get('job_slug')
        with DB_LOCK:
            conn = get_connection()
            row = conn.execute('SELECT label, pass_mark, questions_json FROM tests WHERE test_key = ?', (test_key,)).fetchone()
            questions = json.loads(row['questions_json'])
            score_raw = sum(1 for index, question in enumerate(questions) if index < len(answers) and answers[index] == question['answer'])
            percentage = round((score_raw / len(questions)) * 100) if questions else 0
            passed = score_raw >= row['pass_mark']
            ensure_progress_rows(conn, email)
            conn.execute(
                'UPDATE student_track_progress SET checkpoint_score = ? WHERE student_email = ? AND track = ?',
                (percentage, email, test_key),
            )
            if job_slug:
                job = conn.execute('SELECT id FROM jobs WHERE slug = ?', (job_slug,)).fetchone()
                if job:
                    conn.execute(
                        'INSERT OR REPLACE INTO student_job_eligibility (student_email, job_id, eligible, last_score) VALUES (?, ?, ?, ?)',
                        (email, job['id'], int(passed), percentage),
                    )
            if passed and percentage >= 80:
                title = f"{row['label']} Certificate"
                existing = conn.execute('SELECT id FROM certificates WHERE student_email = ? AND title = ?', (email, title)).fetchone()
                if not existing:
                    conn.execute('INSERT INTO certificates (student_email, title, issued_on) VALUES (?, ?, ?)', (email, title, datetime.utcnow().date().isoformat()))
            conn.commit()
            persist_database()
            self.send_json({'student': fetch_student(conn, email), 'score': percentage, 'passed': passed})

    def handle_resume_upload(self, fields: dict, files: dict) -> None:
        email = fields.get('email', '').strip().lower()
        resume = files.get('resume')
        if not email or not resume:
            return self.send_json({'message': 'Resume upload requires student email and file.'}, status=HTTPStatus.BAD_REQUEST)
        with DB_LOCK:
            conn = get_connection()
            student = fetch_student(conn, email)
            if not student:
                return self.send_json({'message': 'Student not found. Please register first.'}, status=HTTPStatus.BAD_REQUEST)
            original_name, saved_path = save_uploaded_file(RESUME_DIR, resume)
            conn.execute('UPDATE students SET resume_name = ?, resume_path = ? WHERE email = ?', (original_name, saved_path, email))
            conn.commit()
            persist_database()
            self.send_json({'student': fetch_student(conn, email), 'message': 'Resume uploaded successfully.'})

    def handle_admin_login(self, payload: dict) -> None:
        email = payload.get('email', '').strip().lower()
        password = payload.get('password', '')
        with DB_LOCK:
            conn = get_connection()
            admin = conn.execute('SELECT * FROM admins WHERE email = ?', (email,)).fetchone()
            if not admin or not verify_password(password, admin['password_hash']):
                return self.send_json({'message': 'Invalid admin credentials.'}, status=HTTPStatus.UNAUTHORIZED)
            self.send_json({'admin': {'email': admin['email'], 'name': admin['name']}})

    def handle_admin_course(self, fields: dict, files: dict) -> None:
        required = ['title', 'track', 'level', 'videos', 'checkpoint_after', 'topics', 'description']
        if any(not fields.get(key, '').strip() for key in required):
            return self.send_json({'message': 'Please fill all course fields.'}, status=HTTPStatus.BAD_REQUEST)
        video_name = ''
        video_path = ''
        if files.get('video'):
            video_name, video_path = save_uploaded_file(VIDEO_DIR, files['video'])
        edit_slug = fields.get('edit_slug', '').strip()
        slug = edit_slug or slugify(fields['title'])
        with DB_LOCK:
            conn = get_connection()
            existing = conn.execute('SELECT * FROM courses WHERE slug = ?', (slug,)).fetchone()
            if existing and not edit_slug:
                slug = f"{slug}-{secrets.token_hex(3)}"
            if existing and edit_slug:
                if not video_name:
                    video_name = existing['video_name']
                    video_path = existing['video_path']
                conn.execute(
                    '''
                    UPDATE courses
                    SET title = ?, track = ?, level = ?, videos = ?, checkpoint_after = ?, topics_json = ?, description = ?, video_name = ?, video_path = ?, published = 1
                    WHERE slug = ?
                    ''',
                    (
                        fields['title'].strip(),
                        fields['track'].strip().lower(),
                        fields['level'].strip(),
                        int(fields['videos']),
                        int(fields['checkpoint_after']),
                        json.dumps([item.strip() for item in fields['topics'].split(',') if item.strip()]),
                        fields['description'].strip(),
                        video_name,
                        video_path,
                        slug,
                    ),
                )
                activity = f'Course "{fields["title"].strip()}" updated by admin.'
            else:
                conn.execute(
                    '''
                    INSERT INTO courses (slug, title, track, level, videos, checkpoint_after, topics_json, description, video_name, video_path, published, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    ''',
                    (
                        slug,
                        fields['title'].strip(),
                        fields['track'].strip().lower(),
                        fields['level'].strip(),
                        int(fields['videos']),
                        int(fields['checkpoint_after']),
                        json.dumps([item.strip() for item in fields['topics'].split(',') if item.strip()]),
                        fields['description'].strip(),
                        video_name,
                        video_path,
                        now_iso(),
                    ),
                )
                activity = f'Course "{fields["title"].strip()}" published by admin.'
            conn.execute('INSERT INTO admin_activity (message, created_at) VALUES (?, ?)', (activity, now_iso()))
            conn.commit()
            persist_database()
            self.send_json({'courses': fetch_all_courses(conn), 'admin_activity': fetch_admin_activity(conn)})

    def handle_admin_job(self, payload: dict) -> None:
        required = ['title', 'company', 'location', 'type', 'track', 'salary', 'skills', 'apply_url']
        if any(not payload.get(key, '').strip() for key in required):
            return self.send_json({'message': 'Please fill all job fields.'}, status=HTTPStatus.BAD_REQUEST)
        edit_slug = payload.get('edit_slug', '').strip()
        slug = edit_slug or slugify(payload['title'])
        with DB_LOCK:
            conn = get_connection()
            existing = conn.execute('SELECT * FROM jobs WHERE slug = ?', (slug,)).fetchone()
            if existing and not edit_slug:
                slug = f"{slug}-{secrets.token_hex(3)}"
            if existing and edit_slug:
                conn.execute(
                    '''
                    UPDATE jobs
                    SET title = ?, company = ?, location = ?, type = ?, track = ?, salary = ?, skills_json = ?, apply_url = ?, published = 1
                    WHERE slug = ?
                    ''',
                    (
                        payload['title'].strip(),
                        payload['company'].strip(),
                        payload['location'].strip(),
                        payload['type'].strip(),
                        payload['track'].strip().lower(),
                        payload['salary'].strip(),
                        json.dumps([item.strip() for item in payload['skills'].split(',') if item.strip()]),
                        payload['apply_url'].strip(),
                        slug,
                    ),
                )
                job_id = existing['id']
                activity = f'Job "{payload["title"].strip()}" updated by admin.'
            else:
                cursor = conn.execute(
                    '''
                    INSERT INTO jobs (slug, title, company, location, type, track, salary, skills_json, apply_url, published, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    ''',
                    (
                        slug,
                        payload['title'].strip(),
                        payload['company'].strip(),
                        payload['location'].strip(),
                        payload['type'].strip(),
                        payload['track'].strip().lower(),
                        payload['salary'].strip(),
                        json.dumps([item.strip() for item in payload['skills'].split(',') if item.strip()]),
                        payload['apply_url'].strip(),
                        now_iso(),
                    ),
                )
                job_id = cursor.lastrowid
                activity = f'Job "{payload["title"].strip()}" published by admin.'
            student_rows = conn.execute('SELECT email FROM students').fetchall()
            for student in student_rows:
                conn.execute('INSERT OR IGNORE INTO student_job_eligibility (student_email, job_id, eligible, last_score) VALUES (?, ?, 0, 0)', (student['email'], job_id))
            conn.execute('INSERT INTO admin_activity (message, created_at) VALUES (?, ?)', (activity, now_iso()))
            conn.commit()
            persist_database()
            self.send_json({'jobs': fetch_all_jobs(conn), 'admin_activity': fetch_admin_activity(conn)})

    def handle_admin_course_delete(self, payload: dict) -> None:
        slug = payload.get('slug', '').strip()
        with DB_LOCK:
            conn = get_connection()
            course = conn.execute('SELECT title FROM courses WHERE slug = ?', (slug,)).fetchone()
            if not course:
                return self.send_json({'message': 'Course not found.'}, status=HTTPStatus.BAD_REQUEST)
            conn.execute('DELETE FROM courses WHERE slug = ?', (slug,))
            conn.execute('INSERT INTO admin_activity (message, created_at) VALUES (?, ?)', (f'Course "{course["title"]}" deleted by admin.', now_iso()))
            conn.commit()
            persist_database()
            self.send_json({'courses': fetch_all_courses(conn), 'admin_activity': fetch_admin_activity(conn)})

    def handle_admin_job_delete(self, payload: dict) -> None:
        slug = payload.get('slug', '').strip()
        with DB_LOCK:
            conn = get_connection()
            job = conn.execute('SELECT id, title FROM jobs WHERE slug = ?', (slug,)).fetchone()
            if not job:
                return self.send_json({'message': 'Job not found.'}, status=HTTPStatus.BAD_REQUEST)
            conn.execute('DELETE FROM student_job_eligibility WHERE job_id = ?', (job['id'],))
            conn.execute('DELETE FROM jobs WHERE slug = ?', (slug,))
            conn.execute('INSERT INTO admin_activity (message, created_at) VALUES (?, ?)', (f'Job "{job["title"]}" deleted by admin.', now_iso()))
            conn.commit()
            persist_database()
            self.send_json({'jobs': fetch_all_jobs(conn), 'admin_activity': fetch_admin_activity(conn)})

    def handle_admin_test_rule(self, payload: dict) -> None:
        test_key = payload.get('test_key', '').strip().lower()
        pass_mark = int(payload.get('pass_mark', 0))
        with DB_LOCK:
            conn = get_connection()
            existing = conn.execute('SELECT label FROM tests WHERE test_key = ?', (test_key,)).fetchone()
            if not existing:
                return self.send_json({'message': 'Test key not found.'}, status=HTTPStatus.BAD_REQUEST)
            conn.execute('UPDATE tests SET pass_mark = ? WHERE test_key = ?', (pass_mark, test_key))
            conn.execute('INSERT INTO admin_activity (message, created_at) VALUES (?, ?)', (f'{existing["label"]} pass mark updated to {pass_mark}.', now_iso()))
            conn.commit()
            persist_database()
            self.send_json({'tests': fetch_tests(conn, public=True), 'admin_activity': fetch_admin_activity(conn)})

    def serve_static(self, filename: str, content_type: str) -> None:
        path = ROOT / filename
        if not path.exists():
            return self.send_error(HTTPStatus.NOT_FOUND, 'Not Found')
        body = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_upload(self, request_path: str) -> None:
        relative = request_path.removeprefix('/uploads/')
        file_path = UPLOADS_DIR / relative
        if not file_path.exists() or not file_path.is_file():
            return self.send_error(HTTPStatus.NOT_FOUND, 'Not Found')
        content_type = mimetypes.guess_type(file_path.name)[0] or 'application/octet-stream'
        body = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    init_db()
    server = ThreadingHTTPServer((HOST, PORT), AppHandler)
    print(f'TechVault Pro running at http://127.0.0.1:{PORT}')
    print(f'Also binded on {HOST}:{PORT} for LAN/browser publishing when firewall allows it.')
    server.serve_forever()


init_db()


if __name__ == '__main__':
    main()
