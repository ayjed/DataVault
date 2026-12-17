"""URL scheme and SSRF safety validation for optional download helpers."""

from __future__ import annotations

import ipaddress
from urllib.parse import urlparse


def validate_http_url(
    url: str,
    *,
    allow_http: bool = False,
    allow_private: bool = False,
) -> str:
    """Validate that ``url`` uses https (or http if allowed) and is not a private/loopback host."""
    parsed = urlparse(url.strip())
    allowed_schemes = ("https", "http") if allow_http else ("https",)
    if parsed.scheme not in allowed_schemes:
        raise ValueError(f"disallowed URL scheme: {parsed.scheme!r}")
    host = parsed.hostname
    if not host:
        raise ValueError("URL must include a hostname")
    if not allow_private:
        if host.lower() in ("localhost", "127.0.0.1", "::1"):
            raise ValueError(f"disallowed local host: {host!r}")
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                raise ValueError(f"disallowed private/loopback IP: {host!r}")
        except ValueError as exc:
            if "disallowed" in str(exc):
                raise
    return url.strip()
