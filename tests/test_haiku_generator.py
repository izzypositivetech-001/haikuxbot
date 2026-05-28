from types import SimpleNamespace

from src.haiku_generator import HaikuGenerator


def _build_generator_without_init():
    """Create HaikuGenerator without requiring env vars/API client."""
    generator = HaikuGenerator.__new__(HaikuGenerator)
    generator.model = "test-model"
    generator.temperature = 0.8
    generator.max_tokens = 100
    return generator


def _fake_openai_response(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))]
    )


def test_validate_haiku_format_accepts_three_line_haiku():
    generator = _build_generator_without_init()
    haiku = "soft morning sunlight\nthrough quiet cedar branches\na sparrow listens"

    assert generator._validate_haiku_format(haiku) is True


def test_validate_haiku_format_rejects_non_three_lines():
    generator = _build_generator_without_init()
    invalid = "first line\nsecond line"

    assert generator._validate_haiku_format(invalid) is False


def test_generate_haiku_returns_expected_payload(monkeypatch):
    generator = _build_generator_without_init()
    expected_text = "mist above river\nstones remember summer rain\nnight returns softly"
    generator.client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kwargs: _fake_openai_response(expected_text)
            )
        )
    )

    monkeypatch.setattr("src.haiku_generator.BotConfig.REQUIRE_575_FORMAT", False)

    result = generator.generate_haiku(topic="nature")

    assert result["haiku"] == expected_text
    assert result["topic"] == "nature"
    assert result["model"] == "test-model"
