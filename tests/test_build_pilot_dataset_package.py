from __future__ import annotations

import json
import sys
from pathlib import Path


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import build_pilot_dataset_package as bpkg  # noqa: E402
import create_dummy_dataset as cdd  # noqa: E402
import create_intake_manifest as cim  # noqa: E402


PROJECT_ROOT = Path(__file__).parent.parent
DATASET_CONFIG = PROJECT_ROOT / "configs" / "dataset.example.yaml"
TRAINING_CONFIG = PROJECT_ROOT / "configs" / "training.example.yaml"


def _write_json(path: Path, payload: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def _make_source(tmp_path: Path, *, name: str = "dummy_source", count: int = 9) -> Path:
    source = tmp_path / name
    cdd.run_create_dummy_dataset(source, count=count, apply=True)
    return source


def _write_intake(source: Path, path: Path, *, privacy_reviewed: bool = True) -> Path:
    manifest = cim.build_intake_manifest(
        source=source,
        source_description="Synthetic package fixture",
        consent_confirmed=True,
        privacy_reviewed=privacy_reviewed,
        contains_real_people=False,
        face_blurring_applied=False,
    )
    return _write_json(path, manifest)


def _config(
    tmp_path: Path,
    *,
    source: Path,
    output: Path | None = None,
    intake_manifest: Path | None = None,
    allow_dummy: bool = True,
    privacy_required: bool = True,
) -> dict:
    output = output or (tmp_path / "package_yolo")
    return {
        "package_version": "test-package-v0.1",
        "source": str(source),
        "output": str(output),
        "dataset_config": str(DATASET_CONFIG),
        "training_config": str(TRAINING_CONFIG),
        "intake_manifest": str(intake_manifest or (tmp_path / "intake_manifest.json")),
        "dataset_manifest": str(tmp_path / "dataset_manifest.json"),
        "report_output": str(tmp_path / "pilot_package_report.json"),
        "train": 0.7,
        "val": 0.2,
        "test": 0.1,
        "privacy_required": privacy_required,
        "allow_dummy": allow_dummy,
    }


def _context(config: dict) -> bpkg.PackageContext:
    return bpkg.context_from_config(config)


def test_config_parse_and_context_resolution(tmp_path: Path) -> None:
    source = _make_source(tmp_path)
    config_path = _write_json(tmp_path / "package.json", _config(tmp_path, source=source))

    config = bpkg.load_package_config(config_path)
    ctx = _context(config)

    assert config["package_version"] == "test-package-v0.1"
    assert ctx.source == source
    assert ctx.dataset_config == DATASET_CONFIG
    assert ctx.training_config == TRAINING_CONFIG


def test_dry_run_report_does_not_write_output(tmp_path: Path) -> None:
    source = _make_source(tmp_path)
    intake = _write_intake(source, tmp_path / "intake_manifest.json")
    output = tmp_path / "package_yolo"
    report_output = tmp_path / "pilot_package_report.json"
    config = _config(tmp_path, source=source, output=output, intake_manifest=intake)
    config["report_output"] = str(report_output)

    result = bpkg.build_pilot_dataset_package(_context(config), apply=False)

    assert result.status == "PACKAGE_DRY_RUN_READY"
    assert result.exit_code == 0
    assert output.exists() is False
    assert report_output.exists() is False
    assert result.report["counts"] == {"images": 0, "labels": 0, "bboxes": 0}


def test_missing_intake_manifest_not_ready(tmp_path: Path) -> None:
    source = _make_source(tmp_path)
    config = _config(tmp_path, source=source, intake_manifest=tmp_path / "missing.json")

    result = bpkg.build_pilot_dataset_package(_context(config), apply=False)

    assert result.status == "NOT_READY_INTAKE_MANIFEST"
    assert result.exit_code == 0


def test_privacy_not_reviewed_not_ready(tmp_path: Path) -> None:
    source = _make_source(tmp_path)
    intake = _write_intake(source, tmp_path / "intake_manifest.json", privacy_reviewed=False)
    config = _config(tmp_path, source=source, intake_manifest=intake)

    result = bpkg.build_pilot_dataset_package(_context(config), apply=False)

    assert result.status == "NOT_READY_PRIVACY_REVIEW"
    assert result.exit_code == 0


def test_valid_dummy_package_with_allow_dummy_ready(tmp_path: Path) -> None:
    source = _make_source(tmp_path)
    intake = _write_intake(source, tmp_path / "intake_manifest.json")
    config = _config(tmp_path, source=source, intake_manifest=intake, allow_dummy=True)

    result = bpkg.build_pilot_dataset_package(_context(config), apply=True)

    assert result.status == "PACKAGE_READY"
    assert result.exit_code == 0
    assert result.report["counts"]["images"] == 9
    assert result.report["counts"]["bboxes"] > 0
    assert Path(config["dataset_manifest"]).exists()
    assert Path(config["report_output"]).exists()


def test_report_metadata_only_no_embedded_media(tmp_path: Path) -> None:
    source = _make_source(tmp_path)
    intake = _write_intake(source, tmp_path / "intake_manifest.json")
    config = _config(tmp_path, source=source, intake_manifest=intake, allow_dummy=True)

    result = bpkg.build_pilot_dataset_package(_context(config), apply=True)
    report_text = json.dumps(result.report)

    assert result.status == "PACKAGE_READY"
    assert "base64" not in report_text.lower()
    assert "data:image" not in report_text.lower()
    assert ".mp4" not in report_text.lower()
    assert ".pt" not in report_text.lower()


def test_forbidden_artifact_source_policy_violation(tmp_path: Path) -> None:
    source = _make_source(tmp_path)
    (source / "bad.pt").write_bytes(b"not a model")
    intake = _write_intake(source, tmp_path / "intake_manifest.json")
    config = _config(tmp_path, source=source, intake_manifest=intake, allow_dummy=True)

    result = bpkg.build_pilot_dataset_package(_context(config), apply=False)

    assert result.status == "PACKAGE_POLICY_VIOLATION"
    assert result.exit_code == 1
    assert result.report["forbidden_artifacts"]


def test_dummy_source_requires_allow_dummy(tmp_path: Path) -> None:
    source = _make_source(tmp_path)
    intake = _write_intake(source, tmp_path / "intake_manifest.json")
    config = _config(tmp_path, source=source, intake_manifest=intake, allow_dummy=False)

    result = bpkg.build_pilot_dataset_package(_context(config), apply=False)

    assert result.status == "PACKAGE_POLICY_VIOLATION"
    assert result.exit_code == 1


def test_cli_helper_error_is_controlled_status(tmp_path: Path, capsys) -> None:
    source = _make_source(tmp_path)
    intake = _write_intake(source, tmp_path / "intake_manifest.json")
    config = _config(tmp_path, source=source, intake_manifest=intake)
    config["train"] = 0.9
    config["val"] = 0.9
    config["test"] = 0.1
    config_path = _write_json(tmp_path / "bad_package.json", config)

    code = bpkg.main(["--config", str(config_path), "--dry-run"])

    captured = capsys.readouterr()
    assert code == 1
    assert "PILOT DATASET PACKAGE: PACKAGE_POLICY_VIOLATION" in captured.out
