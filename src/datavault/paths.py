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


def set_path(value: Any, pointer: str, replacement: Any, *, create: bool = False) -> Any:
    """Return a path-copied value with one JSON Pointer replaced.

    Missing mapping intermediates are created as objects only when ``create``
    is true. Lists require canonical non-negative indices; ``-`` appends at
    the final segment. Existing containers are never mutated.
    """
    parts = split_pointer(pointer)
    if not parts:
        return replacement

    def update(current: Any, index: int) -> Any:
        token = parts[index]
        final = index == len(parts) - 1
        if isinstance(current, Mapping):
            copied_mapping = dict(current)
            if final:
                copied_mapping[token] = replacement
                return copied_mapping
            if token in current:
                nested = current[token]
            else:
                if not create:
                    raise KeyError(f"missing path segment {token!r}")
                nested = {}
            copied_mapping[token] = update(nested, index + 1)
            return copied_mapping
        if isinstance(current, list):
            copied_list = list(current)
            if token == "-":
                if not final:
                    raise ValueError("'-' is only valid as the final list segment")
                copied_list.append(replacement)
                return copied_list
            if not token.isascii() or not token.isdecimal() or (len(token) > 1 and token[0] == "0"):
                raise ValueError(f"invalid list index {token!r}")
            child_index = int(token)
            if child_index == len(copied_list) and create:
                if final:
                    copied_list.append(replacement)
                else:
                    copied_list.append(update({}, index + 1))
                return copied_list
            if child_index >= len(copied_list):
                raise IndexError(f"list index {child_index} is out of range")
            if final:
                copied_list[child_index] = replacement
            else:
                copied_list[child_index] = update(copied_list[child_index], index + 1)
            return copied_list
        raise TypeError(f"cannot set through {type(current).__name__} at {token!r}")

    return update(value, 0)


def has_path(value: Any, pointer: str) -> bool:
    """Return True if JSON Pointer ``pointer`` resolves in ``value``."""
    return get_path(value, pointer) is not MISSING


def delete_path(value: Any, pointer: str) -> Any:
    """Return a shallow-copied structure with the target at ``pointer`` removed."""
    tokens = split_pointer(pointer)
    if not tokens:
        raise ValueError("cannot delete the root value")

    def remove(current: Any, index: int) -> Any:
        token = tokens[index]
        final = index == len(tokens) - 1
        if isinstance(current, Mapping):
            if token not in current:
                raise KeyError(f"missing path segment {token!r}")
            copied_mapping = dict(current)
            if final:
                del copied_mapping[token]
            else:
                copied_mapping[token] = remove(copied_mapping[token], index + 1)
            return copied_mapping
        if isinstance(current, list):
            if not token.isascii() or not token.isdecimal() or (len(token) > 1 and token[0] == "0"):
                raise ValueError(f"invalid list index {token!r}")
            child_index = int(token)
            if child_index >= len(current):
                raise IndexError(f"list index {child_index} is out of range")
            copied_list = list(current)
            if final:
                copied_list.pop(child_index)
            else:
                copied_list[child_index] = remove(copied_list[child_index], index + 1)
            return copied_list
        raise TypeError(f"cannot delete through {type(current).__name__} at {token!r}")

    return remove(value, 0)
