"""Reusable deterministic batch runner for DataVault development tasks."""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class BatchTask:
    """Single atomic development task."""

    name: str
    commit_message: str
    files: tuple[str, ...]
    test_paths: tuple[str, ...]
    mypy_paths: tuple[str, ...] = ()


def _run(cmd: list[str]) -> int:
    print(f"$ {' '.join(cmd)}", flush=True)
    return subprocess.run(cmd, check=False).returncode


def execute_batch(tasks: list[BatchTask]) -> int:
    """Validate and commit each task atomically; stop on first failure."""
    for task in tasks:
        print(f"\n=== Task: {task.name} ===", flush=True)
        if _run([sys.executable, "-m", "pytest", "-q", *task.test_paths]) != 0:
            print(f"FAILED pytest for {task.name}", file=sys.stderr)
            return 1
        if _run(["ruff", "check", *task.files]) != 0:
            print(f"FAILED ruff for {task.name}", file=sys.stderr)
            return 1
        if task.mypy_paths and _run(["mypy", *task.mypy_paths]) != 0:
            print(f"FAILED mypy for {task.name}", file=sys.stderr)
            return 1
        if _run(["git", "add", *task.files]) != 0:
            return 1
        if _run(["git", "commit", "-m", task.commit_message]) != 0:
            return 1
    return 0
