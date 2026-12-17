"""URL scheme and SSRF safety validation for optional download helpers."""

from __future__ import annotations

import ipaddress
from collections.abc import Sequence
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
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("disallowed embedded credentials in URL")
    if not allow_private:
        lowered = host.lower()
        if lowered in ("localhost", "127.0.0.1", "::1") or lowered.endswith(
            (".local", ".internal", ".localhost")
        ):
            raise ValueError(f"disallowed local host: {host!r}")
        try:
            ip = ipaddress.ip_address(host)
            if (
                ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_multicast
                or ip.is_reserved
                or ip.is_unspecified
            ):
                raise ValueError(f"disallowed private/loopback IP: {host!r}")
        except ValueError as exc:
            if "disallowed" in str(exc):
                raise
    return url.strip()


def is_safe_http_url(
    url: str,
    *,
    allow_http: bool = False,
    allow_private: bool = False,
) -> bool:
    """Return True if ``url`` passes :func:`validate_http_url`, else False."""
    try:
        validate_http_url(url, allow_http=allow_http, allow_private=allow_private)
    except ValueError:
        return False
    return True


def validate_download_url(
    url: str,
    *,
    allowed_hosts: Sequence[str],
    allow_http: bool = False,
) -> str:
    """Validate ``url`` for SSRF safety and require its hostname to be in ``allowed_hosts``."""
    validated = validate_http_url(url, allow_http=allow_http, allow_private=False)
    host = (urlparse(validated).hostname or "").lower()
    allow_set = {h.strip().lower() for h in allowed_hosts if h.strip()}
    if host not in allow_set:
        raise ValueError(f"host {host!r} is not in allowed_hosts")
    return validated
