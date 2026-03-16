import pytest
import feedparser as fp
from unittest.mock import patch, MagicMock
from casterpy.core.feed import parse_feed, FeedError, _parse_duration


MOCK_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
<channel>
  <title>Test Podcast</title>
  <description>A great podcast</description>
  <image><url>http://example.com/art.jpg</url></image>
  <item>
    <title>Episode 1</title>
    <description>First episode</description>
    <enclosure url="http://example.com/ep1.mp3" type="audio/mpeg" />
    <pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate>
    <itunes:duration>1:30:00</itunes:duration>
  </item>
  <item>
    <title>Episode 2</title>
    <description>Second episode</description>
    <enclosure url="http://example.com/ep2.mp3" type="audio/mpeg" />
    <pubDate>Tue, 02 Jan 2024 00:00:00 GMT</pubDate>
    <itunes:duration>45:30</itunes:duration>
  </item>
</channel>
</rss>"""

MOCK_ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Atom Podcast</title>
  <subtitle>An Atom feed</subtitle>
  <entry>
    <title>Atom Ep</title>
    <summary>An atom episode</summary>
    <link rel="enclosure" type="audio/mpeg" href="http://example.com/atom.mp3"/>
    <published>2024-01-01T00:00:00Z</published>
  </entry>
</feed>"""

# Pre-parse before any mocking
PARSED_RSS = fp.parse(MOCK_RSS)
PARSED_ATOM = fp.parse(MOCK_ATOM)


@patch("casterpy.core.feed.feedparser.parse", return_value=PARSED_RSS)
def test_parse_valid_rss(mock_parse):
    result = parse_feed("http://example.com/feed")
    assert result["title"] == "Test Podcast"
    assert len(result["episodes"]) == 2
    assert result["episodes"][0]["audio_url"] == "http://example.com/ep1.mp3"


@patch("casterpy.core.feed.feedparser.parse", return_value=PARSED_RSS)
def test_parse_extracts_metadata(mock_parse):
    result = parse_feed("http://example.com/feed")
    assert result["artwork_url"] == "http://example.com/art.jpg"
    assert result["description"] == "A great podcast"


@patch("casterpy.core.feed.feedparser.parse")
def test_parse_invalid_feed_raises(mock_parse):
    bad = MagicMock()
    bad.bozo = True
    bad.entries = []
    bad.feed = MagicMock()
    mock_parse.return_value = bad
    with pytest.raises(FeedError):
        parse_feed("http://bad-url.com/feed")


@patch("casterpy.core.feed.feedparser.parse", return_value=PARSED_ATOM)
def test_parse_atom_feed(mock_parse):
    result = parse_feed("http://example.com/atom")
    assert result["title"] == "Atom Podcast"
    assert len(result["episodes"]) == 1
    assert result["episodes"][0]["audio_url"] == "http://example.com/atom.mp3"


def test_parse_duration_formats():
    entry = MagicMock()
    entry.itunes_duration = "1:30:00"
    assert _parse_duration(entry) == 5400

    entry.itunes_duration = "45:30"
    assert _parse_duration(entry) == 2730

    entry.itunes_duration = "3600"
    assert _parse_duration(entry) == 3600

    entry.itunes_duration = None
    assert _parse_duration(entry) == 0
