from __future__ import annotations

import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import validate_annotations as va  # noqa: E402


def _make_dirs(root: Path) -> tuple[Path, Path]:
    images = root / "images"
    labels = root / "labels"
    images.mkdir(parents=True, exist_ok=True)
    labels.mkdir(parents=True, exist_ok=True)
    return images, labels


def _make_config(root: Path) -> Path:
    config = root / "dataset.yaml"
    config.write_text(
        "names:\n  0: person\n  1: raised_hand\n  2: ambiguous\n",
        encoding="utf-8",
    )
    return config


def test_valid_annotation_pass(tmp_path: Path) -> None:
    images, labels = _make_dirs(tmp_path)
    config = _make_config(tmp_path)
    (images / "frame_0001.jpg").write_bytes(b"img")
    (labels / "frame_0001.txt").write_text("1 0.5 0.5 0.2 0.3\n", encoding="utf-8")

    report = va.validate_annotations(images, labels, config)
    assert report.passed is True
    assert report.bbox_count == 1


def test_invalid_class_fails(tmp_path: Path) -> None:
    images, labels = _make_dirs(tmp_path)
    config = _make_config(tmp_path)
    (images / "frame_0001.jpg").write_bytes(b"img")
    (labels / "frame_0001.txt").write_text("9 0.5 0.5 0.2 0.3\n", encoding="utf-8")

    report = va.validate_annotations(images, labels, config)
    assert report.passed is False
    assert any("class_id" in error for error in report.errors)


def test_invalid_bbox_fails(tmp_path: Path) -> None:
    images, labels = _make_dirs(tmp_path)
    config = _make_config(tmp_path)
    (images / "frame_0001.jpg").write_bytes(b"img")
    (labels / "frame_0001.txt").write_text("1 1.5 0.5 0.2 0.3\n", encoding="utf-8")

    report = va.validate_annotations(images, labels, config)
    assert report.passed is False
    assert any("x_center" in error for error in report.errors)


def test_empty_label_warning(tmp_path: Path) -> None:
    images, labels = _make_dirs(tmp_path)
    config = _make_config(tmp_path)
    (images / "frame_0001.jpg").write_bytes(b"img")
    (labels / "frame_0001.txt").write_text("", encoding="utf-8")

    report = va.validate_annotations(images, labels, config)
    assert report.passed is True
    assert report.empty_label_count == 1
    assert any("Empty label" in warning for warning in report.warnings)


def test_orphan_label_warning(tmp_path: Path) -> None:
    images, labels = _make_dirs(tmp_path)
    config = _make_config(tmp_path)
    (labels / "orphan.txt").write_text("1 0.5 0.5 0.2 0.3\n", encoding="utf-8")

    report = va.validate_annotations(images, labels, config)
    assert report.passed is True
    assert report.orphan_label_count == 1
    assert any("Orphan label" in warning for warning in report.warnings)


def test_missing_image_or_label_behavior(tmp_path: Path) -> None:
    images, labels = _make_dirs(tmp_path)
    config = _make_config(tmp_path)
    (images / "missing_label.jpg").write_bytes(b"img")
    (labels / "has_label.txt").write_text("1 0.5 0.5 0.2 0.3\n", encoding="utf-8")

    report = va.validate_annotations(images, labels, config)
    assert report.passed is True
    assert report.missing_label_count == 1
    assert report.orphan_label_count == 1


def test_name_like_filename_warning(tmp_path: Path) -> None:
    images, labels = _make_dirs(tmp_path)
    config = _make_config(tmp_path)
    (images / "john_doe.jpg").write_bytes(b"img")
    (labels / "john_doe.txt").write_text("1 0.5 0.5 0.2 0.3\n", encoding="utf-8")

    report = va.validate_annotations(images, labels, config)
    assert report.passed is True
    assert any("Name-like filename risk" in warning for warning in report.warnings)

