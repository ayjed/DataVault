"""Tests for tools.batch_runner manifest execution and resume."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.batch_runner import run_manifest


def test_run_manifest_skips_completed_and_tracks_state(tmp_path: Path) -> None:
    manifest = {
        "groups": [
            {
                "branch": "feat/test",
                "pr_title": "test",
                "tasks": [
                    {
                        "id": "t1",
                        "commit_message": "feat: t1",
                        "files": ["a.py"],
                        "test_paths": ["tests/test_a.py"],
                    }
                ],
            }
        ]
    }
    mpath = tmp_path / "manifest.json"
    spath = tmp_path / "state.json"
    mpath.write_text(json.dumps(manifest), encoding="utf-8")
    spath.write_text(
        json.dumps({"completed_tasks": ["t1"], "merged_branches": []}), encoding="utf-8"
    )

    assert run_manifest(mpath, state_path=spath, integrate=False) == 0
