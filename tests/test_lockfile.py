"""Headless checks for locked dependency floors and pinned workflow actions.

Intent sources: combined Dependabot vulnerability remediation on ``uv.lock``
(PRs #56, #67, #69, #70, and #71) and SHA-pinned GitHub Actions updates
(PR #65). These checks parse static repository files only.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
UV_LOCK_PATH = ROOT / "uv.lock"
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "test.yml"

# Minimum patched versions that close the patched Dependabot alerts on uv.lock.
# Pillow alert #162 (ImageMath) has no upstream patch yet and is excluded here.
PATCHED_DEPENDENCY_FLOORS: dict[str, tuple[int, ...]] = {
    "certifi": (2026, 10, 18),
    "filelock": (4, 3, 0),
    "pillow": (13, 0, 0),
    "setuptools": (84, 1, 0),
    "urllib3": (2, 8, 0),
    "virtualenv": (21, 14, 9),
}

_RELEASE_PREFIX = re.compile(r"^(\d+(?:\.\d+)*)")
_ACTION_USES = re.compile(r"^\s*uses:\s*([^\s#]+)")
_PINNED_ACTION = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")


def _release_tuple(version: str) -> tuple[int, ...]:
    match = _RELEASE_PREFIX.match(version)
    assert match is not None, f"cannot parse numeric release prefix from {version!r}"
    return tuple(int(part) for part in match.group(1).split("."))


def _locked_versions(lock_path: Path) -> dict[str, list[str]]:
    data = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    assert data.get("version") == 1
    versions: dict[str, list[str]] = {}
    for entry in data.get("package", []):
        name = str(entry["name"]).lower()
        versions.setdefault(name, []).append(str(entry["version"]))
    return versions


@pytest.mark.parametrize(
    ("package_name", "min_version"),
    sorted(PATCHED_DEPENDENCY_FLOORS.items()),
)
def test_uv_lock_meets_patched_dependency_floor(
    package_name: str,
    min_version: tuple[int, ...],
) -> None:
    locked = _locked_versions(UV_LOCK_PATH).get(package_name, [])

    assert locked, f"{package_name} is missing from uv.lock"
    below = [v for v in locked if _release_tuple(v) < min_version]
    assert below == [], (
        f"{package_name} locked below patched floor {min_version}: {below}"
    )


def test_workflow_actions_use_full_commit_sha_pins() -> None:
    uses_refs = [
        match.group(1)
        for line in WORKFLOW_PATH.read_text(encoding="utf-8").splitlines()
        if (match := _ACTION_USES.match(line)) is not None
    ]

    assert uses_refs, "expected at least one GitHub Action reference in test.yml"
    unpinned = [ref for ref in uses_refs if _PINNED_ACTION.match(ref) is None]
    assert unpinned == [], f"workflow actions must pin 40-char commit SHAs: {unpinned}"
