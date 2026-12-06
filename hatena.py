"""Hatena Bookmark AtomPub client (WSSE auth).

Only status codes are ever surfaced to callers' logs; URLs, comments and
response bodies are never printed here.
"""
import base64
import hashlib
import os
import secrets as _secrets
from datetime import datetime, timezone
from xml.sax.saxutils import escape

import requests

POST_URL = "https://b.hatena.ne.jp/atom/post"
FEED_URL = "https://b.hatena.ne.jp/{user}/bookmark.rss"


def build_wsse_header(username: str, api_key: str, nonce: bytes | None = None,
                      created: str | None = None) -> str:
    if nonce is None:
        nonce = _secrets.token_bytes(16)
    if created is None:
        created = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    digest = hashlib.sha1(nonce + created.encode("utf-8") + api_key.encode("utf-8")).digest()
    return (
        f'UsernameToken Username="{username}", '
        f'PasswordDigest="{base64.b64encode(digest).decode()}", '
        f'Nonce="{base64.b64encode(nonce).decode()}", '
        f'Created="{created}"'
    )


def post_bookmark(user_id: str, api_key: str, url: str, comment: str, timeout: int = 30) -> int:
    """Post one bookmark. Returns the HTTP status code only."""
    entry = (
        '<entry xmlns="http://purl.org/atom/ns#">'
        "<title>dummy</title>"
        f'<link rel="related" type="text/html" href="{escape(url, {chr(34): "&quot;"})}"/>'
        f'<summary type="text/plain">{escape(comment)}</summary>'
        "</entry>"
    )
    headers = {
        "X-WSSE": build_wsse_header(user_id, api_key),
        "Content-Type": "application/xml",
    }
    resp = requests.post(POST_URL, data=entry.encode("utf-8"), headers=headers, timeout=timeout)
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
