"""
Evre 7B: validate_yolo_dataset.py testleri.

Gerçek image veya model dosyası gerektirmez.
Tüm dummy dosyalar tmp_path içinde oluşturulur.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import validate_yolo_dataset as vyd  # noqa: E402

PROJECT_ROOT = Path(__file__).parent.parent


# ─────────────────────────────────────────────────────────────────────────────
# Yardımcı fikstürler
# ─────────────────────────────────────────────────────────────────────────────


def _make_dataset(root: Path, entries: dict[str, dict]) -> Path:
    """
    Temp dataset oluşturur.

    entries = {
        "train": {
            "img1": "1 0.5 0.5 0.3 0.4\n",  # label içeriği (None → label yok)
        },
        ...
    }
    Dummy image: boş .jpg dosyası (format kontrolü yok, sadece varlık).
    """
    for split, pairs in entries.items():
        img_dir = root / "images" / split
        lbl_dir = root / "labels" / split
        img_dir.mkdir(parents=True, exist_ok=True)
        lbl_dir.mkdir(parents=True, exist_ok=True)
        for stem, label_content in pairs.items():
            (img_dir / f"{stem}.jpg").write_bytes(b"")  # dummy empty image
            if label_content is not None:
                (lbl_dir / f"{stem}.txt").write_text(label_content, encoding="utf-8")
    return root


def _make_config(root: Path, names: dict[int, str] | None = None) -> Path:
    """Minimal YOLO config YAML oluşturur."""
    if names is None:
        names = {0: "person", 1: "raised_hand", 2: "ambiguous"}
    lines = ["path: data/yolo", "train: images/train", "val: images/val",
             "test: images/test", "nc: 3", "names:"]
    for idx, name in names.items():
        lines.append(f"  {idx}: {name}")
    config_path = root / "dataset.yaml"
    config_path.write_text("\n".join(lines), encoding="utf-8")
    return config_path


# ─────────────────────────────────────────────────────────────────────────────
# 1. parse_class_names_from_yaml
# ─────────────────────────────────────────────────────────────────────────────


class TestParseClassNamesFromYaml:
    def test_parse_block_format(self, tmp_path: Path) -> None:
        yaml = tmp_path / "ds.yaml"
        yaml.write_text(
            "names:\n  0: person\n  1: raised_hand\n  2: ambiguous\n",
            encoding="utf-8",
        )
        result = vyd.parse_class_names_from_yaml(yaml)
        assert result == {0: "person", 1: "raised_hand", 2: "ambiguous"}

    def test_parse_list_format(self, tmp_path: Path) -> None:
        yaml = tmp_path / "ds.yaml"
        yaml.write_text(
            "names: [person, raised_hand, ambiguous]\n",
            encoding="utf-8",
        )
        result = vyd.parse_class_names_from_yaml(yaml)
        assert result == {0: "person", 1: "raised_hand", 2: "ambiguous"}

    def test_returns_none_for_missing_file(self, tmp_path: Path) -> None:
        result = vyd.parse_class_names_from_yaml(tmp_path / "missing.yaml")
        assert result is None

    def test_project_example_yaml(self) -> None:
        config = PROJECT_ROOT / "configs" / "dataset.example.yaml"
        result = vyd.parse_class_names_from_yaml(config)
        assert result is not None
        assert 0 in result and result[0] == "person"
        assert 1 in result and result[1] == "raised_hand"
        assert 2 in result and result[2] == "ambiguous"


# ─────────────────────────────────────────────────────────────────────────────
# 2. validate_label_line
# ─────────────────────────────────────────────────────────────────────────────


class TestValidateLabelLine:
    _lbl = Path("dummy.txt")
    _ids: set[int] = {0, 1, 2}

    def test_valid_line(self) -> None:
        issues = vyd.validate_label_line(
            "1 0.5 0.5 0.3 0.4", 1, self._lbl, self._ids
        )
        assert issues == []

    def test_invalid_class_id(self) -> None:
        issues = vyd.validate_label_line(
            "9 0.5 0.5 0.3 0.4", 1, self._lbl, self._ids
        )
        assert any("class_id" in i.message for i in issues)
        assert all(i.kind == "error" for i in issues)

    def test_bbox_out_of_range_x(self) -> None:
        issues = vyd.validate_label_line(
            "0 1.5 0.5 0.3 0.4", 1, self._lbl, self._ids
        )
        assert any("x_center" in i.message for i in issues)

    def test_bbox_out_of_range_y(self) -> None:
        issues = vyd.validate_label_line(
            "0 0.5 -0.1 0.3 0.4", 1, self._lbl, self._ids
        )
        assert any("y_center" in i.message for i in issues)

    def test_bbox_zero_width(self) -> None:
        issues = vyd.validate_label_line(
            "0 0.5 0.5 0.0 0.4", 1, self._lbl, self._ids
        )
        assert any("width" in i.message for i in issues)

    def test_bbox_zero_height(self) -> None:
        issues = vyd.validate_label_line(
            "0 0.5 0.5 0.3 0.0", 1, self._lbl, self._ids
        )
        assert any("height" in i.message for i in issues)

    def test_wrong_column_count(self) -> None:
        issues = vyd.validate_label_line(
            "0 0.5 0.5 0.3", 1, self._lbl, self._ids
        )
        assert any("sütun" in i.message for i in issues)

    def test_non_numeric_class_id(self) -> None:
        issues = vyd.validate_label_line(
            "abc 0.5 0.5 0.3 0.4", 1, self._lbl, self._ids
        )
        assert any(i.kind == "error" for i in issues)

    def test_no_class_id_constraint(self) -> None:
        # valid_class_ids=None ise class_id kontrolü atlanır
        issues = vyd.validate_label_line(
            "99 0.5 0.5 0.3 0.4", 1, self._lbl, None
        )
        assert issues == []

    def test_boundary_values_pass(self) -> None:
        # 0.0 ve 1.0 sınır değerleri geçerli
        issues = vyd.validate_label_line(
            "0 0.0 1.0 1.0 1.0", 1, self._lbl, self._ids
        )
        # width=1.0, height=1.0 pozitif — pass
        assert issues == []


# ─────────────────────────────────────────────────────────────────────────────
# 3. check_split_directories
# ─────────────────────────────────────────────────────────────────────────────


class TestCheckSplitDirectories:
    def test_all_dirs_exist(self, tmp_path: Path) -> None:
        for sub in ("images", "labels"):
            for split in vyd.SPLITS:
                (tmp_path / sub / split).mkdir(parents=True)
        issues = vyd.check_split_directories(tmp_path)
        assert issues == []

    def test_missing_dir_returns_error(self, tmp_path: Path) -> None:
        # Sadece images/train oluşturalım, geri kalanlar eksik
        (tmp_path / "images" / "train").mkdir(parents=True)
        issues = vyd.check_split_directories(tmp_path)
        assert any(i.kind == "error" for i in issues)

    def test_completely_empty_root(self, tmp_path: Path) -> None:
        issues = vyd.check_split_directories(tmp_path)
        # 6 eksik klasör = 6 error
        assert len(issues) == 6


# ─────────────────────────────────────────────────────────────────────────────
# 4. validate_yolo_dataset — entegrasyon
# ─────────────────────────────────────────────────────────────────────────────


class TestValidateYoloDatasetIntegration:
    def test_valid_dataset_passes(self, tmp_path: Path) -> None:
        ds = tmp_path / "ds"
        _make_dataset(ds, {
            "train": {"img1": "1 0.5 0.5 0.3 0.4\n", "img2": "0 0.4 0.4 0.2 0.3\n"},
            "val":   {"img3": "1 0.6 0.6 0.1 0.2\n"},
            "test":  {"img4": "2 0.3 0.3 0.15 0.25\n"},
        })
        config = _make_config(tmp_path)
        report = vyd.validate_yolo_dataset(ds, config)
        assert report.passed is True
        assert report.image_count == 4
        assert report.bbox_count == 4
        assert report.errors == []

    def test_invalid_bbox_fails(self, tmp_path: Path) -> None:
        ds = tmp_path / "ds"
        _make_dataset(ds, {
            "train": {"bad": "1 1.5 0.5 0.3 0.4\n"},  # x_center > 1
            "val":   {},
            "test":  {},
        })
        config = _make_config(tmp_path)
        report = vyd.validate_yolo_dataset(ds, config)
        assert report.passed is False
        assert any("x_center" in e.message for e in report.errors)

    def test_invalid_class_id_fails(self, tmp_path: Path) -> None:
        ds = tmp_path / "ds"
        _make_dataset(ds, {
            "train": {"bad": "9 0.5 0.5 0.3 0.4\n"},  # class 9 yok
            "val":   {},
            "test":  {},
        })
        config = _make_config(tmp_path)
        report = vyd.validate_yolo_dataset(ds, config)
        assert report.passed is False
        assert any("class_id" in e.message for e in report.errors)

    def test_missing_label_fails(self, tmp_path: Path) -> None:
        ds = tmp_path / "ds"
        _make_dataset(ds, {
            "train": {"nolabel": None},  # label yok
            "val":   {},
            "test":  {},
        })
        config = _make_config(tmp_path)
        report = vyd.validate_yolo_dataset(ds, config)
        assert report.passed is False
        assert any("label" in e.message.lower() for e in report.errors)

    def test_empty_label_is_warning_not_error(self, tmp_path: Path) -> None:
        ds = tmp_path / "ds"
        _make_dataset(ds, {
            "train": {"empty": ""},   # boş label — geçerli
            "val":   {},
            "test":  {},
        })
        config = _make_config(tmp_path)
        report = vyd.validate_yolo_dataset(ds, config)
        assert report.passed is True  # hata değil
        assert report.empty_label_count == 1
        assert any("Boş" in w.message or "boş" in w.message.lower() for w in report.warnings)

    def test_orphan_label_is_warning(self, tmp_path: Path) -> None:
        ds = tmp_path / "ds"
        for sub in ("images", "labels"):
            for split in vyd.SPLITS:
                (ds / sub / split).mkdir(parents=True)
        # Label var ama image yok
        (ds / "labels" / "train" / "orphan.txt").write_text(
            "1 0.5 0.5 0.3 0.4\n", encoding="utf-8"
        )
        config = _make_config(tmp_path)
        report = vyd.validate_yolo_dataset(ds, config)
        assert report.passed is True  # orphan = warning
        assert report.orphan_label_count == 1
        assert any("orphan" in w.message.lower() for w in report.warnings)

    def test_empty_dataset_dir_fails(self, tmp_path: Path) -> None:
        empty = tmp_path / "empty_ds"
        empty.mkdir()
        report = vyd.validate_yolo_dataset(empty)
        # Klasörler yok → errors
        assert report.passed is False

    def test_no_config_still_validates_bbox(self, tmp_path: Path) -> None:
        ds = tmp_path / "ds"
        _make_dataset(ds, {
            "train": {"img1": "99 0.5 0.5 0.3 0.4\n"},  # class 99 — config yok, geçer
            "val":   {},
            "test":  {},
        })
        report = vyd.validate_yolo_dataset(ds, None)
        # class_id kontrolü atlandı — bbox koordinat OK
        assert report.passed is True

    def test_multiple_bboxes_per_label(self, tmp_path: Path) -> None:
        ds = tmp_path / "ds"
        label_content = "1 0.5 0.5 0.2 0.3\n0 0.3 0.3 0.1 0.2\n2 0.7 0.7 0.1 0.15\n"
        _make_dataset(ds, {
            "train": {"multi": label_content},
            "val":   {},
            "test":  {},
        })
        config = _make_config(tmp_path)
        report = vyd.validate_yolo_dataset(ds, config)
        assert report.passed is True
        assert report.bbox_count == 3


# ─────────────────────────────────────────────────────────────────────────────
# 5. main() çıkış kodu
# ─────────────────────────────────────────────────────────────────────────────


class TestValidateYoloDatasetMain:
    def test_main_pass_with_valid_dataset(self, tmp_path: Path) -> None:
        ds = tmp_path / "ds"
        _make_dataset(ds, {
            "train": {"a": "0 0.5 0.5 0.2 0.3\n"},
            "val":   {"b": "1 0.4 0.4 0.1 0.2\n"},
            "test":  {"c": "2 0.6 0.6 0.1 0.1\n"},
        })
        code = vyd.main(["--dataset", str(ds)])
        assert code == 0

    def test_main_fail_with_invalid_bbox(self, tmp_path: Path) -> None:
        ds = tmp_path / "ds"
        _make_dataset(ds, {
            "train": {"bad": "0 2.0 0.5 0.2 0.3\n"},  # x_center > 1
            "val":   {},
            "test":  {},
        })
        code = vyd.main(["--dataset", str(ds)])
        assert code == 1

    def test_main_fail_missing_dataset_dir(self, tmp_path: Path) -> None:
        code = vyd.main(["--dataset", str(tmp_path / "nonexistent")])
        assert code == 1
