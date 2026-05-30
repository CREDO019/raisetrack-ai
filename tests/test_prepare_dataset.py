from __future__ import annotations

import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import prepare_dataset as pd  # noqa: E402


def _make_annotated(root: Path) -> Path:
    (root / "images").mkdir(parents=True, exist_ok=True)
    (root / "labels").mkdir(parents=True, exist_ok=True)
    return root


def test_collect_pairs_with_valid_matches(tmp_path: Path) -> None:
    source = _make_annotated(tmp_path / "annotated")
    (source / "images" / "a.jpg").write_bytes(b"img")
    (source / "labels" / "a.txt").write_text("1 0.5 0.5 0.2 0.3\n", encoding="utf-8")

    report = pd.collect_pairs(source)
    assert report.pair_count == 1
    assert report.missing_label_count == 0
    assert report.orphan_label_count == 0


def test_collect_pairs_reports_missing_label(tmp_path: Path) -> None:
    source = _make_annotated(tmp_path / "annotated")
    (source / "images" / "missing.jpg").write_bytes(b"img")

    report = pd.collect_pairs(source)
    assert report.pair_count == 0
    assert report.missing_label_count == 1


def test_collect_pairs_reports_orphan_label(tmp_path: Path) -> None:
    source = _make_annotated(tmp_path / "annotated")
    (source / "labels" / "orphan.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")

    report = pd.collect_pairs(source)
    assert report.pair_count == 0
    assert report.orphan_label_count == 1


def test_run_prepare_dry_run_does_not_copy(tmp_path: Path) -> None:
    source = _make_annotated(tmp_path / "annotated")
    output = tmp_path / "yolo"
    (source / "images" / "a.jpg").write_bytes(b"img")
    (source / "labels" / "a.txt").write_text("1 0.5 0.5 0.2 0.3\n", encoding="utf-8")

    report = pd.run_prepare(source, output, apply=False)
    assert report.pair_count == 1
    assert report.copied_pairs == 0
    assert not (output / "_prepared").exists()


def test_run_prepare_apply_copies_to_prepared(tmp_path: Path) -> None:
    source = _make_annotated(tmp_path / "annotated")
    output = tmp_path / "yolo"
    (source / "images" / "a.jpg").write_bytes(b"img")
    (source / "labels" / "a.txt").write_text("1 0.5 0.5 0.2 0.3\n", encoding="utf-8")

    report = pd.run_prepare(source, output, apply=True)
    assert report.copied_pairs == 1
    assert (output / "_prepared" / "images" / "a.jpg").exists()
    assert (output / "_prepared" / "labels" / "a.txt").exists()


def test_no_pairs_graceful(tmp_path: Path) -> None:
    source = _make_annotated(tmp_path / "annotated")
    output = tmp_path / "yolo"

    report = pd.run_prepare(source, output, apply=True)
    assert report.pair_count == 0
    assert report.copied_pairs == 0


def test_scan_suspect_files_warns_video_model_and_large_files(tmp_path: Path) -> None:
    source = _make_annotated(tmp_path / "annotated")
    # video/model uzantıları
    (source / "session.mp4").write_bytes(b"x")
    (source / "model.onnx").write_bytes(b"x")
    # büyük dosya
    (source / "images" / "big.jpg").write_bytes(b"x" * (3 * 1024 * 1024))

    suspects = pd.scan_suspect_files(source)
    names = {p.name for p in suspects}
    assert "session.mp4" in names
    assert "model.onnx" in names
    assert "big.jpg" in names

