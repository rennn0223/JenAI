"""Living release documents must distinguish candidate and published versions."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

from jenai import __version__

ROOT = Path(__file__).resolve().parents[2]
VERSIONED_DOCS = (
    ROOT / "docs" / "validation" / "TEST.md",
    ROOT / "docs" / "COMMANDS.md",
    ROOT / "docs" / "product" / "ROADMAP.md",
)


def test_release_version_is_consistent_across_package_lock_and_living_docs() -> None:
    with (ROOT / "pyproject.toml").open("rb") as handle:
        version = tomllib.load(handle)["project"]["version"]

    with (ROOT / "uv.lock").open("rb") as handle:
        packages = tomllib.load(handle)["package"]
    locked = next(package for package in packages if package["name"] == "jenai")

    assert __version__ == version
    assert locked["version"] == version
    assert (ROOT / "docs" / "releases" / f"v{version}.md").is_file()
    website_package = json.loads((ROOT / "website" / "package.json").read_text(encoding="utf-8"))
    website_lock = json.loads((ROOT / "website" / "package-lock.json").read_text(encoding="utf-8"))
    assert website_package["version"] == version
    assert website_lock["version"] == version
    assert website_lock["packages"][""]["version"] == version

    pattern = re.compile(r"對應版本:(?:\*\*)?v(\d+\.\d+\.\d+)")
    for path in VERSIONED_DOCS:
        text = path.read_text(encoding="utf-8")
        match = pattern.search(text)
        assert match is not None, f"{path.name} has no machine-checkable 對應版本"
        assert match.group(1) == version, f"{path.name} targets v{match.group(1)}, not v{version}"

    readme = (ROOT / "README.zh-TW.md").read_text(encoding="utf-8")
    english_readme = (ROOT / "README.md").read_text(encoding="utf-8")
    handoff = (ROOT / "docs" / "product" / "HANDOFF.md").read_text(encoding="utf-8")
    assert f"## 狀態（v{version}" in readme
    assert f"## Status (v{version}" in english_readme
    handoff_title = handoff.splitlines()[0]
    assert f"目前版本 v{version}" in handoff_title

    published_match = re.search(r"最近發布 v(\d+\.\d+\.\d+)", handoff_title)
    assert published_match is not None, "HANDOFF title must identify the latest published version"
    published_version = published_match.group(1)
    version_key = tuple(int(part) for part in version.split("."))
    published_key = tuple(int(part) for part in published_version.split("."))
    assert published_key <= version_key
    assert (ROOT / "docs" / "releases" / f"v{published_version}.md").is_file()

    test_manual = (ROOT / "docs" / "validation" / "TEST.md").read_text(encoding="utf-8")
    assert f"`JenAI {version}`" in test_manual


def test_v250_exact_hil_metrics_are_not_presented_as_formal_evidence_without_artifact() -> None:
    release = (ROOT / "docs" / "releases" / "v2.5.0.md").read_text(encoding="utf-8")
    has_exact_metrics = all(
        metric in release for metric in ("0.041 m", "0.140 rad", "0.035 m", "0.068 rad")
    )
    if has_exact_metrics:
        assert "UNVERIFIED_SESSION_OBSERVATION" in release
        assert "不可作為正式可稽核 HIL 證據" in release


def test_ci_covers_supported_python_versions() -> None:
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    match = re.search(r"python-version: \[([^\]]+)\]", workflow)

    assert match is not None, "CI must declare an explicit Python matrix"
    versions = json.loads(f"[{match.group(1)}]")
    assert versions == ["3.12", "3.13", "3.14"]
    assert "python-version: ${{ matrix.python-version }}" in workflow
