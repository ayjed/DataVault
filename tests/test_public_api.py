"""Smoke tests verifying all DataVault modules import cleanly."""

from __future__ import annotations

import importlib
import pkgutil

import datavault


def test_all_submodules_importable() -> None:
    for mod in pkgutil.iter_modules(datavault.__path__, prefix="datavault."):
        importlib.import_module(mod.name)
