import feedparser
from datetime import datetime
from time import mktime


class FeedError(Exception):
    pass


def parse_feed(url: str) -> dict:
    feed = feedparser.parse(url)

    if feed.bozo and not feed.entries:
        raise FeedError(f"Failed to parse feed: {url}")

    channel = feed.feed
    title = getattr(channel, "title", "Unknown Podcast")
    description = getattr(channel, "subtitle", "") or getattr(channel, "summary", "")
    artwork_url = ""
    if hasattr(channel, "image") and hasattr(channel.image, "href"):
        artwork_url = channel.image.href
    elif hasattr(channel, "links"):
        for link in channel.links:
            if link.get("rel") == "icon" or link.get("type", "").startswith("image"):
                artwork_url = link.get("href", "")
                break

    episodes = []
    for entry in feed.entries:
        audio_url = _extract_audio_url(entry)
        if not audio_url:
            continue

        published_at = ""
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            published_at = datetime.fromtimestamp(
                mktime(entry.published_parsed)
            ).isoformat()

        duration = _parse_duration(entry)

        episodes.append({
            "title": getattr(entry, "title", "Untitled"),
            "description": getattr(entry, "summary", ""),
            "audio_url": audio_url,
            "duration": duration,
            "published_at": published_at,
        })

    return {
        "title": title,
        "description": description,
        "artwork_url": artwork_url,
        "episodes": episodes,
    }


def _extract_audio_url(entry) -> str:
    for link in getattr(entry, "links", []):
        if link.get("type", "").startswith("audio"):
            return link["href"]
    for enc in getattr(entry, "enclosures", []):
        if enc.get("type", "").startswith("audio"):
            return enc["href"]
    return ""


def _parse_duration(entry) -> int:
    raw = getattr(entry, "itunes_duration", None)
    if not raw:
        return 0
    raw = str(raw).strip()
    parts = raw.split(":")
    try:
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
        elif len(parts) == 2:
            return int(parts[0]) * 60 + int(parts[1])
        else:
            return int(parts[0])
    except ValueError:
        return 0
