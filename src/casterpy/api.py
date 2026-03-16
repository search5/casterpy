from casterpy.db.database import (
    init_db, get_all_podcasts, insert_podcast, delete_podcast,
    get_episodes_by_podcast, get_all_episodes_with_podcast,
    insert_episode, get_episode,
    update_episode_position, update_episode_local_path,
    get_downloaded_episodes, update_podcast_timestamp,
    get_podcast, episode_exists,
    get_podcast_settings as db_get_podcast_settings,
    save_podcast_settings as db_save_podcast_settings,
)
from casterpy.core.feed import parse_feed, FeedError
from casterpy.core.downloader import download_episode as dl_episode, DownloadError


class Api:
    def __init__(self, db_path: str | None = None):
        if db_path is None:
            from casterpy.db.database import DEFAULT_DB_PATH
            db_path = DEFAULT_DB_PATH
        self.db_path = db_path
        init_db(self.db_path)

    def get_subscriptions(self) -> list[dict]:
        return get_all_podcasts(self.db_path)

    def subscribe(self, url: str) -> dict:
        feed_data = parse_feed(url)
        podcast_id = insert_podcast(
            self.db_path,
            feed_data["title"],
            feed_data["description"],
            url,
            feed_data["artwork_url"],
        )
        for ep in feed_data["episodes"]:
            insert_episode(
                self.db_path, podcast_id,
                ep["title"], ep["description"], ep["audio_url"],
                ep["duration"], ep["published_at"],
            )
        podcast = get_podcast(self.db_path, podcast_id)
        return podcast

    def unsubscribe(self, podcast_id: int) -> None:
        delete_podcast(self.db_path, podcast_id)

    def get_episodes(self, podcast_id: int) -> list[dict]:
        return get_episodes_by_podcast(self.db_path, podcast_id)

    def get_app_state(self) -> dict:
        return {
            "subscriptions": get_all_podcasts(self.db_path),
            "episodes": get_all_episodes_with_podcast(self.db_path),
        }

    def get_podcast_detail(self, podcast_id: int) -> dict:
        podcast = get_podcast(self.db_path, podcast_id)
        if not podcast:
            return {}
        return {
            "podcast": podcast,
            "episodes": get_episodes_by_podcast(self.db_path, podcast_id),
            "settings": db_get_podcast_settings(self.db_path, podcast_id),
        }

    def refresh_feed(self, podcast_id: int) -> list[dict]:
        podcast = get_podcast(self.db_path, podcast_id)
        if not podcast:
            return []
        feed_data = parse_feed(podcast["feed_url"])
        new_episodes = []
        for ep in feed_data["episodes"]:
            if not episode_exists(self.db_path, podcast_id, ep["audio_url"]):
                ep_id = insert_episode(
                    self.db_path, podcast_id,
                    ep["title"], ep["description"], ep["audio_url"],
                    ep["duration"], ep["published_at"],
                )
                ep["id"] = ep_id
                new_episodes.append(ep)
        update_podcast_timestamp(self.db_path, podcast_id)
        return new_episodes

    def save_progress(self, episode_id: int, position: float) -> None:
        update_episode_position(self.db_path, episode_id, position)

    def get_progress(self, episode_id: int) -> float:
        ep = get_episode(self.db_path, episode_id)
        if ep:
            return ep["last_position"]
        return 0.0

    def download_episode(self, episode_id: int) -> str:
        ep = get_episode(self.db_path, episode_id)
        if not ep:
            return ""
        podcast = get_podcast(self.db_path, ep["podcast_id"])
        if not podcast:
            return ""
        local_path = dl_episode(ep["audio_url"], podcast["title"], ep["title"])
        update_episode_local_path(self.db_path, episode_id, local_path)
        return local_path

    def get_downloaded_episodes(self) -> list[dict]:
        return get_downloaded_episodes(self.db_path)

    def get_podcast_settings(self, podcast_id: int) -> dict:
        return db_get_podcast_settings(self.db_path, podcast_id)

    def save_podcast_settings(self, podcast_id: int, settings: dict) -> None:
        db_save_podcast_settings(self.db_path, podcast_id, settings)
