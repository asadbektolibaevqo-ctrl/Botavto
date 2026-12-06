import sqlite3
from pathlib import Path

DB_PATH = Path("bot_data.db")


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS source_channels (
                username TEXT PRIMARY KEY,
                active INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS posted_hashes (
                content_hash TEXT PRIMARY KEY,
                source_username TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def add_source_channel(username: str) -> bool:
    clean = username.lstrip("@").strip().lower()
    if not clean:
        return False
    with _connect() as conn:
        cur = conn.execute(
            "SELECT active FROM source_channels WHERE username = ?", (clean,)
        )
        row = cur.fetchone()
        if row is not None:
            if row["active"] == 0:
                conn.execute(
                    "UPDATE source_channels SET active = 1 WHERE username = ?",
                    (clean,),
                )
                conn.commit()
                return True
            return False
        conn.execute(
            "INSERT INTO source_channels (username, active) VALUES (?, 1)", (clean,)
        )
        conn.commit()
        return True


def remove_source_channel(username: str):
    clean = username.lstrip("@").strip().lower()
    with _connect() as conn:
        conn.execute(
            "UPDATE source_channels SET active = 0 WHERE username = ?", (clean,)
        )
        conn.commit()


def list_active_sources():
    with _connect() as conn:
        cur = conn.execute(
            "SELECT username FROM source_channels WHERE active = 1 ORDER BY username"
        )
        return [{"username": r["username"]} for r in cur.fetchall()]


def is_active_source(username: str) -> bool:
    clean = username.lstrip("@").strip().lower()
    with _connect() as conn:
        cur = conn.execute(
            "SELECT 1 FROM source_channels WHERE username = ? AND active = 1",
            (clean,),
        )
        return cur.fetchone() is not None


def is_duplicate(content_hash: str) -> bool:
    with _connect() as conn:
        cur = conn.execute(
            "SELECT 1 FROM posted_hashes WHERE content_hash = ?", (content_hash,)
        )
        return cur.fetchone() is not None


def save_hash(content_hash: str, source_username: str):
    clean = source_username.lstrip("@").strip().lower()
    with _connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO posted_hashes (content_hash, source_username) VALUES (?, ?)",
            (content_hash, clean),
        )
        conn.commit()


def get_stats():
    with _connect() as conn:
        n_sources = conn.execute(
            "SELECT COUNT(*) FROM source_channels WHERE active = 1"
        ).fetchone()[0]
        n_posted = conn.execute("SELECT COUNT(*) FROM posted_hashes").fetchone()[0]
        return n_sources, n_posted
          
