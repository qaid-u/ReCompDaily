"""How a quantity, a calorie or macro value, or a target override may be sent in.

Only plain text such as "150" or "0.5". The browser reads exactly these, so what it
shows and scales is what gets stored. It cannot read "3e2", "+300" or "300.000".
A JSON number is refused too: it passes through binary floating point.
"""

import re
from decimal import Decimal
from typing import Annotated

from pydantic import BeforeValidator, Field

# The digits 0 to 9 only, as in frontend/src/entries/draftMath.ts. \d allows more.
_PLAIN = re.compile(r"[0-9]+(\.[0-9]{0,2})?|\.[0-9]{1,2}")
_SPACES = " \t\r\n"


def _plain_number(value: object) -> object:
    if isinstance(value, Decimal):
        return value  # from the database or this code: a request cannot hold one
    # Only ordinary spaces are trimmed. strip() would also remove control characters
    # that the browser keeps, so it could not have read the number.
    if isinstance(value, str) and _PLAIN.fullmatch(text := value.strip(_SPACES)):
        return text
    raise ValueError("must be a plain number like 150 or 0.5, with up to 2 decimal places")


PlainNumber = BeforeValidator(_plain_number)

# Zero or more. The upper bound and the places match the numeric(8,2) columns.
Amount = Annotated[Decimal, Field(ge=0, le=Decimal("999999.99"), decimal_places=2), PlainNumber]
