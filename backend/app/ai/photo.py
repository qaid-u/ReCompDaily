"""Checks and cleans a meal photo before any AI call (PRD section 7 photo pipeline, TH-03).

The photo lives only in memory: nothing here writes it to disk or logs it. The result is a
fresh JPEG with no metadata, so no location data reaches the provider (NFR-004).
"""

import io

from PIL import Image, UnidentifiedImageError

MAX_BYTES = 3 * 1024 * 1024
MAX_PIXELS = 4_000_000


class BadPhoto(Exception):
    """The upload is not a usable JPEG."""


def clean_photo(data: bytes) -> bytes:
    if not data.startswith(b"\xff\xd8\xff"):
        raise BadPhoto("not a JPEG")
    try:
        with Image.open(io.BytesIO(data), formats=["JPEG"]) as image:
            # The size is read from the header, so a pixel bomb is refused before decoding.
            if image.width * image.height > MAX_PIXELS:
                raise BadPhoto("too many pixels")
            image.load()
            # A new image drops EXIF, GPS and profiles: only the pixels are copied.
            clean = Image.new("RGB", image.size)
            clean.paste(image.convert("RGB"))
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise BadPhoto("unreadable image") from None
    out = io.BytesIO()
    clean.save(out, "JPEG", quality=85)
    return out.getvalue()
