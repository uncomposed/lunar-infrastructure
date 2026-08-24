"""Small, dependency-free helpers for auditable reference-run manifests."""

from __future__ import annotations

import hashlib
import platform
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Iterable


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def source_tree_sha256(repo_root: Path) -> str:
    """Hash executable model inputs in stable path order."""

    paths = [
        *repo_root.joinpath("lunar_trade").glob("*.py"),
        *repo_root.joinpath("scripts").glob("*.py"),
        repo_root / "pyproject.toml",
        repo_root / "uv.lock",
    ]
    digest = hashlib.sha256()
    for path in sorted((p for p in paths if p.is_file()), key=lambda p: str(p)):
        digest.update(str(path.relative_to(repo_root)).encode("utf-8"))
        digest.update(b"\0")
        digest.update(bytes.fromhex(sha256_file(path)))
    return digest.hexdigest()


def _git(repo_root: Path, *args: str) -> str | None:
    completed = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if completed.returncode != 0:
        return None
    return completed.stdout.strip()


def reproducibility_metadata(
    repo_root: Path,
    *,
    external_data_files: Iterable[Path] = (),
) -> dict[str, object]:
    """Return the code, command, runtime, and data identity for a model run."""

    commit = _git(repo_root, "rev-parse", "HEAD")
    status = _git(repo_root, "status", "--porcelain")
    data_hashes = {
        str(path.resolve().relative_to(repo_root.resolve())): sha256_file(path)
        for path in sorted(external_data_files, key=lambda item: str(item))
        if path.is_file() and path.resolve().is_relative_to(repo_root.resolve())
    }
    return {
        "command": shlex.join(sys.argv),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "git_commit": commit or "not-a-git-worktree",
        "git_worktree_dirty": bool(status) if status is not None else None,
        "source_tree_sha256": source_tree_sha256(repo_root),
        "uv_lock_sha256": sha256_file(repo_root / "uv.lock"),
        "external_data_sha256": data_hashes,
    }
