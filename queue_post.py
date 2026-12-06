"""Queue consumer: posts today's queued bookmarks at pseudo-random times.

The queue itself lives only in an environment variable supplied from the
repository's secret store:

    BOOKMARK_QUEUE = {"date": "YYYY-MM-DD",
                      "items": [{"url": "...", "comment": "..."}, ...]}

An empty comment means a silent bookmark. Each item is assigned a
deterministic pseudo-random 30-minute slot inside the active window
(HMAC of date + URL, keyed by QUEUE_SALT). This script runs every
30 minutes; an item is posted only when the current slot matches its
own, and only when the queue date is today (JST). No state is kept:
a stale queue can never post, and each item is due exactly once a day.

Logs contain only counts and HTTP status codes.
"""
import hashlib
import hmac
import json
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from hatena import post_bookmark

WINDOW_START_HOUR = 7   # JST, inclusive
WINDOW_END_HOUR = 23    # JST, exclusive
BUCKET_MINUTES = 30
NUM_BUCKETS = (WINDOW_END_HOUR - WINDOW_START_HOUR) * 60 // BUCKET_MINUTES


def slot_for(salt: str, date_str: str, url: str) -> int:
    digest = hmac.new(salt.encode(), f"{date_str}:{url}".encode(), hashlib.sha256).digest()
    return int.from_bytes(digest[:4], "big") % NUM_BUCKETS


def current_bucket(now_jst: datetime) -> int | None:
    minutes = (now_jst.hour - WINDOW_START_HOUR) * 60 + now_jst.minute
    if minutes < 0 or now_jst.hour >= WINDOW_END_HOUR:
        return None
    return minutes // BUCKET_MINUTES


def load_queue(raw: str | None) -> dict | None:
    if not raw:
        return None
    try:
        q = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(q, dict) or not isinstance(q.get("items"), list):
        return None
    return q


def main() -> int:
    print("start")
    dry_run = os.environ.get("DRY_RUN", "").lower() in ("1", "true", "yes")
    queue = load_queue(os.environ.get("BOOKMARK_QUEUE"))
    if queue is None:
        print("done: no queue")
        return 0

    now_jst = datetime.now(ZoneInfo("Asia/Tokyo"))
    today = now_jst.strftime("%Y-%m-%d")
    if queue.get("date") != today:
        print("done: stale queue")
        return 0

    bucket = current_bucket(now_jst)
    if bucket is None:
        print("done: outside window")
        return 0

    salt = os.environ.get("QUEUE_SALT", "")
    creds = [os.environ.get(k, "") for k in
             ("HATENA_CONSUMER_KEY", "HATENA_CONSUMER_SECRET",
              "HATENA_ACCESS_TOKEN", "HATENA_ACCESS_TOKEN_SECRET")]
    if not dry_run and not all([salt, *creds]):
        print("done: missing secrets")
        return 1

    posted = 0
    due = 0
    for item in queue["items"]:
        url = str(item.get("url", "")).strip()
        comment = str(item.get("comment", "")).strip()[:100]
        if not url or slot_for(salt, today, url) != bucket:
            continue
        due += 1
        if dry_run:
            posted += 1
            continue
        try:
            status = post_bookmark(*creds, url, comment)
        except Exception as e:
            print(f"warn: post {type(e).__name__}")
            continue
        print(f"post: status={status}")
        if 200 <= status < 300:
            posted += 1
        else:
            return 1
    print(f"done: posted={posted} due={due} dry_run={dry_run}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
