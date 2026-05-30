from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import generate_dataset_manifest as gdm  # noqa: E402


def _make_yolo_dirs(root: Path) -> Path:
    for sub in ("images", "labels"):
        for split in ("train", "val", "test"):
            (root / sub / split).mkdir(parents=True, exist_ok=True)
    return root


def _make_config(root: Path) -> Path:
    config = root / "dataset.yaml"
    config.write_text(
        "names:\n  0: person\n  1: raised_hand\n  2: ambiguous\n",
        encoding="utf-8",
    )
    return config


def test_dry_run_outputs_parseable_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    dataset = _make_yolo_dirs(tmp_path / "yolo")
    config = _make_config(tmp_path)

    code = gdm.main(
        [
            "--dataset",
            str(dataset),
            "--config",
            str(config),
            "--output",
            str(tmp_path / "manifest.json"),
            "--dry-run",
        ]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["dataset_version"] == "pilot-v0.1"
    assert payload["privacy_reviewed"] is False


def test_apply_writes_manifest_file(tmp_path: Path) -> None:
    dataset = _make_yolo_dirs(tmp_path / "yolo")
    config = _make_config(tmp_path)
    out = tmp_path / "dataset_manifest.json"

    code = gdm.main(
        [
            "--dataset",
            str(dataset),
            "--config",
            str(config),
            "--output",
            str(out),
            "--apply",
        ]
    )
    assert code == 0
    assert out.exists()


def test_class_counts_are_correct(tmp_path: Path) -> None:
    dataset = _make_yolo_dirs(tmp_path / "yolo")
    config = _make_config(tmp_path)
    # train image/label
    (dataset / "images" / "train" / "img1.jpg").write_bytes(b"img")
    (dataset / "labels" / "train" / "img1.txt").write_text(
        "0 0.5 0.5 0.2 0.2\n1 0.4 0.4 0.1 0.1\n",
        encoding="utf-8",
    )

    manifest = gdm.build_manifest(
        dataset_root=dataset,
        config_path=config,
        dataset_version="pilot-v0.1",
        source_description="Permission-based pilot dataset",
        privacy_reviewed=False,
    )

    assert manifest["bbox_count_by_class"]["person"] == 1
    assert manifest["bbox_count_by_class"]["raised_hand"] == 1


def test_privacy_reviewed_flag(tmp_path: Path) -> None:
    dataset = _make_yolo_dirs(tmp_path / "yolo")
    config = _make_config(tmp_path)

    manifest = gdm.build_manifest(
        dataset_root=dataset,
        config_path=config,
        dataset_version="pilot-v0.1",
        source_description="Permission-based pilot dataset",
        privacy_reviewed=True,
    )
    assert manifest["privacy_reviewed"] is True


def test_empty_dataset_manifest_is_produced(tmp_path: Path) -> None:
    dataset = _make_yolo_dirs(tmp_path / "yolo")
    config = _make_config(tmp_path)

    manifest = gdm.build_manifest(
        dataset_root=dataset,
        config_path=config,
        dataset_version="pilot-v0.1",
        source_description="Permission-based pilot dataset",
        privacy_reviewed=False,
    )
    assert manifest["image_count"] == 0
    assert manifest["label_count"] == 0
    assert manifest["splits"]["train"]["images"] == 0
    assert manifest["bbox_count_by_class"]["person"] == 0
    assert manifest["bbox_count_by_class"]["raised_hand"] == 0
    assert manifest["bbox_count_by_class"]["ambiguous"] == 0
