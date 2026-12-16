"""Validate Cloudflare Access assertions at the API origin."""

from __future__ import annotations

import re
from functools import lru_cache

import jwt
from jwt import PyJWKClient


@lru_cache(maxsize=4)
def _key_client(team_domain: str) -> PyJWKClient:
    return PyJWKClient(f"{team_domain}/cdn-cgi/access/certs", timeout=5)


def valid_access_assertion(token: str, team_domain: str, audience: str) -> bool:
    if not token or len(token) > 16384 or not audience:
        return False
    if not re.fullmatch(r"https://[a-z0-9][a-z0-9-]*\.cloudflareaccess\.com", team_domain):
        return False
    try:
        key = _key_client(team_domain).get_signing_key_from_jwt(token).key
        jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=audience,
            issuer=team_domain,
            options={"require": ["exp", "iss", "aud"]},
        )
    except (jwt.PyJWTError, OSError, ValueError):
        return False
    return True