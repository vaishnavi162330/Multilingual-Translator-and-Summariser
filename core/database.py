"""
SQLite database for translation history.
Auto-creates on first run at ~/.polyglot_ai/history.db
"""

import sqlite3
import csv
import io
from datetime import datetime
from utils.helpers import DB_PATH, ensure_app_dirs


def _get_conn() -> sqlite3.Connection:
    ensure_app_dirs()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    try:
        conn = _get_conn()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp        DATETIME DEFAULT CURRENT_TIMESTAMP,
                source_text      TEXT,
                translated_text  TEXT,
                source_lang      TEXT,
                target_lang      TEXT,
                word_meaning     TEXT,
                is_favourite     INTEGER DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS phrasebook (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                saved_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
                original_text    TEXT NOT NULL,
                translated_text  TEXT NOT NULL,
                source_lang      TEXT NOT NULL,
                target_lang      TEXT NOT NULL,
                pronunciation    TEXT DEFAULT '',
                tags             TEXT DEFAULT ''
            )
        """)
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[DB] init_db error: {e}")


# ── Phrasebook functions ──────────────────────────────────────────────────

def save_to_phrasebook(
    original: str,
    translated: str,
    source_lang: str,
    target_lang: str,
    pronunciation: str = "",
) -> bool:
    """Save a phrase to the phrasebook."""
    try:
        conn = _get_conn()
        conn.execute(
            """INSERT INTO phrasebook
               (original_text, translated_text, source_lang, target_lang, pronunciation)
               VALUES (?, ?, ?, ?, ?)""",
            (original, translated, source_lang, target_lang, pronunciation),
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"[DB] save_to_phrasebook error: {e}")
        return False


def get_phrasebook(filter_lang: str = None) -> list[dict]:
    """Retrieve phrasebook entries, optionally filtered by target language."""
    try:
        conn = _get_conn()
        if filter_lang:
            rows = conn.execute(
                "SELECT * FROM phrasebook WHERE target_lang=? ORDER BY saved_at DESC",
                (filter_lang,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM phrasebook ORDER BY saved_at DESC"
            ).fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except Exception as e:
        print(f"[DB] get_phrasebook error: {e}")
        return []


def delete_from_phrasebook(phrase_id: int) -> bool:
    """Delete a single phrasebook entry by id."""
    try:
        conn = _get_conn()
        conn.execute("DELETE FROM phrasebook WHERE id=?", (phrase_id,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"[DB] delete_from_phrasebook error: {e}")
        return False


def export_phrasebook_csv() -> str:
    """Return all phrasebook entries as a CSV string."""
    try:
        rows = get_phrasebook()
        if not rows:
            return ""
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
        return output.getvalue()
    except Exception as e:
        print(f"[DB] export_phrasebook_csv error: {e}")
        return ""


def save_translation(
    source_text: str,
    translated_text: str,
    source_lang: str,
    target_lang: str,
    word_meaning: str = "",
) -> bool:
    """Insert a translation record. Returns True on success."""
    try:
        conn = _get_conn()
        conn.execute(
            """INSERT INTO history
               (source_text, translated_text, source_lang, target_lang, word_meaning)
               VALUES (?, ?, ?, ?, ?)""",
            (source_text, translated_text, source_lang, target_lang, word_meaning),
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"[DB] save_translation error: {e}")
        return False


def get_history(limit: int = 50, favourites_only: bool = False) -> list[dict]:
    """Fetch recent translation history."""
    try:
        conn = _get_conn()
        query = "SELECT * FROM history"
        if favourites_only:
            query += " WHERE is_favourite = 1"
        query += " ORDER BY timestamp DESC LIMIT ?"
        rows = conn.execute(query, (limit,)).fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except Exception as e:
        print(f"[DB] get_history error: {e}")
        return []


def toggle_favourite(record_id: int) -> bool:
    """Toggle the favourite flag for a record."""
    try:
        conn = _get_conn()
        conn.execute(
            "UPDATE history SET is_favourite = CASE WHEN is_favourite = 1 THEN 0 ELSE 1 END WHERE id = ?",
            (record_id,),
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"[DB] toggle_favourite error: {e}")
        return False


def clear_history() -> bool:
    """Delete all history records."""
    try:
        conn = _get_conn()
        conn.execute("DELETE FROM history")
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"[DB] clear_history error: {e}")
        return False


def get_stats() -> dict:
    """Return basic DB statistics."""
    try:
        conn = _get_conn()
        total = conn.execute("SELECT COUNT(*) FROM history").fetchone()[0]
        favs  = conn.execute("SELECT COUNT(*) FROM history WHERE is_favourite = 1").fetchone()[0]
        conn.close()
        return {"total": total, "favourites": favs}
    except Exception:
        return {"total": 0, "favourites": 0}


def export_csv() -> str:
    """Return all history as a CSV string."""
    try:
        rows = get_history(limit=10000)
        if not rows:
            return ""
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
        return output.getvalue()
    except Exception as e:
        print(f"[DB] export_csv error: {e}")
        return ""


def get_learn_cards(limit: int = 20) -> list[dict]:
    """Fetch recent translations suitable for flashcards."""
    try:
        conn = _get_conn()
        rows = conn.execute(
            """SELECT source_text, translated_text, source_lang, target_lang
               FROM history
               WHERE length(source_text) < 60
               ORDER BY timestamp DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except Exception as e:
        print(f"[DB] get_learn_cards error: {e}")
        return []
