import json
from datetime import date

from src.storage import HaikuStorage


def test_storage_initializes_empty_structure(tmp_path):
    storage_file = tmp_path / "data" / "posted_haikus.json"
    storage = HaikuStorage(str(storage_file))

    assert storage.data["posted_haikus"] == []
    assert storage.data["last_post_date"] is None
    assert storage.data["total_posts"] == 0
    assert storage.data["topics_used"] == {}


def test_save_haiku_updates_stats_and_persists(tmp_path):
    storage_file = tmp_path / "data" / "posted_haikus.json"
    storage = HaikuStorage(str(storage_file))

    text = "winter window light\ntea steam curls in patient arcs\ndawn learns to whisper"
    storage.save_haiku(text, topic="nature", tweet_id="12345")

    assert storage.data["total_posts"] == 1
    assert storage.data["last_post_date"] == date.today().isoformat()
    assert storage.data["topics_used"]["nature"] == 1
    assert storage.is_duplicate(text) is True
    assert storage.has_posted_today() is True

    persisted = json.loads(storage_file.read_text(encoding="utf-8"))
    assert persisted["posted_haikus"][0]["tweet_id"] == "12345"


def test_get_recent_haikus_respects_limit(tmp_path):
    storage_file = tmp_path / "data" / "posted_haikus.json"
    storage = HaikuStorage(str(storage_file))

    for i in range(5):
        storage.save_haiku(f"haiku {i}", topic="life")

    recent = storage.get_recent_haikus(limit=2)

    assert len(recent) == 2
    assert recent[0]["text"] == "haiku 3"
    assert recent[1]["text"] == "haiku 4"
