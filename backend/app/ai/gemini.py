"""Gemini API adapter (free tier). Plain HTTPS from the standard library: no SDK, so no retries.

The key goes in a header, never the URL, and no error text carries the provider's reply.
The model name is the only setting the request takes from the environment besides the key.
"""

import base64
import json
import urllib.error
import urllib.request

from pydantic import SecretStr

from app.ai.estimate import INSTRUCTION, SCHEMA
from app.ai.provider import MealInput, ProviderError, ProviderResult, ProviderTimeout

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
TIMEOUT_SECONDS = 30  # PRD section 7: 30 s total
# Thinking tokens count against this cap, so it is well above the 1024 of the PRD proposal.
MAX_OUTPUT_TOKENS = 4096


class GeminiProvider:
    def __init__(self, key: SecretStr, model: str) -> None:
        self._key = key
        self._model = model

    def estimate(self, meal: MealInput) -> ProviderResult:
        if meal.text is not None:
            part: dict[str, object] = {"text": meal.text}
        elif meal.image is not None:
            part = {
                "inlineData": {
                    "mimeType": "image/jpeg",
                    "data": base64.b64encode(meal.image).decode(),
                }
            }
        else:
            raise ProviderError("nothing to estimate")
        body = {
            "systemInstruction": {"parts": [{"text": INSTRUCTION}]},
            "contents": [{"role": "user", "parts": [part]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": SCHEMA,
                "maxOutputTokens": MAX_OUTPUT_TOKENS,
                "thinkingConfig": {"thinkingLevel": "minimal"},
            },
        }
        request = urllib.request.Request(  # noqa: S310 - the URL is a fixed https address
            URL.format(model=self._model),
            data=json.dumps(body).encode(),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self._key.get_secret_value(),
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
                reply = json.load(response)
        except TimeoutError as error:
            raise ProviderTimeout("the AI provider timed out") from error
        except urllib.error.HTTPError as error:
            # The status only: the body could echo the request.
            raise ProviderError(f"the AI provider answered {error.code}") from None
        except (urllib.error.URLError, OSError, ValueError) as error:
            if isinstance(getattr(error, "reason", None), TimeoutError):
                raise ProviderTimeout("the AI provider timed out") from None
            raise ProviderError("the AI provider could not be reached") from None
        try:
            candidate = reply["candidates"][0]
            text = candidate["content"]["parts"][0]["text"]
            usage = reply.get("usageMetadata", {})
        except (KeyError, IndexError, TypeError):
            raise ProviderError("the AI provider reply had no text") from None
        if candidate.get("finishReason") not in (None, "STOP"):
            raise ProviderError("the AI provider reply was cut short")
        return ProviderResult(
            raw_output=text,
            model=self._model,
            tokens_in=usage.get("promptTokenCount"),
            tokens_out=usage.get("candidatesTokenCount"),
        )
