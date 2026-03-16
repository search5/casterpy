import pytest
from unittest.mock import patch, MagicMock
from casterpy.api import Api
from casterpy.db.database import insert_podcast, insert_episode, get_podcast, get_episode


MOCK_FEED = {
    "title": "Test Podcast",
    "description": "A test podcast",
    "artwork_url": "http://example.com/art.jpg",
    "episodes": [
        {
            "title": "Ep1",
            "description": "First",
            "audio_url": "http://example.com/ep1.mp3",
            "duration": 3600,
            "published_at": "2024-01-02T00:00:00",
        },
        {
            "title": "Ep2",
            "description": "Second",
            "audio_url": "http://example.com/ep2.mp3",
            "duration": 1800,
            "published_at": "2024-01-01T00:00:00",
        },
    ],
}


@patch("casterpy.api.parse_feed", return_value=MOCK_FEED)
def test_subscribe(mock_parse, api):
    result = api.subscribe("http://example.com/feed")
    assert result["title"] == "Test Podcast"
    subs = api.get_subscriptions()
    assert len(subs) == 1
    assert subs[0]["feed_url"] == "http://example.com/feed"


@patch("casterpy.api.parse_feed", return_value=MOCK_FEED)
def test_unsubscribe(mock_parse, api):
    result = api.subscribe("http://example.com/feed")
    api.unsubscribe(result["id"])
    assert api.get_subscriptions() == []


@patch("casterpy.api.parse_feed", return_value=MOCK_FEED)
def test_get_subscriptions_format(mock_parse, api):
    api.subscribe("http://example.com/feed")
    subs = api.get_subscriptions()
    assert isinstance(subs, list)
    assert "id" in subs[0]
    assert "title" in subs[0]
    assert "feed_url" in subs[0]


@patch("casterpy.api.parse_feed", return_value=MOCK_FEED)
def test_get_episodes_newest_first(mock_parse, api):
    result = api.subscribe("http://example.com/feed")
    eps = api.get_episodes(result["id"])
    assert len(eps) == 2
    assert eps[0]["title"] == "Ep1"  # 2024-01-02 is newer


@patch("casterpy.api.parse_feed", return_value=MOCK_FEED)
def test_save_and_get_progress(mock_parse, api):
    result = api.subscribe("http://example.com/feed")
    eps = api.get_episodes(result["id"])
    api.save_progress(eps[0]["id"], 123.45)
    assert api.get_progress(eps[0]["id"]) == 123.45


@patch("casterpy.api.parse_feed", return_value=MOCK_FEED)
@patch("casterpy.api.dl_episode", return_value="/tmp/ep.mp3")
def test_download_episode(mock_dl, mock_parse, api):
    result = api.subscribe("http://example.com/feed")
    eps = api.get_episodes(result["id"])
    path = api.download_episode(eps[0]["id"])
    assert path == "/tmp/ep.mp3"
    ep = get_episode(api.db_path, eps[0]["id"])
    assert ep["local_path"] == "/tmp/ep.mp3"


@patch("casterpy.api.parse_feed", return_value=MOCK_FEED)
def test_podcast_settings(mock_parse, api):
    result = api.subscribe("http://example.com/feed")
    pid = result["id"]
    # Default settings
    settings = api.get_podcast_settings(pid)
    assert settings["episode_order"] == "newest"
    assert settings["playback_speed"] == 1.0
    # Save and retrieve
    api.save_podcast_settings(pid, {"notify": 1, "playback_speed": 1.5, "episode_order": "oldest"})
    settings = api.get_podcast_settings(pid)
    assert settings["notify"] == 1
    assert settings["playback_speed"] == 1.5
    assert settings["episode_order"] == "oldest"
