"""AI adapter and config only. No estimate service exists, so these do not meet any AC."""

import json

import pytest

from app.ai.fake import FakeMode, FakeProvider, build_provider
from app.ai.provider import MealInput, ProviderError, ProviderTimeout
from app.config import Settings


@pytest.fixture(autouse=True)
def _isolated_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)


def settings(**values: object) -> Settings:
    return Settings(_env_file=None, **values)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("mode", "error"), [("timeout", ProviderTimeout), ("error", ProviderError)]
)
def test_failure_raises_after_exactly_one_call(mode: FakeMode, error: type[Exception]) -> None:
    provider = FakeProvider(mode)
    with pytest.raises(error):
        provider.estimate(MealInput(text="sample"))
    assert provider.calls == 1


def test_timeout_is_a_provider_error() -> None:
    assert issubclass(ProviderTimeout, ProviderError)


def test_bad_output_is_returned_raw_and_is_not_json() -> None:
    result = FakeProvider("bad_output").estimate(MealInput(text="sample"))
    with pytest.raises(json.JSONDecodeError):
        json.loads(result.raw_output)


@pytest.mark.parametrize("values", [{}, {"text": "sample", "image": b"x"}])
def test_meal_input_needs_exactly_one_source(values: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="exactly one"):
        MealInput(**values)  # type: ignore[arg-type]


def test_defaults_fail_closed() -> None:
    defaults = settings()
    assert defaults.app_env == "production"
    assert defaults.ai_daily_call_limit == 0
    with pytest.raises(RuntimeError, match="not allowed in production"):
        build_provider(defaults)


def test_gemini_needs_a_key_and_a_model() -> None:
    with pytest.raises(RuntimeError, match="AI_PROVIDER_KEY"):
        build_provider(settings(app_env="test", ai_provider="gemini"))


def test_unknown_provider_is_refused() -> None:
    with pytest.raises(RuntimeError):
        build_provider(settings(app_env="test", ai_provider="other"))


def test_negative_daily_cap_is_rejected() -> None:
    with pytest.raises(ValueError):
        settings(ai_daily_call_limit=-1)


def test_secrets_are_masked_in_settings_repr() -> None:
    shown = repr(
        settings(ai_provider_key="canary-key", database_url="postgresql://u:canary-pw@h/d")
    )
    assert "canary" not in shown
