"""Immediate poster: posts every item in IMMEDIATE_QUEUE right now.

Used for manual, on-demand bookmarking (and first-run testing). The
queue lives only in a secret:

    IMMEDIATE_QUEUE = {"items": [{"url": "...", "comment": "..."}, ...]}

An empty comment means a silent bookmark. There is no schedule or slot
logic here. The producer replaces this secret with an empty list right
after a successful run, and re-posting the same URL on the bookmark
service simply updates the existing bookmark, so an accidental second
run is harmless.

Logs contain only counts and HTTP status codes.
"""
import json
import os
import sys

from hatena import post_bookmark


def main() -> int:
    print("start")
    dry_run = os.environ.get("DRY_RUN", "").lower() in ("1", "true", "yes")
    raw = os.environ.get("IMMEDIATE_QUEUE", "")
    try:
        queue = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        queue = {}
    items = queue.get("items") if isinstance(queue, dict) else None
    if not items:
        print("done: no items")
        return 0

    creds = [os.environ.get(k, "") for k in
             ("HATENA_CONSUMER_KEY", "HATENA_CONSUMER_SECRET",
              "HATENA_ACCESS_TOKEN", "HATENA_ACCESS_TOKEN_SECRET")]
    if not dry_run and not all(creds):
        print("done: missing secrets")
        return 1

    posted = 0
    for item in items:
        url = str(item.get("url", "")).strip()
        comment = str(item.get("comment", "")).strip()[:100]
        if not url:
            continue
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
    print(f"done: posted={posted} dry_run={dry_run}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
