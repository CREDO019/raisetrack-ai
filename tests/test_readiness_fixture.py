from __future__ import annotations

import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import create_readiness_fixture as crf  # noqa: E402


FORBIDDEN_EXTENSIONS = {".pt", ".onnx", ".engine", ".tflite", ".mp4", ".mov", ".avi"}


def _parse_label_line(line: str) -> tuple[int, list[float]]:
    parts = line.split()
    assert len(parts) == 5
    return int(parts[0]), [float(value) for value in parts[1:]]


def test_dry_run_does_not_write_files(tmp_path: Path) -> None:
    output = tmp_path / "readiness"
    plan = crf.run_create_readiness_fixture(output, count=9, apply=False)

    assert plan.image_count == 9
    assert not output.exists()


def test_apply_creates_yolo_split_structure(tmp_path: Path) -> None:
    output = tmp_path / "readiness"
    crf.run_create_readiness_fixture(output, count=9, apply=True)

    for split in ("train", "val", "test"):
        assert (output / "images" / split).is_dir()
        assert (output / "labels" / split).is_dir()
        assert list((output / "images" / split).glob("*.png"))
        assert list((output / "labels" / split).glob("*.txt"))


def test_labels_are_valid_and_cover_all_classes(tmp_path: Path) -> None:
    output = tmp_path / "readiness"
    crf.run_create_readiness_fixture(output, count=9, apply=True)

    seen_classes: set[int] = set()
    for label_path in output.glob("labels/*/*.txt"):
        content = label_path.read_text(encoding="utf-8").strip()
        assert content
        for line in content.splitlines():
            class_id, coords = _parse_label_line(line)
            seen_classes.add(class_id)
            assert class_id in {0, 1, 2}
            x_center, y_center, width, height = coords
            assert 0.0 <= x_center <= 1.0
            assert 0.0 <= y_center <= 1.0
            assert 0.0 < width <= 1.0
            assert 0.0 < height <= 1.0

    assert seen_classes == {0, 1, 2}


def test_overwrite_behavior(tmp_path: Path) -> None:
    output = tmp_path / "readiness"
    crf.run_create_readiness_fixture(output, count=9, apply=True)

    try:
        crf.run_create_readiness_fixture(output, count=9, apply=True)
    except crf.DummyDatasetError as exc:
        assert "not empty" in str(exc)
    else:
        raise AssertionError("Expected controlled non-overwrite failure")

    crf.run_create_readiness_fixture(output, count=6, apply=True, overwrite=True)
    assert len(list((output / "images").glob("*/*.png"))) == 6


def test_forbidden_artifacts_are_not_created(tmp_path: Path) -> None:
    output = tmp_path / "readiness"
    crf.run_create_readiness_fixture(output, count=9, apply=True)

    for path in output.rglob("*"):
        if path.is_file():
            assert path.suffix.lower() not in FORBIDDEN_EXTENSIONS


def test_main_dry_run_and_apply_return_zero(tmp_path: Path) -> None:
    output = tmp_path / "readiness"
    assert crf.main(["--output", str(output), "--count", "9", "--dry-run"]) == 0
    assert crf.main(["--output", str(output), "--count", "9", "--apply", "--overwrite"]) == 0

