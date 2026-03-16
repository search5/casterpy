import sqlite3
import pytest
from casterpy.db.database import (
    init_db, get_connection, insert_podcast, get_all_podcasts,
    get_podcast, delete_podcast, insert_episode, get_episodes_by_podcast,
    get_episode, update_episode_position, update_episode_local_path,
    get_downloaded_episodes, episode_exists,
    get_podcast_settings, save_podcast_settings,
)


def test_init_db_creates_tables(tmp_db):
    conn = get_connection(tmp_db)
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    table_names = [t["name"] for t in tables]
    conn.close()
    assert "podcasts" in table_names
    assert "episodes" in table_names
    assert "podcast_settings" in table_names


def test_insert_and_get_podcast(tmp_db):
    pid = insert_podcast(tmp_db, "Test Pod", "A test", "http://example.com/feed", "http://example.com/art.jpg")
    podcast = get_podcast(tmp_db, pid)
    assert podcast is not None
    assert podcast["title"] == "Test Pod"
    assert podcast["feed_url"] == "http://example.com/feed"


def test_get_all_podcasts(tmp_db):
    insert_podcast(tmp_db, "Pod B", "", "http://b.com/feed", "")
    insert_podcast(tmp_db, "Pod A", "", "http://a.com/feed", "")
    pods = get_all_podcasts(tmp_db)
    assert len(pods) == 2
    assert pods[0]["title"] == "Pod A"  # sorted by title


def test_delete_podcast(tmp_db):
    pid = insert_podcast(tmp_db, "Del Pod", "", "http://del.com/feed", "")
    insert_episode(tmp_db, pid, "Ep1", "", "http://audio.mp3", 100, "2024-01-01")
    delete_podcast(tmp_db, pid)
    assert get_podcast(tmp_db, pid) is None
    assert get_episodes_by_podcast(tmp_db, pid) == []


def test_duplicate_feed_url_raises(tmp_db):
    insert_podcast(tmp_db, "Pod", "", "http://dup.com/feed", "")
    with pytest.raises(sqlite3.IntegrityError):
        insert_podcast(tmp_db, "Pod2", "", "http://dup.com/feed", "")


def test_insert_and_get_episodes(tmp_db):
    pid = insert_podcast(tmp_db, "Pod", "", "http://ep.com/feed", "")
    insert_episode(tmp_db, pid, "Ep1", "desc1", "http://a1.mp3", 60, "2024-01-01")
    insert_episode(tmp_db, pid, "Ep2", "desc2", "http://a2.mp3", 120, "2024-01-02")
    eps = get_episodes_by_podcast(tmp_db, pid)
    assert len(eps) == 2
    assert eps[0]["title"] == "Ep2"  # newest first


def test_update_episode_position(tmp_db):
    pid = insert_podcast(tmp_db, "Pod", "", "http://pos.com/feed", "")
    eid = insert_episode(tmp_db, pid, "Ep", "", "http://a.mp3", 100, "2024-01-01")
    update_episode_position(tmp_db, eid, 42.5)
    ep = get_episode(tmp_db, eid)
    assert ep["last_position"] == 42.5


def test_update_episode_local_path(tmp_db):
    pid = insert_podcast(tmp_db, "Pod", "", "http://lp.com/feed", "")
    eid = insert_episode(tmp_db, pid, "Ep", "", "http://a.mp3", 100, "2024-01-01")
    update_episode_local_path(tmp_db, eid, "/tmp/ep.mp3")
    ep = get_episode(tmp_db, eid)
    assert ep["local_path"] == "/tmp/ep.mp3"


def test_get_downloaded_episodes(tmp_db):
    pid = insert_podcast(tmp_db, "Pod", "", "http://dl.com/feed", "http://art.jpg")
    eid = insert_episode(tmp_db, pid, "Ep", "", "http://a.mp3", 100, "2024-01-01")
    assert get_downloaded_episodes(tmp_db) == []
    update_episode_local_path(tmp_db, eid, "/tmp/ep.mp3")
    dls = get_downloaded_episodes(tmp_db)
    assert len(dls) == 1
    assert dls[0]["podcast_title"] == "Pod"


def test_episode_exists(tmp_db):
    pid = insert_podcast(tmp_db, "Pod", "", "http://ex.com/feed", "")
    insert_episode(tmp_db, pid, "Ep", "", "http://a.mp3", 100, "2024-01-01")
    assert episode_exists(tmp_db, pid, "http://a.mp3") is True
    assert episode_exists(tmp_db, pid, "http://other.mp3") is False


def test_get_podcast_settings_defaults(tmp_db):
    pid = insert_podcast(tmp_db, "Pod", "", "http://set.com/feed", "")
    settings = get_podcast_settings(tmp_db, pid)
    assert settings["podcast_id"] == pid
    assert settings["episode_order"] == "newest"
    assert settings["playback_speed"] == 1.0
    assert settings["notify"] == 0


def test_save_and_get_podcast_settings(tmp_db):
    pid = insert_podcast(tmp_db, "Pod", "", "http://set2.com/feed", "")
    save_podcast_settings(tmp_db, pid, {
        "notify": 1,
        "episode_order": "oldest",
        "hide_played": 1,
        "auto_download": "3",
        "remove_played": "off",
        "playback_speed": 1.5,
    })
    settings = get_podcast_settings(tmp_db, pid)
    assert settings["notify"] == 1
    assert settings["episode_order"] == "oldest"
    assert settings["hide_played"] == 1
    assert settings["auto_download"] == "3"
    assert settings["remove_played"] == "off"
    assert settings["playback_speed"] == 1.5


def test_save_podcast_settings_upsert(tmp_db):
    pid = insert_podcast(tmp_db, "Pod", "", "http://set3.com/feed", "")
    save_podcast_settings(tmp_db, pid, {"notify": 0, "playback_speed": 1.0})
    save_podcast_settings(tmp_db, pid, {"notify": 1, "playback_speed": 2.0})
    settings = get_podcast_settings(tmp_db, pid)
    assert settings["notify"] == 1
    assert settings["playback_speed"] == 2.0
