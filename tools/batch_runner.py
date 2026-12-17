"""Reusable deterministic batch runner for DataVault development tasks."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

GH_EXE = r"C:\Program Files\GitHub CLI\gh.exe"


@dataclass(frozen=True)
class BatchTask:
    """Single atomic development task."""

    name: str
    commit_message: str
    files: tuple[str, ...]
    test_paths: tuple[str, ...]
    mypy_paths: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()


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


def _load_state(path: Path) -> dict[str, Any]:
    if path.is_file():
        return dict(json.loads(path.read_text(encoding="utf-8")))
    return {"completed_tasks": [], "failed_tasks": [], "merged_branches": []}


def _save_state(path: Path, state: dict[str, Any]) -> None:
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def run_manifest(
    manifest_path: Path,
    *,
    state_path: Path,
    integrate: bool = False,
    continue_on_error: bool = True,
) -> int:
    """Execute a persistent JSON backlog manifest with resume and PR integration."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    state = _load_state(state_path)
    completed: set[str] = set(state.get("completed_tasks", []))
    merged: set[str] = set(state.get("merged_branches", []))

    for group in manifest.get("groups", []):
        branch = group["branch"]
        if branch in merged:
            print(f"Skipping already merged group: {branch}")
            continue

        if integrate:
            if _run(["git", "checkout", "-B", branch, "main"]) != 0:
                return 1

        group_tasks = [
            BatchTask(
                name=t["id"],
                commit_message=t["commit_message"],
                files=tuple(t["files"]),
                test_paths=tuple(t["test_paths"]),
                mypy_paths=tuple(t.get("mypy_paths", ())),
                depends_on=tuple(t.get("depends_on", ())),
            )
            for t in group.get("tasks", [])
        ]

        for task in group_tasks:
            if task.name in completed:
                print(f"Skipping completed task: {task.name}")
                continue
            if any(dep not in completed for dep in task.depends_on):
                print(f"Skipping {task.name}: unmet dependencies {task.depends_on}")
                continue
            rc = execute_batch([task])
            if rc != 0:
                state.setdefault("failed_tasks", []).append(task.name)
                _save_state(state_path, state)
                if not continue_on_error:
                    return 1
                continue
            completed.add(task.name)
            state["completed_tasks"] = sorted(completed)
            _save_state(state_path, state)

        if integrate:
            if (
                _run([sys.executable, "-m", "pytest", "-q"]) != 0
                or _run(["ruff", "check", "."]) != 0
                or _run(["mypy", "src"]) != 0
            ):
                return 1
            if _run(["git", "push", "-u", "origin", branch]) != 0:
                return 1
            if (
                _run(
                    [
                        GH_EXE,
                        "pr",
                        "create",
                        "--head",
                        branch,
                        "--base",
                        "main",
                        "--title",
                        group["pr_title"],
                        "--body",
                        group.get("pr_body", group["pr_title"]),
                    ]
                )
                != 0
            ):
                return 1
            if _run([GH_EXE, "pr", "merge", branch, "--merge", "--delete-branch"]) != 0:
                return 1
            if (
                _run(["git", "checkout", "main"]) != 0
                or _run(["git", "pull", "origin", "main"]) != 0
            ):
                return 1
            merged.add(branch)
            state["merged_branches"] = sorted(merged)
            _save_state(state_path, state)

    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for batch_runner."""
    parser = argparse.ArgumentParser(description="DataVault Batch Runner")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--state", type=Path, default=Path(".batch_state.json"))
    parser.add_argument("--integrate", action="store_true")
    args = parser.parse_args(argv)
    return run_manifest(args.manifest, state_path=args.state, integrate=args.integrate)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
