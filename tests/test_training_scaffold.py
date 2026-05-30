from __future__ import annotations

import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import check_training_readiness as ctr  # noqa: E402
import plan_yolo_training as pyt  # noqa: E402

PROJECT_ROOT = Path(__file__).parent.parent


def test_training_example_yaml_exists_and_has_default_model() -> None:
    config_path = PROJECT_ROOT / "configs" / "training.example.yaml"
    assert config_path.exists()
    config = pyt.load_simple_yaml(config_path)
    assert config["default_model"] == "yolo11n"


def test_training_config_candidate_models() -> None:
    config = pyt.load_simple_yaml(PROJECT_ROOT / "configs" / "training.example.yaml")
    assert "yolo11n" in config["candidate_models"]
    assert "yolov8n" in config["candidate_models"]


def test_training_runbook_warns_not_to_run_this_phase() -> None:
    text = (PROJECT_ROOT / "TRAINING_RUNBOOK.md").read_text(encoding="utf-8")
    assert "DO NOT RUN IN THIS PHASE" in text


def test_training_report_template_contains_metrics() -> None:
    text = (PROJECT_ROOT / "TRAINING_REPORT_TEMPLATE.md").read_text(encoding="utf-8")
    for metric in ("precision", "recall", "mAP50", "mAP50-95", "false_request_per_hour", "latency_ms"):
        assert metric in text


def test_model_artifact_policy_blocks_model_formats() -> None:
    text = (PROJECT_ROOT / "MODEL_ARTIFACT_POLICY.md").read_text(encoding="utf-8")
    for pattern in ("*.pt", "*.onnx", "*.engine"):
        assert pattern in text
    assert "Git'e commit edilmez" in text or "Git'e Eklenmeyecek" in text


def test_gitignore_ignores_training_and_media_artifacts() -> None:
    text = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in (
        "/runs/",
        "/wandb/",
        "/mlruns/",
        "/models/",
        "*.pt",
        "*.onnx",
        "*.engine",
        "*.tflite",
        "*.mp4",
        "*.mov",
        "*.avi",
        "data/raw/**/*",
        "data/annotated/images/**/*",
        "data/yolo/images/**/*",
        "!data/**/.gitkeep",
    ):
        assert pattern in text


def test_plan_yolo_training_does_not_import_or_execute_training() -> None:
    script = (PROJECT_ROOT / "scripts" / "plan_yolo_training.py").read_text(encoding="utf-8")
    assert "import ultralytics" not in script
    assert "subprocess" not in script
    assert "yolo train" not in script


def test_plan_yolo_training_output_marks_training_not_executed(capsys) -> None:
    code = pyt.main(["--config", str(PROJECT_ROOT / "configs" / "training.example.yaml")])
    captured = capsys.readouterr()

    assert code == 0
    assert "TRAINING NOT EXECUTED" in captured.out
    assert "YOLO TRAINING PLAN READY" in captured.out


def test_check_training_readiness_empty_dataset_not_ready(capsys) -> None:
    code = ctr.main(
        [
            "--dataset",
            str(PROJECT_ROOT / "data" / "yolo"),
            "--dataset-config",
            str(PROJECT_ROOT / "configs" / "dataset.example.yaml"),
            "--training-config",
            str(PROJECT_ROOT / "configs" / "training.example.yaml"),
        ]
    )
    captured = capsys.readouterr()

    assert code == 0
    assert "TRAINING READINESS: NOT_READY_EMPTY_DATASET" in captured.out


def test_forbidden_artifact_detection(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    artifact = root / "bad_model.pt"
    artifact.write_bytes(b"not a real model")

    found = ctr.scan_for_forbidden_artifacts(root)
    assert artifact in found
