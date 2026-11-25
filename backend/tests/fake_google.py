"""A stand-in for Google that signs real ID tokens, so Authlib's checks really run."""

import base64
import hashlib
import time
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit

import httpx2
from joserfc import jwt
from joserfc.jwk import RSAKey

ISSUER = "https://accounts.google.com"
KEY = RSAKey.generate_key(2048, {"kid": "test-key"})
OTHER_KEY = RSAKey.generate_key(2048, {"kid": "test-key"})


class FakeGoogle:
    def __init__(self, client_id: str, client_secret: str) -> None:
        self.client_id = client_id
        self.client_secret = client_secret
        self.grants: dict[str, dict[str, str]] = {}
        self.claims: dict[str, Any] = {}  # overrides; None removes a claim
        self.signing_key = KEY
        self.omit_id_token = False
        self.token_extra: dict[str, Any] = {}
        self.token_status = 200
        self.down = False
        self.calls = 0

    def transport(self) -> httpx2.MockTransport:
        return httpx2.MockTransport(self._handle)

    def approve(self, authorize_url: str, subject: str) -> str:
        """The user approves at Google; returns the query string of the callback."""
        asked = dict(parse_qsl(urlsplit(authorize_url).query))
        code = f"code-{self.calls}-{len(self.grants)}"
        self.grants[code] = asked | {"sub": subject}
        return urlencode({"code": code, "state": asked["state"]})

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        self.calls += 1
        if self.down:
            raise httpx2.ConnectError("Google is unreachable", request=request)
        if request.url.path == "/.well-known/openid-configuration":
            return httpx2.Response(
                200,
                json={
                    "issuer": ISSUER,
                    "authorization_endpoint": f"{ISSUER}/authorize",
                    "token_endpoint": f"{ISSUER}/token",
                    "jwks_uri": f"{ISSUER}/jwks",
                    "id_token_signing_alg_values_supported": ["RS256"],
                },
            )
        if request.url.path == "/jwks":
            return httpx2.Response(200, json={"keys": [KEY.as_dict(private=False)]})
        return self._token(request)

    def _token(self, request: httpx2.Request) -> httpx2.Response:
        refused = {"error": "invalid_grant", "error_description": f"bad {self.client_secret}"}
        if self.token_status != 200:
            return httpx2.Response(self.token_status, json=refused)
        form = dict(parse_qsl(request.content.decode()))
        grant = self.grants.pop(form.get("code", ""), None)  # codes work once
        basic = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()
        verifier = form.get("code_verifier", "").encode()
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier).digest()).rstrip(b"=")
        if (
            grant is None
            or request.headers.get("authorization") != f"Basic {basic}"
            or challenge.decode() != grant["code_challenge"]
            or form.get("redirect_uri") != grant["redirect_uri"]
        ):
            return httpx2.Response(400, json=refused)
        now = int(time.time())
        claims = {
            "iss": ISSUER,
            "aud": self.client_id,
            "sub": grant["sub"],
            "nonce": grant["nonce"],
            "iat": now,
            "exp": now + 3600,
        } | self.claims
        claims = {name: value for name, value in claims.items() if value is not None}
        body: dict[str, Any] = {"access_token": "test-access-token", "token_type": "Bearer"}
        if not self.omit_id_token:
            header = {"alg": "RS256", "kid": "test-key"}
            body["id_token"] = jwt.encode(header, claims, self.signing_key)
        return httpx2.Response(200, json=body | self.token_extra)
