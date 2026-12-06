import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from queue_post import NUM_BUCKETS, current_bucket, load_queue, slot_for


def test_slot_deterministic_and_in_range():
    a = slot_for("salt", "2026-01-01", "https://example.com/a")
    b = slot_for("salt", "2026-01-01", "https://example.com/a")
    assert a == b
    assert 0 <= a < NUM_BUCKETS
    c = slot_for("other", "2026-01-01", "https://example.com/a")
    assert 0 <= c < NUM_BUCKETS


def test_current_bucket_window():
    assert current_bucket(datetime(2026, 1, 1, 6, 59)) is None
    assert current_bucket(datetime(2026, 1, 1, 7, 0)) == 0
    assert current_bucket(datetime(2026, 1, 1, 7, 45)) == 1
    assert current_bucket(datetime(2026, 1, 1, 22, 59)) == NUM_BUCKETS - 1
    assert current_bucket(datetime(2026, 1, 1, 23, 0)) is None


def test_load_queue():
    assert load_queue(None) is None
    assert load_queue("not json") is None
    q = load_queue('{"date": "2026-01-01", "items": []}')
    assert q is not None and q["items"] == []
