import sqlite3
from pathlib import Path
import appdirs

_data_dir = appdirs.user_data_dir("casterpy", "casterpy")
DEFAULT_DB_PATH = str(Path(_data_dir) / "casterpy.db")


def get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    conn = get_connection(db_path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS podcasts (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            title        TEXT,
            description  TEXT,
            feed_url     TEXT UNIQUE,
            artwork_url  TEXT,
            last_updated TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS episodes (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            podcast_id    INTEGER REFERENCES podcasts(id) ON DELETE CASCADE,
            title         TEXT,
            description   TEXT,
            audio_url     TEXT,
            duration      INTEGER,
            published_at  TIMESTAMP,
            local_path    TEXT,
            last_position REAL    DEFAULT 0,
            played        INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS podcast_settings (
            podcast_id      INTEGER PRIMARY KEY REFERENCES podcasts(id) ON DELETE CASCADE,
            notify          INTEGER DEFAULT 0,
            episode_order   TEXT    DEFAULT 'newest',
            hide_played     INTEGER DEFAULT 0,
            auto_download   TEXT    DEFAULT 'default',
            remove_played   TEXT    DEFAULT 'default',
            playback_speed  REAL    DEFAULT 1.0
        );
    """)
    conn.commit()
    conn.close()


# --- Podcast CRUD ---

def insert_podcast(db_path: str, title: str, description: str, feed_url: str,
                   artwork_url: str) -> int:
    conn = get_connection(db_path)
    cur = conn.execute(
        "INSERT INTO podcasts (title, description, feed_url, artwork_url, last_updated) "
        "VALUES (?, ?, ?, ?, datetime('now'))",
        (title, description, feed_url, artwork_url),
    )
    podcast_id = cur.lastrowid
    conn.commit()
    conn.close()
    return podcast_id


def get_all_podcasts(db_path: str) -> list[dict]:
    conn = get_connection(db_path)
    rows = conn.execute("SELECT * FROM podcasts ORDER BY title").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_podcast(db_path: str, podcast_id: int) -> dict | None:
    conn = get_connection(db_path)
    row = conn.execute("SELECT * FROM podcasts WHERE id = ?", (podcast_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_podcast(db_path: str, podcast_id: int) -> None:
    conn = get_connection(db_path)
    conn.execute("DELETE FROM episodes WHERE podcast_id = ?", (podcast_id,))
    conn.execute("DELETE FROM podcasts WHERE id = ?", (podcast_id,))
    conn.commit()
    conn.close()


def update_podcast_timestamp(db_path: str, podcast_id: int) -> None:
    conn = get_connection(db_path)
    conn.execute(
        "UPDATE podcasts SET last_updated = datetime('now') WHERE id = ?",
        (podcast_id,),
    )
    conn.commit()
    conn.close()


# --- Episode CRUD ---

def insert_episode(db_path: str, podcast_id: int, title: str, description: str,
                   audio_url: str, duration: int, published_at: str) -> int:
    conn = get_connection(db_path)
    cur = conn.execute(
        "INSERT INTO episodes (podcast_id, title, description, audio_url, duration, published_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (podcast_id, title, description, audio_url, duration, published_at),
    )
    episode_id = cur.lastrowid
    conn.commit()
    conn.close()
    return episode_id


def get_all_episodes_with_podcast(db_path: str) -> list[dict]:
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT e.*, p.title AS podcast_title, p.artwork_url AS podcast_artwork "
        "FROM episodes e JOIN podcasts p ON e.podcast_id = p.id "
        "ORDER BY e.published_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_episodes_by_podcast(db_path: str, podcast_id: int) -> list[dict]:
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT * FROM episodes WHERE podcast_id = ? ORDER BY published_at DESC",
        (podcast_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_episode(db_path: str, episode_id: int) -> dict | None:
    conn = get_connection(db_path)
    row = conn.execute("SELECT * FROM episodes WHERE id = ?", (episode_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_episode_position(db_path: str, episode_id: int, position: float) -> None:
    conn = get_connection(db_path)
    conn.execute(
        "UPDATE episodes SET last_position = ? WHERE id = ?",
        (position, episode_id),
    )
    conn.commit()
    conn.close()


def update_episode_local_path(db_path: str, episode_id: int, local_path: str) -> None:
    conn = get_connection(db_path)
    conn.execute(
        "UPDATE episodes SET local_path = ? WHERE id = ?",
        (local_path, episode_id),
    )
    conn.commit()
    conn.close()


def get_downloaded_episodes(db_path: str) -> list[dict]:
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT e.*, p.title AS podcast_title, p.artwork_url AS podcast_artwork "
        "FROM episodes e JOIN podcasts p ON e.podcast_id = p.id "
        "WHERE e.local_path IS NOT NULL ORDER BY e.published_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# --- Podcast Settings CRUD ---

def get_podcast_settings(db_path: str, podcast_id: int) -> dict:
    conn = get_connection(db_path)
    row = conn.execute(
        "SELECT * FROM podcast_settings WHERE podcast_id = ?", (podcast_id,)
    ).fetchone()
    conn.close()
    if row:
        return dict(row)
    return {
        "podcast_id": podcast_id,
        "notify": 0,
        "episode_order": "newest",
        "hide_played": 0,
        "auto_download": "default",
        "remove_played": "default",
        "playback_speed": 1.0,
    }


def save_podcast_settings(db_path: str, podcast_id: int, settings: dict) -> None:
    conn = get_connection(db_path)
    conn.execute(
        "INSERT INTO podcast_settings (podcast_id, notify, episode_order, hide_played, "
        "auto_download, remove_played, playback_speed) VALUES (?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(podcast_id) DO UPDATE SET "
        "notify=excluded.notify, episode_order=excluded.episode_order, "
        "hide_played=excluded.hide_played, auto_download=excluded.auto_download, "
        "remove_played=excluded.remove_played, playback_speed=excluded.playback_speed",
        (
            podcast_id,
            settings.get("notify", 0),
            settings.get("episode_order", "newest"),
            settings.get("hide_played", 0),
            settings.get("auto_download", "default"),
            settings.get("remove_played", "default"),
            settings.get("playback_speed", 1.0),
        ),
    )
    conn.commit()
    conn.close()


def episode_exists(db_path: str, podcast_id: int, audio_url: str) -> bool:
    conn = get_connection(db_path)
    row = conn.execute(
        "SELECT 1 FROM episodes WHERE podcast_id = ? AND audio_url = ?",
        (podcast_id, audio_url),
    ).fetchone()
    conn.close()
    return row is not None
