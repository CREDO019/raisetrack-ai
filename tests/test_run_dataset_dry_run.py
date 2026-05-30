from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import dataset_stats as ds  # noqa: E402
import run_dataset_dry_run as rdd  # noqa: E402
import validate_yolo_dataset as vyd  # noqa: E402

PROJECT_ROOT = Path(__file__).parent.parent
FORBIDDEN_EXTENSIONS = {".pt", ".onnx", ".engine", ".mp4", ".avi", ".mov", ".mkv"}


def _repo_yolo_snapshot() -> set[str]:
    yolo = PROJECT_ROOT / "data" / "yolo"
    return {str(path.relative_to(yolo)) for path in yolo.rglob("*") if path.is_file()}


def test_run_dataset_dry_run_main_passes() -> None:
    assert rdd.main([]) == 0


def test_temp_yolo_output_is_validatable() -> None:
    result = rdd.run_dataset_dry_run(keep_temp=True)
    try:
        config = PROJECT_ROOT / "configs" / "dataset.example.yaml"
        report = vyd.validate_yolo_dataset(result.yolo_root, config)
        assert report.passed is True
        assert report.image_count == 6
    finally:
        shutil.rmtree(result.temp_root, ignore_errors=True)


def test_manifest_json_is_parseable() -> None:
    result = rdd.run_dataset_dry_run(keep_temp=True)
    try:
        payload = json.loads(json.dumps(result.manifest))
        assert payload["dataset_version"] == "dummy-dry-run-v0.1"
        assert payload["privacy_reviewed"] is True
        assert payload["image_count"] == 6
    finally:
        shutil.rmtree(result.temp_root, ignore_errors=True)


def test_repo_data_yolo_is_not_modified() -> None:
    before = _repo_yolo_snapshot()
    result = rdd.run_dataset_dry_run(keep_temp=True)
    try:
        after = _repo_yolo_snapshot()
    finally:
        shutil.rmtree(result.temp_root, ignore_errors=True)
    assert before == after


def test_no_forbidden_outputs_in_temp_tree() -> None:
    result = rdd.run_dataset_dry_run(keep_temp=True)
    try:
        for path in result.temp_root.rglob("*"):
            if path.is_file():
                assert path.suffix.lower() not in FORBIDDEN_EXTENSIONS
    finally:
        shutil.rmtree(result.temp_root, ignore_errors=True)


def test_keep_temp_keeps_directory_until_caller_removes_it() -> None:
    result = rdd.run_dataset_dry_run(keep_temp=True)
    try:
        assert result.temp_root.exists()
        assert result.yolo_root.exists()
    finally:
        shutil.rmtree(result.temp_root, ignore_errors=True)
    assert not result.temp_root.exists()


def test_error_for_invalid_count_is_controlled() -> None:
    assert rdd.main(["--count", "0"]) == 1


def test_stats_available_for_temp_output() -> None:
    result = rdd.run_dataset_dry_run(keep_temp=True)
    try:
        config = PROJECT_ROOT / "configs" / "dataset.example.yaml"
        stats = ds.compute_stats(result.yolo_root, config)
        assert stats["totals"]["images"] == 6
        assert stats["totals"]["bboxes"] >= 6
    finally:
        shutil.rmtree(result.temp_root, ignore_errors=True)

