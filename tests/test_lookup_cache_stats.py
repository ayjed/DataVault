from __future__ import annotations

from datavault.lookup_cache import BoundedCache


def test_bounded_cache_stats_and_clear() -> None:
    cache: BoundedCache[str, int] = BoundedCache(max_size=2)
    cache.put("a", 1)
    assert cache.get("a") == 1
    assert cache.get("missing") is None
    assert cache.stats() == {"size": 1, "max_size": 2, "hits": 1, "misses": 1}

    cache.clear()
    assert cache.stats() == {"size": 0, "max_size": 2, "hits": 0, "misses": 0}
