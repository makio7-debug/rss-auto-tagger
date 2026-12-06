# rss-auto-tagger

A generic queued bookmark poster.

An external producer prepares a small daily queue (a date plus a list of
URL / comment pairs, where an empty comment means a silent bookmark) and
stores it in the repository's secret store as `BOOKMARK_QUEUE`. A
scheduled workflow then posts each queued item at a pseudo-random time
of day: every item is assigned a deterministic 30-minute slot inside the
active window (07:00-23:00 JST) from a keyed hash of its date and URL,
and the runner, which wakes every 30 minutes, posts only the items due
in the current slot. Queues whose date is not today are ignored, so no
state needs to be stored anywhere.

Nothing about the producing account, the selection process or the
comment style exists in this repository; they live entirely on the
producer side and in the secret store.

## Configuration (repository secrets)

| Name | Description |
| --- | --- |
| `HATENA_CONSUMER_KEY` / `HATENA_CONSUMER_SECRET` | OAuth consumer credentials for the bookmark API |
| `HATENA_ACCESS_TOKEN` / `HATENA_ACCESS_TOKEN_SECRET` | OAuth access credentials for the bookmark API |
| `BOOKMARK_QUEUE` | JSON queue, replaced daily by the producer |
| `QUEUE_SALT` | Random string keying the slot assignment |

## Queue format

```json
{"date": "2026-01-01", "items": [{"url": "https://example.com/a", "comment": "short note"}, {"url": "https://example.com/b", "comment": ""}]}
```

## Notes

- Logs intentionally contain only counts and HTTP status codes.
- Manual runs default to dry-run mode.
