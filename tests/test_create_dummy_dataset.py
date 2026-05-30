from __future__ import annotations

import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import create_dummy_dataset as cdd  # noqa: E402


FORBIDDEN_EXTENSIONS = {".pt", ".onnx", ".engine", ".mp4", ".avi", ".mov", ".mkv"}
PRIVACY_RISK_TERMS = {"name", "student", "ogrenci", "isim", "soyad", "face"}


def _parse_label_line(line: str) -> tuple[int, list[float]]:
    parts = line.split()
    assert len(parts) == 5
    return int(parts[0]), [float(part) for part in parts[1:]]


def test_dry_run_does_not_write_files(tmp_path: Path) -> None:
    output = tmp_path / "dummy"
    plan = cdd.run_create_dummy_dataset(output, count=6, apply=False)

    assert plan.image_count == 6
    assert not output.exists()


def test_apply_writes_count_images_and_labels(tmp_path: Path) -> None:
    output = tmp_path / "dummy"
    cdd.run_create_dummy_dataset(output, count=6, apply=True)

    assert len(list((output / "images").glob("*.png"))) == 6
    assert len(list((output / "labels").glob("*.txt"))) == 6


def test_labels_are_valid_yolo_format(tmp_path: Path) -> None:
    output = tmp_path / "dummy"
    cdd.run_create_dummy_dataset(output, count=6, apply=True)

    seen_classes: set[int] = set()
    for label_path in sorted((output / "labels").glob("*.txt")):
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


def test_png_files_are_created(tmp_path: Path) -> None:
    output = tmp_path / "dummy"
    cdd.run_create_dummy_dataset(output, count=2, apply=True)

    for image_path in sorted((output / "images").glob("*.png")):
        assert image_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_without_overwrite_nonempty_directory_fails(tmp_path: Path) -> None:
    output = tmp_path / "dummy"
    output.mkdir()
    (output / "existing.txt").write_text("already here", encoding="utf-8")

    try:
        cdd.run_create_dummy_dataset(output, count=1, apply=True, overwrite=False)
    except cdd.DummyDatasetError as exc:
        assert "not empty" in str(exc)
    else:
        raise AssertionError("Expected DummyDatasetError")


def test_overwrite_regenerates_successfully(tmp_path: Path) -> None:
    output = tmp_path / "dummy"
    cdd.run_create_dummy_dataset(output, count=3, apply=True)
    cdd.run_create_dummy_dataset(output, count=2, apply=True, overwrite=True)

    assert len(list((output / "images").glob("*.png"))) == 2
    assert len(list((output / "labels").glob("*.txt"))) == 2


def test_no_model_video_or_large_binary_outputs(tmp_path: Path) -> None:
    output = tmp_path / "dummy"
    cdd.run_create_dummy_dataset(output, count=6, apply=True)

    for path in output.rglob("*"):
        if path.is_file():
            assert path.suffix.lower() not in FORBIDDEN_EXTENSIONS
            assert path.stat().st_size < 500 * 1024


def test_generated_filenames_have_no_privacy_risk_terms(tmp_path: Path) -> None:
    output = tmp_path / "dummy"
    cdd.run_create_dummy_dataset(output, count=6, apply=True)

    for path in output.rglob("*"):
        if path.is_file():
            lower_name = path.name.lower()
            assert not any(term in lower_name for term in PRIVACY_RISK_TERMS)


def test_main_apply_without_overwrite_returns_controlled_failure(tmp_path: Path) -> None:
    output = tmp_path / "dummy"
    output.mkdir()
    (output / "existing.txt").write_text("already here", encoding="utf-8")

    code = cdd.main(["--output", str(output), "--count", "1", "--apply"])
    assert code == 1

