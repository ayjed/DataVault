"""JSON Pointer parsing and safe nested mapping/sequence access."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

MISSING = object()


def split_pointer(pointer: str) -> tuple[str, ...]:
    """Decode an RFC 6901 JSON Pointer; the empty string addresses the root."""
    if pointer == "":
        return ()
    if not pointer.startswith("/"):
        raise ValueError("a JSON Pointer must be empty or start with '/'")
    parts: list[str] = []
    for token in pointer[1:].split("/"):
        decoded: list[str] = []
        index = 0
        while index < len(token):
            char = token[index]
            if char != "~":
                decoded.append(char)
                index += 1
                continue
            if index + 1 >= len(token) or token[index + 1] not in "01":
                raise ValueError(f"invalid escape in JSON Pointer: {pointer!r}")
            decoded.append("~" if token[index + 1] == "0" else "/")
            index += 2
        parts.append("".join(decoded))
    return tuple(parts)


def escape_token(token: str) -> str:
    """Escape one path segment according to RFC 6901."""
    return token.replace("~", "~0").replace("/", "~1")


def get_path(value: Any, pointer: str, *, default: Any = MISSING) -> Any:
    """Read a JSON Pointer path, preserving the distinction between absent and null."""
    parts = split_pointer(pointer)
    current = value
    for part in parts:
        if isinstance(current, Mapping):
            if part not in current:
                return default
            current = current[part]
        elif isinstance(current, Sequence) and not isinstance(current, (str, bytes, bytearray)):
            if not part.isascii() or not part.isdecimal() or (len(part) > 1 and part[0] == "0"):
                return default
            index = int(part)
            if index >= len(current):
                return default
            current = current[index]
        else:
            return default
    return current
