from types import SimpleNamespace

import pytest

from src.twitter_poster import TwitterPoster


def _build_poster_without_init():
    return TwitterPoster.__new__(TwitterPoster)


def test_post_tweet_truncates_text_over_280_chars():
    poster = _build_poster_without_init()
    captured = {}

    def fake_create_tweet(text):
        captured["text"] = text
        return SimpleNamespace(data={"id": "42"})

    poster.client = SimpleNamespace(create_tweet=fake_create_tweet)
    long_text = "a" * 300

    result = poster.post_tweet(long_text)

    assert len(captured["text"]) == 280
    assert captured["text"].endswith("...")
    assert result["id"] == "42"
    assert result["url"].endswith("/42")


def test_post_with_retry_retries_until_success(monkeypatch):
    poster = _build_poster_without_init()
    attempts = {"count": 0}

    def fake_post_tweet(_):
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RuntimeError("temporary issue")
        return {"id": "ok"}

    monkeypatch.setattr(poster, "post_tweet", fake_post_tweet)
    monkeypatch.setattr("time.sleep", lambda _seconds: None)

    result = poster.post_with_retry("hello", max_retries=3)

    assert attempts["count"] == 3
    assert result["id"] == "ok"


def test_post_with_retry_raises_after_exhausting_retries(monkeypatch):
    poster = _build_poster_without_init()
    monkeypatch.setattr(poster, "post_tweet", lambda _: (_ for _ in ()).throw(RuntimeError("fail")))
    monkeypatch.setattr("time.sleep", lambda _seconds: None)

    with pytest.raises(RuntimeError, match="fail"):
        poster.post_with_retry("hello", max_retries=2)
