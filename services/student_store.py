"""SQLite persistence for student accounts, practice, and learning profiles."""

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import uuid
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,30}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PASSWORD_SCRYPT_N = 2**14


class RegistrationError(ValueError):
    """A registration field is invalid or already in use."""


class PracticeNotFoundError(LookupError):
    """A practice session does not belong to the requested student."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _default_learning_preferences() -> dict:
    return {
        "understands_after_first_hint": {"successes": 0, "sessions": 0},
        "needs_multiple_hints": {"sessions": 0, "total_sessions": 0},
        "worked_examples": {"helpful": 0, "not_helpful": 0, "responses": 0},
        "visual_explanations": {"helpful": 0, "not_helpful": 0, "responses": 0},
        "simpler_language": {"helpful": 0, "not_helpful": 0, "responses": 0},
        "independent_corrections": 0,
    }


def _initial_understanding(result: dict) -> str:
    validation = result.get("validation", {})
    if result.get("needs_confirmation") or not validation.get("first_error_step"):
        return "NOT_ASSESSED"
    return "PARTIALLY_CONFUSED"


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=PASSWORD_SCRYPT_N,
        r=8,
        p=1,
        dklen=64,
        maxmem=64 * 1024 * 1024,
    )
    return "$".join(
        (
            "scrypt",
            str(PASSWORD_SCRYPT_N),
            "8",
            "1",
            salt.hex(),
            digest.hex(),
        )
    )


def _verify_password(password: str, encoded_hash: str) -> bool:
    if len(password) > 128:
        return False
    try:
        algorithm, n, r, p, salt_hex, digest_hex = encoded_hash.split("$")
        if algorithm != "scrypt":
            return False
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
            maxmem=64 * 1024 * 1024,
        )
    except (ValueError, TypeError, UnicodeEncodeError):
        return False
    return hmac.compare_digest(actual, expected)


class StudentStore:
    """Small repository with per-operation SQLite connections and user-scoped reads."""

    def __init__(self, path: str | Path | None = None):
        configured_path = path or os.getenv("MATHMIND_DB_PATH")
        self.path = Path(configured_path) if configured_path else PROJECT_ROOT / "data" / "mathmind.sqlite3"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        return connection

    @contextmanager
    def _connection(self):
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY,
                    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    full_name TEXT NOT NULL DEFAULT '',
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS student_profiles (
                    user_id INTEGER PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
                    grade TEXT NOT NULL DEFAULT 'Class 10',
                    questions_attempted INTEGER NOT NULL DEFAULT 0,
                    mistakes_identified INTEGER NOT NULL DEFAULT 0,
                    independent_corrections INTEGER NOT NULL DEFAULT 0,
                    hint_usage INTEGER NOT NULL DEFAULT 0,
                    topics_json TEXT NOT NULL DEFAULT '{}',
                    misconceptions_json TEXT NOT NULL DEFAULT '{}',
                    understanding_json TEXT NOT NULL DEFAULT '{}',
                    learning_preferences_json TEXT NOT NULL DEFAULT '{}',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS practice_sessions (
                    id TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    question TEXT NOT NULL,
                    image_bytes BLOB,
                    image_mime TEXT,
                    steps_json TEXT NOT NULL,
                    analysis_json TEXT NOT NULL,
                    topic TEXT NOT NULL DEFAULT '',
                    error_category TEXT NOT NULL DEFAULT '',
                    first_error_step INTEGER,
                    hints_used INTEGER NOT NULL DEFAULT 0,
                    tutor_interactions INTEGER NOT NULL DEFAULT 0,
                    understanding TEXT NOT NULL DEFAULT 'NOT_ASSESSED',
                    independent_correction INTEGER NOT NULL DEFAULT 0,
                    first_hint_success INTEGER NOT NULL DEFAULT 0,
                    required_multiple_hints INTEGER NOT NULL DEFAULT 0,
                    feedback_json TEXT NOT NULL DEFAULT '{}',
                    tutor_state_json TEXT NOT NULL DEFAULT '{}'
                );
                CREATE INDEX IF NOT EXISTS practice_user_created_idx
                    ON practice_sessions(user_id, created_at DESC);
                CREATE TABLE IF NOT EXISTS tutor_events (
                    id INTEGER PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    practice_id TEXT NOT NULL REFERENCES practice_sessions(id) ON DELETE CASCADE,
                    role TEXT NOT NULL CHECK (role IN ('tutor', 'student')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS tutor_practice_idx
                    ON tutor_events(user_id, practice_id, id);
                """
            )
            student_columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(students)")
            }
            if "full_name" not in student_columns:
                connection.execute(
                    "ALTER TABLE students ADD COLUMN full_name TEXT NOT NULL DEFAULT ''"
                )
                connection.execute("UPDATE students SET full_name=username WHERE full_name=''")

    def register_student(
        self,
        username: str,
        email: str,
        password: str,
        confirm_password: str,
        grade: str = "Class 10",
        full_name: str = "",
    ) -> dict:
        full_name = full_name.strip() or username.strip()
        username = username.strip()
        email = email.strip().lower()
        if not 1 <= len(full_name) <= 80:
            raise RegistrationError("Enter your full name (up to 80 characters).")
        if not USERNAME_PATTERN.fullmatch(username):
            raise RegistrationError("Use 3–30 letters, numbers, or underscores for your username.")
        if not EMAIL_PATTERN.fullmatch(email) or len(email) > 254:
            raise RegistrationError("Enter a valid email address.")
        if len(password) < 10 or len(password) > 128:
            raise RegistrationError("Use a password between 10 and 128 characters.")
        if password != confirm_password:
            raise RegistrationError("The passwords do not match.")
        if grade not in {f"Class {number}" for number in range(1, 13)}:
            raise RegistrationError("Choose a valid class from Class 1 to Class 12.")

        created_at = _now()
        try:
            with self._connection() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO students (username,email,full_name,password_hash,created_at)
                    VALUES (?,?,?,?,?)
                    """,
                    (username, email, full_name, _hash_password(password), created_at),
                )
                user_id = cursor.lastrowid
                connection.execute(
                    """
                    INSERT INTO student_profiles
                    (user_id,grade,learning_preferences_json,updated_at) VALUES (?,?,?,?)
                    """,
                    (
                        user_id,
                        grade,
                        json.dumps(_default_learning_preferences()),
                        created_at,
                    ),
                )
        except sqlite3.IntegrityError as exc:
            raise RegistrationError("That username or email address is already registered.") from exc
        return self.get_student(user_id)

    def authenticate(self, identifier: str, password: str) -> dict | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT id, username, email, full_name, password_hash, created_at
                FROM students
                WHERE username = ? COLLATE NOCASE OR email = ? COLLATE NOCASE
                """,
                (identifier.strip(), identifier.strip()),
            ).fetchone()
        if not row or not _verify_password(password, row["password_hash"]):
            return None
        return self._student_dict(row)

    @staticmethod
    def _student_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "username": row["username"],
            "email": row["email"],
            "full_name": row["full_name"] or row["username"],
            "created_at": row["created_at"],
        }

    def get_student(self, user_id: int) -> dict | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT id,username,email,full_name,created_at FROM students WHERE id=?",
                (user_id,),
            ).fetchone()
        return self._student_dict(row) if row else None

    def get_profile(self, user_id: int) -> dict | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT s.id,s.username,s.email,s.full_name,s.created_at,p.grade,p.questions_attempted,
                       p.mistakes_identified,p.independent_corrections,p.hint_usage,
                       p.topics_json,p.misconceptions_json,p.understanding_json,
                       p.learning_preferences_json,p.updated_at
                FROM students s JOIN student_profiles p ON p.user_id=s.id
                WHERE s.id=?
                """,
                (user_id,),
            ).fetchone()
        if not row:
            return None
        profile = dict(row)
        for column, key in (
            ("topics_json", "topics"),
            ("misconceptions_json", "misconceptions"),
            ("understanding_json", "understanding_progress"),
            ("learning_preferences_json", "learning_preferences"),
        ):
            profile[key] = json.loads(profile.pop(column))
        if not profile["learning_preferences"]:
            profile["learning_preferences"] = _default_learning_preferences()
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT topic,analysis_json,independent_correction
                FROM practice_sessions WHERE user_id=?
                """,
                (user_id,),
            ).fetchall()
        topic_progress: dict[str, dict[str, int]] = {}
        for practice in rows:
            topic = practice["topic"] or "General mathematics"
            progress = topic_progress.setdefault(
                topic,
                {"sessions": 0, "checked_steps": 0, "correct_steps": 0, "independent_corrections": 0},
            )
            progress["sessions"] += 1
            progress["independent_corrections"] += bool(practice["independent_correction"])
            analysis = json.loads(practice["analysis_json"])
            for check in analysis.get("validation", {}).get("checks", []):
                if check.get("status") in {"correct", "incorrect"}:
                    progress["checked_steps"] += 1
                    progress["correct_steps"] += check["status"] == "correct"
        for progress in topic_progress.values():
            progress["step_accuracy"] = (
                round(progress["correct_steps"] / progress["checked_steps"] * 100)
                if progress["checked_steps"]
                else 0
            )
        profile["topic_progress"] = topic_progress
        return profile

    def update_student(
        self, user_id: int, full_name: str, email: str, grade: str
    ) -> dict:
        full_name = full_name.strip()
        email = email.strip().lower()
        if not 1 <= len(full_name) <= 80:
            raise RegistrationError("Enter your full name (up to 80 characters).")
        if not EMAIL_PATTERN.fullmatch(email) or len(email) > 254:
            raise RegistrationError("Enter a valid email address.")
        if grade not in {f"Class {number}" for number in range(1, 13)}:
            raise RegistrationError("Choose a valid class from Class 1 to Class 12.")
        try:
            with self._connection() as connection:
                cursor = connection.execute(
                    "UPDATE students SET full_name=?,email=? WHERE id=?",
                    (full_name, email, user_id),
                )
                if not cursor.rowcount:
                    raise RegistrationError("Student account was not found.")
                connection.execute(
                    "UPDATE student_profiles SET grade=?,updated_at=? WHERE user_id=?",
                    (grade, _now(), user_id),
                )
        except sqlite3.IntegrityError as exc:
            raise RegistrationError("That email address is already registered.") from exc
        student = self.get_student(user_id)
        if student is None:
            raise RegistrationError("Student account was not found.")
        return student

    def save_practice(
        self,
        user_id: int,
        result: dict,
        image_bytes: bytes | None = None,
        image_mime: str = "",
    ) -> str:
        validation = result.get("validation", {})
        vision = result.get("vision") or {}
        practice_id = str(uuid.uuid4())
        topic = str(
            vision.get("topic") or validation.get("error_category") or "General mathematics"
        )
        analysis_result = dict(result)
        analysis_result.pop("image_bytes", None)
        created_at = _now()
        with self._connection() as connection:
            user = connection.execute("SELECT id FROM students WHERE id=?", (user_id,)).fetchone()
            if not user:
                raise PracticeNotFoundError("Student account was not found.")
            connection.execute(
                """
                INSERT INTO practice_sessions
                (id,user_id,created_at,question,image_bytes,image_mime,steps_json,analysis_json,
                 topic,error_category,first_error_step)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    practice_id,
                    user_id,
                    created_at,
                    str(result.get("question", "")),
                    image_bytes,
                    image_mime,
                    json.dumps(result.get("steps", [])),
                    json.dumps(analysis_result, ensure_ascii=False),
                    topic,
                    str(validation.get("error_category") or ""),
                    validation.get("first_error_step"),
                ),
            )
            connection.execute(
                "UPDATE practice_sessions SET understanding=? WHERE id=? AND user_id=?",
                (_initial_understanding(result), practice_id, user_id),
            )
            self._refresh_profile(connection, user_id)
        return practice_id

    @staticmethod
    def _practice_dict(row: sqlite3.Row) -> dict:
        record = dict(row)
        record["steps"] = json.loads(record.pop("steps_json"))
        record["analysis"] = json.loads(record.pop("analysis_json"))
        record["feedback"] = json.loads(record.pop("feedback_json"))
        record["tutor_state"] = json.loads(record.pop("tutor_state_json"))
        record["independent_correction"] = bool(record["independent_correction"])
        record["first_hint_success"] = bool(record["first_hint_success"])
        record["required_multiple_hints"] = bool(record["required_multiple_hints"])
        return record

    def list_practices(self, user_id: int, limit: int | None = None) -> list[dict]:
        sql = "SELECT * FROM practice_sessions WHERE user_id=? ORDER BY created_at DESC"
        params: tuple = (user_id,)
        if limit is not None:
            sql += " LIMIT ?"
            params = (user_id, limit)
        with self._connection() as connection:
            rows = connection.execute(sql, params).fetchall()
        return [self._practice_dict(row) for row in rows]

    def get_practice(self, user_id: int, practice_id: str) -> dict | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM practice_sessions WHERE id=? AND user_id=?",
                (practice_id, user_id),
            ).fetchone()
        return self._practice_dict(row) if row else None

    def update_practice(
        self,
        user_id: int,
        practice_id: str,
        *,
        result: dict | None = None,
        hints_used: int | None = None,
        tutor_interactions: int | None = None,
        understanding: str | None = None,
        independent_correction: bool | None = None,
        first_hint_success: bool | None = None,
        required_multiple_hints: bool | None = None,
        feedback: dict | None = None,
        tutor_state: dict | None = None,
    ) -> None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM practice_sessions WHERE id=? AND user_id=?",
                (practice_id, user_id),
            ).fetchone()
            if not row:
                raise PracticeNotFoundError("Practice session was not found.")
            current = self._practice_dict(row)
            analysis = result if result is not None else current["analysis"]
            validation = analysis.get("validation", {})
            vision = analysis.get("vision") or {}
            next_understanding = (
                understanding
                if understanding is not None
                else current["understanding"]
                if result is None
                else _initial_understanding(result)
            )
            values = (
                str(analysis.get("question", "")),
                json.dumps(analysis.get("steps", [])),
                json.dumps(analysis, ensure_ascii=False),
                str(
                    vision.get("topic")
                    or validation.get("error_category")
                    or current["topic"]
                    or "General mathematics"
                ),
                str(validation.get("error_category") or ""),
                validation.get("first_error_step"),
                max(0, hints_used if hints_used is not None else current["hints_used"]),
                max(
                    0,
                    tutor_interactions
                    if tutor_interactions is not None
                    else current["tutor_interactions"],
                ),
                next_understanding,
                int(
                    independent_correction
                    if independent_correction is not None
                    else current["independent_correction"]
                ),
                int(first_hint_success if first_hint_success is not None else current["first_hint_success"]),
                int(
                    required_multiple_hints
                    if required_multiple_hints is not None
                    else current["required_multiple_hints"]
                ),
                json.dumps(feedback if feedback is not None else current["feedback"]),
                json.dumps(tutor_state if tutor_state is not None else current["tutor_state"]),
                practice_id,
                user_id,
            )
            connection.execute(
                """
                UPDATE practice_sessions
                SET question=?,steps_json=?,analysis_json=?,topic=?,error_category=?,
                    first_error_step=?,hints_used=?,tutor_interactions=?,understanding=?,independent_correction=?,
                    first_hint_success=?,required_multiple_hints=?,feedback_json=?,tutor_state_json=?
                WHERE id=? AND user_id=?
                """,
                values,
            )
            self._refresh_profile(connection, user_id)

    def add_tutor_event(
        self, user_id: int, practice_id: str, role: str, content: str
    ) -> None:
        if role not in {"tutor", "student"}:
            raise ValueError("Tutor event role must be tutor or student.")
        with self._connection() as connection:
            practice = connection.execute(
                "SELECT id FROM practice_sessions WHERE id=? AND user_id=?",
                (practice_id, user_id),
            ).fetchone()
            if not practice:
                raise PracticeNotFoundError("Practice session was not found.")
            connection.execute(
                "INSERT INTO tutor_events (user_id,practice_id,role,content,created_at) VALUES (?,?,?,?,?)",
                (user_id, practice_id, role, content, _now()),
            )

    def get_tutor_events(self, user_id: int, practice_id: str) -> list[tuple[str, str]]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT role,content FROM tutor_events
                WHERE user_id=? AND practice_id=? ORDER BY id
                """,
                (user_id, practice_id),
            ).fetchall()
        return [(row["role"], row["content"]) for row in rows]

    def save_feedback(
        self, user_id: int, practice_id: str, feedback: dict[str, bool]
    ) -> None:
        record = self.get_practice(user_id, practice_id)
        if not record:
            raise PracticeNotFoundError("Practice session was not found.")
        sanitized = {
            key: bool(value)
            for key, value in feedback.items()
            if key in {"worked_examples", "visual_explanations", "simpler_language"}
        }
        self.update_practice(user_id, practice_id, feedback=sanitized)

    @staticmethod
    def _refresh_profile(connection: sqlite3.Connection, user_id: int) -> None:
        sessions = connection.execute(
            """
            SELECT topic,error_category,first_error_step,understanding,hints_used,tutor_interactions,independent_correction,
                   first_hint_success,required_multiple_hints,feedback_json
            FROM practice_sessions WHERE user_id=?
            """,
            (user_id,),
        ).fetchall()
        topics = Counter(row["topic"] for row in sessions if row["topic"])
        misconceptions = Counter(row["error_category"] for row in sessions if row["error_category"])
        understanding = Counter(row["understanding"] for row in sessions)
        feedback_totals = {
            key: {"helpful": 0, "not_helpful": 0, "responses": 0}
            for key in ("worked_examples", "visual_explanations", "simpler_language")
        }
        for row in sessions:
            feedback = json.loads(row["feedback_json"])
            for key, value in feedback.items():
                if key in feedback_totals:
                    feedback_totals[key]["responses"] += 1
                    feedback_totals[key]["helpful" if value else "not_helpful"] += 1
        observed_sessions = [row for row in sessions if row["tutor_interactions"] > 0]
        preferences = {
            "understands_after_first_hint": {
                "successes": sum(bool(row["first_hint_success"]) for row in observed_sessions),
                "sessions": len(observed_sessions),
            },
            "needs_multiple_hints": {
                "sessions": sum(bool(row["required_multiple_hints"]) for row in observed_sessions),
                "total_sessions": len(observed_sessions),
            },
            **feedback_totals,
            "independent_corrections": sum(bool(row["independent_correction"]) for row in sessions),
        }
        connection.execute(
            """
            UPDATE student_profiles
            SET questions_attempted=?,mistakes_identified=?,independent_corrections=?,hint_usage=?,
                topics_json=?,misconceptions_json=?,understanding_json=?,
                learning_preferences_json=?,updated_at=?
            WHERE user_id=?
            """,
            (
                len(sessions),
                sum(bool(row["first_error_step"]) for row in sessions),
                sum(bool(row["independent_correction"]) for row in sessions),
                sum(int(row["hints_used"]) for row in sessions),
                json.dumps(dict(topics)),
                json.dumps(dict(misconceptions)),
                json.dumps(dict(understanding)),
                json.dumps(preferences),
                _now(),
                user_id,
            ),
        )
