BEGIN TRANSACTION;
CREATE TABLE admin_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
INSERT INTO "admin_activity" VALUES(1,'Course "Java Basics" published by admin.','2026-04-01T11:58:41');
INSERT INTO "admin_activity" VALUES(2,'Job "Junior Python Developer" published by admin.','2026-04-01T11:58:41');
INSERT INTO "admin_activity" VALUES(3,'Course "Java Advanced" published by admin.','2026-04-01T12:11:00');
INSERT INTO "admin_activity" VALUES(4,'Course "Java Advanced Updated" updated by admin.','2026-04-01T12:11:00');
INSERT INTO "admin_activity" VALUES(5,'Course "Java Advanced Updated" deleted by admin.','2026-04-01T12:11:00');
CREATE TABLE admins (
                email TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
INSERT INTO "admins" VALUES('admin@techvaultpro.local','TechVault Admin','cde12fc3b7410f5976610b200a0265a8$db481fd0e9ed402e4499b3d839b32e6de8b62c7ca8f29de9e4802bc8954b5d50','2026-04-01T11:57:05');
CREATE TABLE certificates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_email TEXT NOT NULL,
                title TEXT NOT NULL,
                issued_on TEXT NOT NULL
            );
CREATE TABLE courses (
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
INSERT INTO "courses" VALUES(1,'java-basics','Java Basics','java','Beginner',6,3,'["Java", "OOP"]','Starter Java path','','',1,'2026-04-01T11:58:41');
CREATE TABLE jobs (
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
INSERT INTO "jobs" VALUES(1,'junior-python-developer','Junior Python Developer','Demo Labs','Chennai','Fresher','python','4 LPA','["Python", "SQL"]','https://example.com/apply/python',1,'2026-04-01T11:58:41');
CREATE TABLE student_job_eligibility (
                student_email TEXT NOT NULL,
                job_id INTEGER NOT NULL,
                eligible INTEGER NOT NULL DEFAULT 0,
                last_score INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (student_email, job_id)
            );
INSERT INTO "student_job_eligibility" VALUES('kavana@example.com',1,0,0);
CREATE TABLE student_track_progress (
                student_email TEXT NOT NULL,
                track TEXT NOT NULL,
                progress INTEGER NOT NULL DEFAULT 0,
                checkpoint_score INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (student_email, track)
            );
INSERT INTO "student_track_progress" VALUES('kavana@example.com','backend',0,0);
INSERT INTO "student_track_progress" VALUES('kavana@example.com','java',0,0);
INSERT INTO "student_track_progress" VALUES('kavana@example.com','python',0,0);
CREATE TABLE students (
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
INSERT INTO "students" VALUES('kavana@example.com','Kavana','B.Tech','ABC College','CSE','2026','9000000000','Chennai','','','2026-04-01T11:57:05');
CREATE TABLE tests (
                test_key TEXT PRIMARY KEY,
                label TEXT NOT NULL,
                pass_mark INTEGER NOT NULL,
                questions_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
INSERT INTO "tests" VALUES('java','Java Screening Test',2,'[{"question": "Which concept allows a Java class to inherit features from another class?", "options": ["Inheritance", "Compilation", "Deployment"], "answer": "Inheritance"}, {"question": "Which keyword is used to create an object in Java?", "options": ["make", "new", "object"], "answer": "new"}, {"question": "Which is important for fresher Java roles?", "options": ["OOP basics", "Only Photoshop", "Only blogging"], "answer": "OOP basics"}]','2026-04-01T11:57:05');
INSERT INTO "tests" VALUES('python','Python Screening Test',2,'[{"question": "Which keyword creates a function in Python?", "options": ["def", "fn", "create"], "answer": "def"}, {"question": "Which data type stores a list of items?", "options": ["list", "route", "class"], "answer": "list"}, {"question": "Which skill matters for a Python support role?", "options": ["Scripting basics", "Only poster design", "Only sales calls"], "answer": "Scripting basics"}]','2026-04-01T11:57:05');
INSERT INTO "tests" VALUES('backend','Backend Developer Test',2,'[{"question": "What is a REST API used for?", "options": ["Service communication", "Video rendering only", "Photo editing"], "answer": "Service communication"}, {"question": "Which Java framework is common for backend APIs?", "options": ["Spring Boot", "Bootstrap", "Figma"], "answer": "Spring Boot"}, {"question": "What matters in backend development?", "options": ["Scalability and debugging", "Only color theory", "Only reels editing"], "answer": "Scalability and debugging"}]','2026-04-01T11:57:05');
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('courses',2);
INSERT INTO "sqlite_sequence" VALUES('admin_activity',5);
INSERT INTO "sqlite_sequence" VALUES('jobs',1);
COMMIT;