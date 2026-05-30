from __future__ import annotations

import sys
from pathlib import Path


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import export_presentation_package as epp  # noqa: E402


def _write_presentation_source(root: Path) -> None:
    for rel in epp.REQUIRED_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"content for {rel}\n", encoding="utf-8")


def test_export_presentation_package_created_and_required_docs_copied(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()
    _write_presentation_source(root)

    (root / "reports" / "demo").mkdir(parents=True, exist_ok=True)
    (root / "reports" / "demo" / "demo_report.md").write_text("# demo\n", encoding="utf-8")
    (root / "reports" / "field").mkdir(parents=True, exist_ok=True)
    (root / "reports" / "field" / "field_pilot_report.md").write_text("# field report\n", encoding="utf-8")

    output = tmp_path / "release" / "presentation"
    result = epp.export_presentation_package(root, output)

    assert result.passed is True
    for rel in epp.REQUIRED_FILES:
        assert (output / rel).exists()
    assert (output / "reports" / "demo" / "demo_report.md").exists()
    assert (output / "reports" / "field" / "field_pilot_report.md").exists()


def test_export_excludes_unrelated_forbidden_artifacts(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()
    _write_presentation_source(root)

    (root / "video.mp4").write_text("dummy", encoding="utf-8")
    (root / "model.pt").write_text("dummy", encoding="utf-8")

    output = tmp_path / "release" / "presentation"
    result = epp.export_presentation_package(root, output)

    assert result.passed is True
    assert not (output / "video.mp4").exists()
    assert not (output / "model.pt").exists()


def test_export_missing_required_docs_fails(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()
    _write_presentation_source(root)
    (root / "RELEASE_CANDIDATE.md").unlink()

    output = tmp_path / "release" / "presentation"
    result = epp.export_presentation_package(root, output)

    assert result.passed is False
    assert "RELEASE_CANDIDATE.md" in result.missing_required_files
