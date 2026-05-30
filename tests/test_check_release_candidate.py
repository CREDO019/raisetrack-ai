from __future__ import annotations

import json
import sys
from pathlib import Path


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import check_release_candidate as crc  # noqa: E402


def _make_candidate(root: Path) -> None:
    for rel in crc.REQUIRED_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if rel == "VERSION":
            path.write_text("v1.0.0-rc2\n", encoding="utf-8")
        elif rel == "RELEASE_MANIFEST.json":
            path.write_text(json.dumps({
                "version": "v1.0.0-rc2",
                "features": {
                    "web_preview_overlay": True,
                    "dashboard_auth": True,
                    "control_endpoint_protection": True,
                    "operator_roles_lite": True,
                }
            }), encoding="utf-8")
        elif rel.endswith(".json"):
            path.write_text(json.dumps({"ok": True}), encoding="utf-8")
        else:
            path.write_text("gizlilik demo pytest dashboard auth control endpoint\n", encoding="utf-8")

    (root / "PRIVACY_CHECKLIST.md").write_text("yüz tanıma dashboard auth control endpoint\n", encoding="utf-8")
    (root / "PRESENTATION_SCRIPT.md").write_text("gizlilik demo\n", encoding="utf-8")
    (root / "FINAL_TEST_COMMANDS.md").write_text("pytest final_project_audit dashboard auth\n", encoding="utf-8")


def test_release_candidate_check_pass(tmp_path: Path) -> None:
    candidate = tmp_path / "release"
    candidate.mkdir()
    _make_candidate(candidate)

    result = crc.run_release_candidate_check(candidate)
    assert result.passed is True


def test_release_candidate_missing_version_fails(tmp_path: Path) -> None:
    candidate = tmp_path / "release"
    candidate.mkdir()
    _make_candidate(candidate)
    (candidate / "VERSION").unlink()

    result = crc.run_release_candidate_check(candidate)
    assert result.passed is False
    assert any("missing required files" in step.message for step in result.steps)


def test_release_candidate_forbidden_artifact_fails(tmp_path: Path) -> None:
    candidate = tmp_path / "release"
    candidate.mkdir()
    _make_candidate(candidate)
    (candidate / "bad.pt").write_text("weights", encoding="utf-8")

    result = crc.run_release_candidate_check(candidate)
    assert result.passed is False
    assert any("forbidden artifacts" in step.message for step in result.steps)


def test_release_candidate_manifest_parse_fail(tmp_path: Path) -> None:
    candidate = tmp_path / "release"
    candidate.mkdir()
    _make_candidate(candidate)
    (candidate / "package_manifest.json").write_text("{not json}", encoding="utf-8")

    result = crc.run_release_candidate_check(candidate)
    assert result.passed is False
    assert any("parse error" in step.message for step in result.steps)


def test_release_candidate_manifest_version_invalid_fails(tmp_path: Path) -> None:
    candidate = tmp_path / "release"
    candidate.mkdir()
    _make_candidate(candidate)
    (candidate / "RELEASE_MANIFEST.json").write_text(json.dumps({
        "version": "v1.0.0-rc1",  # Invalid version for rc2 check
        "features": {
            "web_preview_overlay": True,
            "dashboard_auth": True,
            "control_endpoint_protection": True,
            "operator_roles_lite": True,
        }
    }), encoding="utf-8")

    result = crc.run_release_candidate_check(candidate)
    assert result.passed is False
    assert any("Expected version v1.0.0-rc2" in step.message for step in result.steps)


def test_release_candidate_manifest_missing_features_fails(tmp_path: Path) -> None:
    candidate = tmp_path / "release"
    candidate.mkdir()
    _make_candidate(candidate)
    (candidate / "RELEASE_MANIFEST.json").write_text(json.dumps({
        "version": "v1.0.0-rc2",
        "features": {
            "web_preview_overlay": True,
            # Missing other feature flags
        }
    }), encoding="utf-8")

    result = crc.run_release_candidate_check(candidate)
    assert result.passed is False
    assert any("Missing rc2 features" in step.message for step in result.steps)
