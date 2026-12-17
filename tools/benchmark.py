"""Representative small and large workload benchmarks for DataVault."""

from __future__ import annotations

import time
from collections.abc import Callable

from datavault.schema import Field, Schema


def _measure(name: str, fn: Callable[[], None], iterations: int = 1) -> float:
    start = time.perf_counter()
    for _ in range(iterations):
        fn()
    elapsed = time.perf_counter() - start
    print(f"{name}: {elapsed * 1000:.2f} ms ({iterations}x)")
    return elapsed


def main() -> None:
    schema = Schema(
        {
            "id": Field(int, required=True),
            "name": Field(str, required=True),
            "active": Field(bool, required=False),
        }
    )
    small_batch = [{"id": i, "name": f"user-{i}", "active": i % 2 == 0} for i in range(100)]
    large_batch = [{"id": i, "name": f"user-{i}", "active": i % 2 == 0} for i in range(5000)]

    _measure("schema.validate (100 records)", lambda: [schema.validate(r) for r in small_batch])
    _measure("schema.validate (5000 records)", lambda: [schema.validate(r) for r in large_batch])


if __name__ == "__main__":
    main()
