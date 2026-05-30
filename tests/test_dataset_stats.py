"""
Evre 7B: dataset_stats.py testleri.

Gerçek image gerektirmez — tüm dummy dosyalar tmp_path içinde oluşturulur.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import dataset_stats as ds  # noqa: E402
import validate_yolo_dataset as vyd  # noqa: E402

PROJECT_ROOT = Path(__file__).parent.parent


# ─────────────────────────────────────────────────────────────────────────────
# Yardımcı fikstürler
# ─────────────────────────────────────────────────────────────────────────────


def _make_yolo_dataset(root: Path, entries: dict[str, dict]) -> Path:
    """
    YOLO dataset yapısında dummy dosyalar oluşturur.

    entries = {
        "train": {"img1": "label_content", ...},  # None → label yok
        ...
    }
    """
    for split, pairs in entries.items():
        img_dir = root / "images" / split
        lbl_dir = root / "labels" / split
        img_dir.mkdir(parents=True, exist_ok=True)
        lbl_dir.mkdir(parents=True, exist_ok=True)
        for stem, label_content in pairs.items():
            (img_dir / f"{stem}.jpg").write_bytes(b"")
            if label_content is not None:
                (lbl_dir / f"{stem}.txt").write_text(label_content, encoding="utf-8")
    return root


def _make_config(root: Path) -> Path:
    yaml = root / "cfg.yaml"
    yaml.write_text(
        "names:\n  0: person\n  1: raised_hand\n  2: ambiguous\n",
        encoding="utf-8",
    )
    return yaml


# ─────────────────────────────────────────────────────────────────────────────
# 1. compute_stats — temel doğruluk
# ─────────────────────────────────────────────────────────────────────────────


class TestComputeStats:
    def test_basic_counts(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {
                "a": "0 0.5 0.5 0.2 0.3\n1 0.3 0.3 0.1 0.2\n",
                "b": "1 0.6 0.6 0.2 0.25\n",
            },
            "val":  {"c": "2 0.4 0.4 0.15 0.2\n"},
            "test": {"d": "0 0.5 0.5 0.1 0.1\n"},
        })
        config = _make_config(tmp_path)
        stats = ds.compute_stats(ds_root, config)

        assert stats["totals"]["images"]  == 4
        assert stats["totals"]["labels"]  == 4
        assert stats["totals"]["bboxes"]  == 5
        assert stats["totals"]["empty_labels"]  == 0
        assert stats["totals"]["orphan_labels"] == 0

    def test_class_counts_correct(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {
                "a": "0 0.5 0.5 0.2 0.3\n1 0.3 0.3 0.1 0.2\n1 0.7 0.7 0.1 0.1\n",
            },
            "val":  {},
            "test": {},
        })
        config = _make_config(tmp_path)
        stats = ds.compute_stats(ds_root, config)
        # class 0: 1 bbox, class 1: 2 bbox
        assert stats["class_counts"]["0"] == 1
        assert stats["class_counts"]["1"] == 2

    def test_empty_labels_counted(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {"empty1": "", "empty2": "", "normal": "1 0.5 0.5 0.2 0.3\n"},
            "val":   {},
            "test":  {},
        })
        config = _make_config(tmp_path)
        stats = ds.compute_stats(ds_root, config)
        assert stats["totals"]["empty_labels"] == 2

    def test_orphan_labels_counted(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        for sub in ("images", "labels"):
            for split in vyd.SPLITS:
                (ds_root / sub / split).mkdir(parents=True, exist_ok=True)
        # Orphan label — image yok
        (ds_root / "labels" / "train" / "ghost.txt").write_text(
            "1 0.5 0.5 0.2 0.3\n", encoding="utf-8"
        )
        config = _make_config(tmp_path)
        stats = ds.compute_stats(ds_root, config)
        assert stats["totals"]["orphan_labels"] == 1

    def test_split_counts_correct(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {"t1": "0 0.5 0.5 0.2 0.3\n", "t2": "1 0.4 0.4 0.1 0.1\n"},
            "val":   {"v1": "0 0.3 0.3 0.2 0.2\n"},
            "test":  {},
        })
        config = _make_config(tmp_path)
        stats = ds.compute_stats(ds_root, config)
        assert stats["splits"]["train"]["images"] == 2
        assert stats["splits"]["val"]["images"]   == 1
        assert stats["splits"]["test"]["images"]  == 0

    def test_no_config_still_returns_stats(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {"x": "0 0.5 0.5 0.2 0.3\n"},
            "val":   {},
            "test":  {},
        })
        stats = ds.compute_stats(ds_root, None)
        assert stats["totals"]["images"] == 1
        assert stats["class_names"] == {}

    def test_class_names_loaded_from_config(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {"a": "0 0.5 0.5 0.2 0.3\n"},
            "val":   {},
            "test":  {},
        })
        config = _make_config(tmp_path)
        stats = ds.compute_stats(ds_root, config)
        assert stats["class_names"].get("0") == "person"
        assert stats["class_names"].get("1") == "raised_hand"
        assert stats["class_names"].get("2") == "ambiguous"

    def test_empty_dataset_returns_zero_counts(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        for sub in ("images", "labels"):
            for split in vyd.SPLITS:
                (ds_root / sub / split).mkdir(parents=True, exist_ok=True)
        config = _make_config(tmp_path)
        stats = ds.compute_stats(ds_root, config)
        assert stats["totals"]["images"]  == 0
        assert stats["totals"]["bboxes"]  == 0
        assert stats["class_counts"]      == {}

    def test_multiple_classes_across_splits(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {"t": "0 0.5 0.5 0.2 0.3\n2 0.3 0.3 0.1 0.1\n"},
            "val":   {"v": "1 0.4 0.4 0.2 0.2\n"},
            "test":  {"x": "0 0.6 0.6 0.1 0.1\n1 0.7 0.7 0.1 0.1\n"},
        })
        config = _make_config(tmp_path)
        stats = ds.compute_stats(ds_root, config)
        # class 0: train(1) + test(1) = 2
        # class 1: val(1) + test(1) = 2
        # class 2: train(1) = 1
        assert stats["class_counts"]["0"] == 2
        assert stats["class_counts"]["1"] == 2
        assert stats["class_counts"]["2"] == 1
        assert stats["totals"]["bboxes"]  == 5


# ─────────────────────────────────────────────────────────────────────────────
# 2. JSON output — parse edilebilir ve doğru yapı
# ─────────────────────────────────────────────────────────────────────────────


class TestJsonOutput:
    def test_json_output_parseable(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {"a": "1 0.5 0.5 0.2 0.3\n"},
            "val":   {},
            "test":  {},
        })
        config = _make_config(tmp_path)
        stats = ds.compute_stats(ds_root, config)
        json_str = json.dumps(stats)
        parsed = json.loads(json_str)
        assert isinstance(parsed, dict)

    def test_json_has_required_keys(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {"a": "1 0.5 0.5 0.2 0.3\n"},
            "val":   {},
            "test":  {},
        })
        config = _make_config(tmp_path)
        stats = ds.compute_stats(ds_root, config)
        for key in ("dataset_root", "splits", "class_counts", "class_names", "totals"):
            assert key in stats, f"JSON stats '{key}' anahtarı eksik"

    def test_json_totals_has_all_fields(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {},
            "val":   {},
            "test":  {},
        })
        config = _make_config(tmp_path)
        stats = ds.compute_stats(ds_root, config)
        totals = stats["totals"]
        for field in ("images", "labels", "bboxes", "empty_labels", "orphan_labels"):
            assert field in totals, f"totals '{field}' alanı eksik"


# ─────────────────────────────────────────────────────────────────────────────
# 3. main() çıkış kodu ve JSON flag
# ─────────────────────────────────────────────────────────────────────────────


class TestDatasetStatsMain:
    def test_main_exits_0(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {"a": "0 0.5 0.5 0.2 0.3\n"},
            "val":   {},
            "test":  {},
        })
        code = ds.main(["--dataset", str(ds_root)])
        assert code == 0

    def test_main_json_flag_exits_0(self, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {"a": "1 0.5 0.5 0.2 0.3\n"},
            "val":   {},
            "test":  {},
        })
        config = _make_config(tmp_path)
        code = ds.main([
            "--dataset", str(ds_root),
            "--config",  str(config),
            "--json",
        ])
        assert code == 0
        captured = capsys.readouterr()
        parsed = json.loads(captured.out)
        assert "totals" in parsed

    def test_main_empty_dataset_exits_0(self, tmp_path: Path) -> None:
        ds_root = tmp_path / "ds"
        for sub in ("images", "labels"):
            for split in vyd.SPLITS:
                (ds_root / sub / split).mkdir(parents=True, exist_ok=True)
        code = ds.main(["--dataset", str(ds_root)])
        assert code == 0

    def test_main_with_project_example_config(self, tmp_path: Path) -> None:
        """Gerçek proje config ile stats çalışıyor mu?"""
        config = PROJECT_ROOT / "configs" / "dataset.example.yaml"
        ds_root = tmp_path / "ds"
        _make_yolo_dataset(ds_root, {
            "train": {"s": "0 0.5 0.5 0.2 0.3\n1 0.3 0.3 0.1 0.2\n"},
            "val":   {},
            "test":  {},
        })
        code = ds.main([
            "--dataset", str(ds_root),
            "--config",  str(config),
        ])
        assert code == 0
