from __future__ import annotations

import sys
from pathlib import Path


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import final_project_audit as fpa  # noqa: E402


def _write_required_docs(root: Path) -> None:
    (root / "README.md").write_text(
        "\n".join(
            [
                "# README",
                "## Evre 11A/11B/11C",
                "preview policy documented",
                "HOMOGRAPHY_GUIDE.md",
                "FINAL_DEMO_GUIDE.md",
            ]
        ),
        encoding="utf-8",
    )
    (root / "PRIVACY_CHECKLIST.md").write_text(
        "/camera/frame\n/loop/frame\nraw endpoint policy\n",
        encoding="utf-8",
    )
    (root / "HOMOGRAPHY_GUIDE.md").write_text("homography", encoding="utf-8")
    (root / "MEDIA_PREVIEW_POLICY.md").write_text("preview policy", encoding="utf-8")
    (root / "FINAL_DEMO_GUIDE.md").write_text("demo guide", encoding="utf-8")
    (root / "FINAL_DELIVERY_CHECKLIST.md").write_text("delivery", encoding="utf-8")
    (root / "DEMO_REPORT_GUIDE.md").write_text("report guide", encoding="utf-8")
    (root / "FIELD_PILOT_REPORT_GUIDE.md").write_text("field pilot report guide", encoding="utf-8")
    (root / "FIELD_PILOT_DECISION_POLICY.md").write_text("field pilot decision policy", encoding="utf-8")
    (root / "HALL_PILOT_READINESS_CHECKLIST.md").write_text("hall pilot readiness checklist", encoding="utf-8")
    (root / "FIELD_VALIDATION_GUIDE.md").write_text("field validation guide", encoding="utf-8")
    (root / "VENUE_TEST_REPORT_TEMPLATE.md").write_text("venue test report template", encoding="utf-8")


def test_audit_pass_minimal_repo(tmp_path: Path) -> None:
    _write_required_docs(tmp_path)
    result = fpa.run_final_project_audit(tmp_path)
    assert result.passed is True


def test_audit_fails_when_required_doc_missing(tmp_path: Path) -> None:
    _write_required_docs(tmp_path)
    (tmp_path / "FINAL_DEMO_GUIDE.md").unlink()
    result = fpa.run_final_project_audit(tmp_path)
    assert result.passed is False
    assert any("missing docs" in step.message for step in result.steps)


def test_audit_detects_forbidden_model_artifact(tmp_path: Path) -> None:
    _write_required_docs(tmp_path)
    (tmp_path / "models").mkdir(parents=True, exist_ok=True)
    (tmp_path / "models" / "last.pt").write_text("dummy", encoding="utf-8")
    result = fpa.run_final_project_audit(tmp_path)
    assert result.passed is False
    assert any("forbidden artifacts" in step.message for step in result.steps)


def test_audit_allows_sample_image_exception(tmp_path: Path) -> None:
    _write_required_docs(tmp_path)
    (tmp_path / "data" / "samples").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "samples" / "dummy.png").write_text("not-real-image", encoding="utf-8")
    result = fpa.run_final_project_audit(tmp_path)
    assert result.passed is True
