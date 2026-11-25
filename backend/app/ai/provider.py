from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class MealInput:
    """Exactly one of text or image (JPEG bytes)."""

    text: str | None = None
    image: bytes | None = None

    def __post_init__(self) -> None:
        if (self.text is None) == (self.image is None):
            raise ValueError("provide exactly one of text or image")


@dataclass(frozen=True)
class ProviderResult:
    """Untrusted model output; the caller must validate it."""

    raw_output: str
    model: str
    tokens_in: int | None = None
    tokens_out: int | None = None


class ProviderError(Exception):
    pass


class ProviderTimeout(ProviderError):
    pass


class EstimateProvider(Protocol):
    def estimate(self, meal: MealInput) -> ProviderResult: ...
