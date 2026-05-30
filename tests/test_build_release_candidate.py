from __future__ import annotations

import json
import sys
from pathlib import Path


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import build_release_candidate as brc  # noqa: E402


def _write_release_source(root: Path) -> None:
    for rel in brc.REQUIRED_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if rel.endswith(".json"):
            path.write_text("{}", encoding="utf-8")
        elif rel == "VERSION":
            path.write_text("v1.0.0-rc2\n", encoding="utf-8")
        else:
            path.write_text(f"dummy file for {rel}\n", encoding="utf-8")


def test_build_creates_package_and_manifest(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()
    _write_release_source(root)

    (root / "reports" / "demo").mkdir(parents=True, exist_ok=True)
    (root / "reports" / "demo" / "demo_report.md").write_text("# report\n", encoding="utf-8")

    output = tmp_path / "release" / "candidate"
    result = brc.build_release_candidate(root, output)

    assert result.passed is True
    assert (output / "VERSION").exists()
    assert (output / "RELEASE_MANIFEST.json").exists()
    assert (output / "package_manifest.json").exists()

    package_manifest = json.loads((output / "package_manifest.json").read_text(encoding="utf-8"))
    assert "copied_files" in package_manifest
    assert "README.md" in package_manifest["copied_files"]
    assert "FIELD_PILOT_REPORT_GUIDE.md" in package_manifest["copied_files"]
    assert package_manifest["version"] == "v1.0.0-rc2"


def test_build_does_not_copy_forbidden_workspace_dirs(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()
    _write_release_source(root)

    (root / ".venv" / "bin").mkdir(parents=True, exist_ok=True)
    (root / ".venv" / "bin" / "python").write_text("binary", encoding="utf-8")
    (root / "runs").mkdir(parents=True, exist_ok=True)
    (root / "runs" / "events.out").write_text("x", encoding="utf-8")

    output = tmp_path / "release" / "candidate"
    result = brc.build_release_candidate(root, output)

    assert result.passed is True
    assert not (output / ".venv").exists()
    assert not (output / "runs").exists()


def test_missing_required_doc_returns_controlled_fail(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()
    _write_release_source(root)
    (root / "FINAL_DEMO_GUIDE.md").unlink()

    result = brc.build_release_candidate(root, tmp_path / "out")
    assert result.passed is False
    assert "FINAL_DEMO_GUIDE.md" in result.missing_required_files
