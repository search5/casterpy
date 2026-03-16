import os
import pytest
from unittest.mock import patch, MagicMock
from casterpy.core.downloader import download_episode, sanitize_filename, DownloadError


def test_sanitize_filename():
    assert sanitize_filename('Hello: "World"') == "Hello_ _World_"
    assert sanitize_filename("normal_name") == "normal_name"
    assert len(sanitize_filename("a" * 300)) <= 200


def test_download_creates_file(tmp_path):
    mock_resp = MagicMock()
    mock_resp.iter_content.return_value = [b"fake mp3 data"]
    mock_resp.raise_for_status = MagicMock()

    with patch("casterpy.core.downloader.requests.get", return_value=mock_resp):
        path = download_episode(
            "http://example.com/ep.mp3",
            "Test Podcast",
            "Episode 1",
            download_dir=str(tmp_path),
        )

    assert os.path.exists(path)
    assert path.endswith(".mp3")
    with open(path, "rb") as f:
        assert f.read() == b"fake mp3 data"


def test_download_path_structure(tmp_path):
    mock_resp = MagicMock()
    mock_resp.iter_content.return_value = [b"data"]
    mock_resp.raise_for_status = MagicMock()

    with patch("casterpy.core.downloader.requests.get", return_value=mock_resp):
        path = download_episode(
            "http://example.com/ep.mp3",
            "My Podcast",
            "Episode Title",
            download_dir=str(tmp_path),
        )

    assert "My Podcast" in path
    assert "Episode Title.mp3" in path


def test_download_skips_existing(tmp_path):
    podcast_dir = tmp_path / "Test Podcast"
    podcast_dir.mkdir()
    existing = podcast_dir / "Episode 1.mp3"
    existing.write_bytes(b"existing data")

    with patch("casterpy.core.downloader.requests.get") as mock_get:
        path = download_episode(
            "http://example.com/ep.mp3",
            "Test Podcast",
            "Episode 1",
            download_dir=str(tmp_path),
        )
        mock_get.assert_not_called()

    assert path == str(existing)


def test_download_network_error(tmp_path):
    import requests as req
    with patch("casterpy.core.downloader.requests.get", side_effect=req.ConnectionError("fail")):
        with pytest.raises(DownloadError):
            download_episode(
                "http://bad.com/ep.mp3",
                "Pod",
                "Ep",
                download_dir=str(tmp_path),
            )
