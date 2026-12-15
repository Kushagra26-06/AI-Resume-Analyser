import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "resume_analyser.db"
SESSION_SECRET = os.getenv("SESSION_SECRET", "dev-secret-change-me")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                overall_score REAL NOT NULL,
                verdict TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
            """
        )
        conn.commit()


def _hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        salt, _ = stored.split("$", 1)
        return hmac.compare_digest(_hash_password(password, salt), stored)
    except ValueError:
        return False


def create_session_token(user_id: int, email: str) -> str:
    payload = f"{user_id}:{email}"
    sig = hmac.new(SESSION_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}:{sig}"


def verify_session_token(token: str | None) -> dict | None:
    if not token:
        return None
    parts = token.split(":")
    if len(parts) != 3:
        return None
    user_id_str, email, sig = parts
    expected = hmac.new(
        SESSION_SECRET.encode("utf-8"),
        f"{user_id_str}:{email}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        return {"id": int(user_id_str), "email": email}
    except ValueError:
        return None


def create_user(email: str, password: str) -> dict:
    email_clean = email.strip().lower()
    if "@" not in email_clean or len(password) < 6:
        raise ValueError("Provide a valid email and a password of at least 6 characters.")
    pw_hash = _hash_password(password)
    try:
        with get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (email_clean, pw_hash),
            )
            conn.commit()
            return {"id": cur.lastrowid, "email": email_clean}
    except sqlite3.IntegrityError as exc:
        raise ValueError("An account with this email already exists.") from exc


def authenticate_user(email: str, password: str) -> dict:
    email_clean = email.strip().lower()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, email, password_hash FROM users WHERE email = ?",
            (email_clean,),
        ).fetchone()
    if not row or not _verify_password(password, row["password_hash"]):
        raise ValueError("Invalid email or password.")
    return {"id": row["id"], "email": row["email"]}


def save_analysis(user_id: int, analysis: dict) -> int:
    scoring = analysis.get("scoring", {})
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO analyses (user_id, filename, overall_score, verdict, result_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                analysis.get("filename", "unknown"),
                float(scoring.get("overall_score", 0.0)),
                scoring.get("verdict", "N/A"),
                json.dumps(analysis),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def get_user_analyses(user_id: int, limit: int = 20) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, filename, overall_score, verdict, result_json, created_at
            FROM analyses
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "filename": row["filename"],
            "overall_score": row["overall_score"],
            "verdict": row["verdict"],
            "created_at": row["created_at"],
            "analysis": json.loads(row["result_json"]),
        }
        for row in rows
    ]
