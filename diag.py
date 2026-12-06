"""Temporary diagnostic: check what the OAuth token sees (removed after use)."""
import json
import os
import sys

import requests
from requests_oauthlib import OAuth1

TARGET = os.environ.get("DIAG_URL", "")


def main() -> int:
    auth = OAuth1(
        os.environ["HATENA_CONSUMER_KEY"],
        os.environ["HATENA_CONSUMER_SECRET"],
        os.environ["HATENA_ACCESS_TOKEN"],
        os.environ["HATENA_ACCESS_TOKEN_SECRET"],
    )
    r = requests.get(
        "https://bookmark.hatenaapis.com/rest/1/my/bookmark",
        params={"url": TARGET}, auth=auth, timeout=30,
    )
    print(f"get my/bookmark: status={r.status_code}")
    if r.status_code == 200:
        data = r.json()
        keep = {k: data.get(k) for k in ("url", "comment", "private", "created_datetime", "status") if k in data}
        print("fields:", json.dumps(keep, ensure_ascii=False)[:300])
    else:
        print("detail:", r.text[:200].replace("\n", " "))
    return 0


if __name__ == "__main__":
    sys.exit(main())
