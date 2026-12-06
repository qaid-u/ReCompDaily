"""POST /api/v1/estimates/photo (FR-010, TH-03, NFR-004, NFR-005). FakeProvider only."""

import io
from typing import Any

import pytest
from PIL import Image

from app.ai.fake import FakeProvider
from app.ai.photo import MAX_BYTES, BadPhoto, clean_photo
from app.ai.provider import MealInput, ProviderResult
from tests.test_estimates_api import MemoryMeter, client

URL = "/api/v1/estimates/photo"
JPEG = {"Content-Type": "image/jpeg"}


def jpeg(size: tuple[int, int] = (40, 30), **save: Any) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, "red").save(out, "JPEG", **save)
    return out.getvalue()


class Spy(FakeProvider):
    def __init__(self) -> None:
        super().__init__()
        self.seen: list[MealInput] = []

    def estimate(self, meal: MealInput) -> ProviderResult:
        self.seen.append(meal)
        return super().estimate(meal)


def test_a_photo_gives_a_draft_after_one_call_with_a_photo_log_row() -> None:
    spy, meter = Spy(), MemoryMeter()
    response = client(spy, meter=meter).post(URL, content=jpeg(), headers=JPEG)
    assert response.status_code == 200
    assert response.json()["items"][0]["name"] == "Sample food"
    assert (len(spy.seen), meter.finished) == (1, [("ok", None)])
    assert spy.seen[0].text is None


def test_the_provider_gets_a_jpeg_without_metadata() -> None:
    exif = Image.Exif()
    exif[0x010F] = "PrivateMaker"
    exif.get_ifd(0x8825)[1] = "N"  # a GPS entry
    spy = Spy()
    client(spy).post(URL, content=jpeg(exif=exif), headers=JPEG)
    sent = spy.seen[0].image
    assert sent is not None
    assert b"PrivateMaker" not in sent
    with Image.open(io.BytesIO(sent)) as image:
        assert image.format == "JPEG"
        assert not image.getexif()


@pytest.mark.parametrize(
    ("headers", "body", "status", "code"),
    [
        ({"Content-Type": "image/png"}, b"x", 415, "photo_invalid"),
        ({}, b"x", 415, "photo_invalid"),
        (JPEG, b"GIF89a not a jpeg", 422, "photo_invalid"),
        (JPEG, b"\xff\xd8\xff garbage", 422, "photo_invalid"),
        (JPEG, jpeg()[:60], 422, "photo_invalid"),
        (JPEG, jpeg((2100, 2100), quality=1), 422, "photo_invalid"),  # over 4 megapixels
        (JPEG, b"\xff\xd8\xff" + b"0" * MAX_BYTES, 413, "photo_too_large"),
    ],
)
def test_a_bad_photo_is_refused_with_zero_calls(
    headers: dict[str, str], body: bytes, status: int, code: str
) -> None:
    spy, meter = Spy(), MemoryMeter()
    response = client(spy, meter=meter).post(URL, content=body, headers=headers)
    assert (response.status_code, response.json()["code"]) == (status, code)
    assert spy.seen == [] and meter.used == 0


def test_the_cap_applies_to_photos() -> None:
    spy = Spy()
    response = client(spy, meter=MemoryMeter(used=20)).post(URL, content=jpeg(), headers=JPEG)
    assert (response.status_code, response.json()["code"]) == (429, "ai_cap_reached")
    assert spy.seen == []


def test_a_failed_estimate_keeps_nothing_and_counts() -> None:
    meter = MemoryMeter()
    response = client(FakeProvider("timeout"), meter=meter).post(URL, content=jpeg(), headers=JPEG)
    assert (response.status_code, response.json()["code"]) == (504, "estimate_timeout")
    assert meter.used == 1


def test_clean_photo_rejects_a_non_jpeg_signature() -> None:
    with pytest.raises(BadPhoto):
        clean_photo(b"not an image")

