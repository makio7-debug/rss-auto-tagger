"""Hatena Bookmark REST API client (OAuth 1.0a).

The old AtomPub/WSSE endpoint (b.hatena.ne.jp/atom/post) now returns
404 for every request, so posting uses the current official REST API:

    POST https://bookmark.hatenaapis.com/rest/1/my/bookmark

Only status codes are ever surfaced to callers' logs; URLs, comments and
response bodies are never printed here.
"""
import requests
from requests_oauthlib import OAuth1

API_URL = "https://bookmark.hatenaapis.com/rest/1/my/bookmark"
FEED_URL = "https://b.hatena.ne.jp/{user}/bookmark.rss"


def post_bookmark(consumer_key: str, consumer_secret: str,
                  access_token: str, access_token_secret: str,
                  url: str, comment: str, timeout: int = 30) -> int:
    """Post one bookmark. Returns the HTTP status code only."""
    auth = OAuth1(consumer_key, consumer_secret, access_token, access_token_secret)
    params = {"url": url}
    if comment:
        params["comment"] = comment
    resp = requests.post(API_URL, params=params, auth=auth, timeout=timeout)
    return resp.status_code


def fetch_my_bookmark_urls(user_id: str, timeout: int = 30) -> set[str]:
    """Public RSS of own recent bookmarks, used only for de-duplication."""
    import feedparser

    feed = feedparser.parse(FEED_URL.format(user=user_id))
    urls: set[str] = set()
    for e in feed.entries:
        link = getattr(e, "link", None)
        if link:
            urls.add(normalize_url(link))
    return urls


def normalize_url(url: str) -> str:
    return url.strip().rstrip("/")
