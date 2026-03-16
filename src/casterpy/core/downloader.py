import os
import re
import requests
import appdirs

DOWNLOAD_DIR = os.path.join(appdirs.user_data_dir("casterpy", "casterpy"), "downloads")


class DownloadError(Exception):
    pass


def sanitize_filename(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*]', '_', name)
    return name.strip()[:200]


def download_episode(audio_url: str, podcast_title: str, episode_title: str,
                     download_dir: str = DOWNLOAD_DIR) -> str:
    podcast_dir = os.path.join(download_dir, sanitize_filename(podcast_title))
    os.makedirs(podcast_dir, exist_ok=True)

    filename = sanitize_filename(episode_title) + ".mp3"
    filepath = os.path.join(podcast_dir, filename)

    if os.path.exists(filepath):
        return filepath

    try:
        resp = requests.get(audio_url, stream=True, timeout=30)
        resp.raise_for_status()
    except requests.RequestException as e:
        raise DownloadError(f"Failed to download: {e}")

    with open(filepath, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            f.write(chunk)

    return filepath
