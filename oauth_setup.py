"""One-time OAuth 1.0a setup for the bookmark API (temporary file).

Modes (SETUP_MODE env):
  start  - fetch a request token, print the authorize URL, and print the
           request-token pair encrypted to setup_pubkey.txt as BLOB:...
  finish - exchange OAUTH_REQ + OAUTH_VERIFIER for an access token pair
           and print it encrypted the same way.

Only the operator holding the matching private key can read the blobs.
This file and its workflow are removed once setup completes.
"""
import base64
import json
import os
import sys
from urllib.parse import parse_qsl

import requests
from nacl import encoding, public
from requests_oauthlib import OAuth1

INITIATE = "https://www.hatena.com/oauth/initiate"
TOKEN_URL = "https://www.hatena.com/oauth/token"
AUTHORIZE = "https://www.hatena.ne.jp/oauth/authorize"
SCOPE = "read_public,write_public"


def encrypt_blob(payload: dict) -> str:
    with open("setup_pubkey.txt", encoding="utf-8") as f:
        pk = public.PublicKey(f.read().strip().encode(), encoding.Base64Encoder())
    box = public.SealedBox(pk)
    return base64.b64encode(box.encrypt(json.dumps(payload).encode())).decode()


def main() -> int:
    mode = os.environ.get("SETUP_MODE", "")
    ck = os.environ.get("HATENA_CONSUMER_KEY", "")
    cs = os.environ.get("HATENA_CONSUMER_SECRET", "")
    if not all([ck, cs]):
        print("done: missing secrets")
        return 1

    if mode == "start":
        auth = OAuth1(ck, cs, callback_uri="oob")
        resp = requests.post(INITIATE, data={"scope": SCOPE}, auth=auth, timeout=30)
        print(f"initiate: status={resp.status_code}")
        if resp.status_code != 200:
            print("detail:", resp.text[:300].replace("\n", " "))
            return 1
        pair = dict(parse_qsl(resp.text))
        print(f"AUTH_URL: {AUTHORIZE}?oauth_token={pair['oauth_token']}")
        print(f"BLOB: {encrypt_blob(pair)}")
        return 0

    if mode == "finish":
        try:
            req = json.loads(os.environ.get("OAUTH_REQ", ""))
            verifier = os.environ.get("OAUTH_VERIFIER", "")
        except json.JSONDecodeError:
            print("done: missing secrets")
            return 1
        if not verifier:
            print("done: missing secrets")
            return 1
        auth = OAuth1(ck, cs, resource_owner_key=req["oauth_token"],
                      resource_owner_secret=req["oauth_token_secret"],
                      verifier=verifier)
        resp = requests.post(TOKEN_URL, auth=auth, timeout=30)
        print(f"token: status={resp.status_code}")
        if resp.status_code != 200:
            print("detail:", resp.text[:300].replace("\n", " "))
            return 1
        pair = dict(parse_qsl(resp.text))
        print(f"BLOB: {encrypt_blob(pair)}")
        return 0

    print("done: bad mode")
    return 1


if __name__ == "__main__":
    sys.exit(main())
