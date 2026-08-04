"""Repo-relative paths only — never hardcode absolute home paths for public surfaces."""

from __future__ import annotations

from pathlib import Path


def repo_root() -> Path:
    """Return monorepo root (parent of src/)."""
    return Path(__file__).resolve().parents[2]


def demos_dir() -> Path:
    return repo_root() / "demos"


def registry_path() -> Path:
    return demos_dir() / "registry.yaml"
