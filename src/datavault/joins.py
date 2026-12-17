"""Streaming joins and bounded-memory lookup indexes for record iterables."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from typing import Any


def _extract_key(record: Mapping[str, Any], keys: str | Sequence[str]) -> tuple[Any, ...]:
    if isinstance(keys, str):
        return (record.get(keys),)
    return tuple(record.get(k) for k in keys)


class LookupIndex:
    """In-memory hash index over a finite right-hand record stream.

    Memory usage is bounded by ``max_entries`` (number of indexed records).
    """

    def __init__(
        self,
        records: Iterable[Mapping[str, Any]],
        *,
        on: str | Sequence[str],
        max_entries: int | None = None,
    ) -> None:
        if max_entries is not None and max_entries < 0:
            raise ValueError("max_entries must be non-negative")
        self._keys = (on,) if isinstance(on, str) else tuple(on)
        if not self._keys:
            raise ValueError("on must specify at least one key")
        self._buckets: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
        self._count = 0
        for record in records:
            if max_entries is not None and self._count >= max_entries:
                raise ValueError(f"LookupIndex exceeded max_entries={max_entries}")
            key = _extract_key(record, self._keys)
            self._buckets.setdefault(key, []).append(dict(record))
            self._count += 1

    @property
    def keys(self) -> tuple[str, ...]:
        """Return the indexed key field names."""
        return self._keys

    def __len__(self) -> int:
        return self._count

    def lookup(self, key: Any | tuple[Any, ...]) -> tuple[dict[str, Any], ...]:
        """Return matching records for a single key value or key tuple."""
        normalized = (key,) if len(self._keys) == 1 and not isinstance(key, tuple) else tuple(key)
        return tuple(self._buckets.get(normalized, ()))


def stream_join(
    left: Iterable[Mapping[str, Any]],
    right: LookupIndex | Iterable[Mapping[str, Any]],
    *,
    on: str | Sequence[str],
    how: str = "inner",
    right_prefix: str = "right_",
    max_right_entries: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Stream-join ``left`` records against a ``right`` LookupIndex or iterable.

    Only ``right`` is materialized in memory (bounded by ``max_right_entries``);
    ``left`` is streamed lazily one record at a time.
    """
    if how not in ("inner", "left"):
        raise ValueError(f"unsupported join mode: {how!r} (expected 'inner' or 'left')")

    index = (
        right
        if isinstance(right, LookupIndex)
        else LookupIndex(right, on=on, max_entries=max_right_entries)
    )
    left_keys = (on,) if isinstance(on, str) else tuple(on)

    for left_rec in left:
        key = _extract_key(left_rec, left_keys)
        matches = index.lookup(key)
        if not matches:
            if how == "left":
                yield dict(left_rec)
            continue
        for right_rec in matches:
            merged = dict(left_rec)
            for rkey, rval in right_rec.items():
                if rkey in index.keys:
                    continue
                target_key = f"{right_prefix}{rkey}" if rkey in merged else rkey
                merged[target_key] = rval
            yield merged


def anti_join(
    left: Iterable[Mapping[str, Any]],
    right: LookupIndex | Iterable[Mapping[str, Any]],
    *,
    on: str | Sequence[str],
    max_right_entries: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield ``left`` records that have no matching key in ``right``."""
    index = (
        right
        if isinstance(right, LookupIndex)
        else LookupIndex(right, on=on, max_entries=max_right_entries)
    )
    left_keys = (on,) if isinstance(on, str) else tuple(on)
    for left_rec in left:
        if not index.lookup(_extract_key(left_rec, left_keys)):
            yield dict(left_rec)


def semi_join(
    left: Iterable[Mapping[str, Any]],
    right: LookupIndex | Iterable[Mapping[str, Any]],
    *,
    on: str | Sequence[str],
    max_right_entries: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield ``left`` records that have at least one matching key in ``right``."""
    index = (
        right
        if isinstance(right, LookupIndex)
        else LookupIndex(right, on=on, max_entries=max_right_entries)
    )
    left_keys = (on,) if isinstance(on, str) else tuple(on)
    for left_rec in left:
        if index.lookup(_extract_key(left_rec, left_keys)):
            yield dict(left_rec)
