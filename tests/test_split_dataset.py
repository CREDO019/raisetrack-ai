"""
Evre 7B: split_dataset.py testleri.

Gerçek image veya kopyalama gerektirmez (dry_run=True için).
apply modunda tmp_path içinde gerçek kopyalama yapılır.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import split_dataset as sd  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# Yardımcı fikstürler
# ─────────────────────────────────────────────────────────────────────────────


def _make_annotated(root: Path, n_images: int, has_labels: bool = True) -> Path:
    """n_images adet dummy image + label çifti oluşturur."""
    img_dir = root / "images"
    lbl_dir = root / "labels"
    img_dir.mkdir(parents=True)
    lbl_dir.mkdir(parents=True)
    for i in range(n_images):
        (img_dir / f"img_{i:04d}.jpg").write_bytes(b"")
        if has_labels:
            (lbl_dir / f"img_{i:04d}.txt").write_text(
                f"1 0.5 0.5 0.{i % 4 + 1} 0.{i % 3 + 1}\n", encoding="utf-8"
            )
    return root


# ─────────────────────────────────────────────────────────────────────────────
# 1. validate_ratios
# ─────────────────────────────────────────────────────────────────────────────


class TestValidateRatios:
    def test_valid_070_020_010(self) -> None:
        sd.validate_ratios(0.7, 0.2, 0.1)  # 오류 없어야

    def test_valid_080_010_010(self) -> None:
        sd.validate_ratios(0.8, 0.1, 0.1)

    def test_invalid_sum(self) -> None:
        with pytest.raises(ValueError, match="1.0"):
            sd.validate_ratios(0.7, 0.2, 0.2)  # 0.7+0.2+0.2 = 1.1

    def test_invalid_negative(self) -> None:
        with pytest.raises(ValueError):
            sd.validate_ratios(-0.1, 0.6, 0.5)

    def test_floating_point_tolerance(self) -> None:
        # 0.1 kayan nokta toplama hatası tolerans içinde olmalı
        sd.validate_ratios(0.1, 0.1, 0.8)  # hata yok


# ─────────────────────────────────────────────────────────────────────────────
# 2. collect_pairs
# ─────────────────────────────────────────────────────────────────────────────


class TestCollectPairs:
    def test_collects_matching_pairs(self, tmp_path: Path) -> None:
        source = _make_annotated(tmp_path / "src", n_images=5)
        pairs = sd.collect_pairs(source)
        complete = sd.complete_pairs(pairs)
        assert len(complete) == 5

    def test_no_images_returns_empty(self, tmp_path: Path) -> None:
        (tmp_path / "images").mkdir()
        (tmp_path / "labels").mkdir()
        pairs = sd.collect_pairs(tmp_path)
        assert pairs == []

    def test_missing_image_dir_returns_empty(self, tmp_path: Path) -> None:
        pairs = sd.collect_pairs(tmp_path)
        assert pairs == []

    def test_detects_missing_labels(self, tmp_path: Path) -> None:
        source = _make_annotated(tmp_path / "src", n_images=3, has_labels=False)
        pairs = sd.collect_pairs(source)
        missing = sd.missing_label_pairs(pairs)
        assert len(missing) == 3

    def test_alphabetic_order_deterministic(self, tmp_path: Path) -> None:
        source = _make_annotated(tmp_path / "src", n_images=10)
        pairs1 = sd.collect_pairs(source)
        pairs2 = sd.collect_pairs(source)
        assert [p.stem for p in pairs1] == [p.stem for p in pairs2]


# ─────────────────────────────────────────────────────────────────────────────
# 3. build_split_plan
# ─────────────────────────────────────────────────────────────────────────────


class TestBuildSplitPlan:
    def _pairs(self, tmp_path: Path, n: int) -> list[sd.ImageLabelPair]:
        source = _make_annotated(tmp_path, n_images=n)
        return sd.complete_pairs(sd.collect_pairs(source))

    def test_split_totals_match_input(self, tmp_path: Path) -> None:
        pairs = self._pairs(tmp_path, 10)
        plan = sd.build_split_plan(pairs, 0.7, 0.2, 0.1)
        assert plan.total() == len(pairs)

    def test_deterministic_with_same_seed(self, tmp_path: Path) -> None:
        pairs = self._pairs(tmp_path, 20)
        plan1 = sd.build_split_plan(pairs, 0.7, 0.2, 0.1, seed=42)
        plan2 = sd.build_split_plan(pairs, 0.7, 0.2, 0.1, seed=42)
        assert [p.stem for p in plan1.train] == [p.stem for p in plan2.train]

    def test_different_seed_different_order(self, tmp_path: Path) -> None:
        pairs = self._pairs(tmp_path, 20)
        plan1 = sd.build_split_plan(pairs, 0.7, 0.2, 0.1, seed=42)
        plan2 = sd.build_split_plan(pairs, 0.7, 0.2, 0.1, seed=99)
        # Büyük olasılıkla farklı — aynı olamaz (küçük ihtimal, ama 20 eleman için güvenli)
        stems1 = [p.stem for p in plan1.train]
        stems2 = [p.stem for p in plan2.train]
        assert stems1 != stems2

    def test_approximate_ratios(self, tmp_path: Path) -> None:
        pairs = self._pairs(tmp_path, 100)
        plan = sd.build_split_plan(pairs, 0.7, 0.2, 0.1)
        # Kesin değil ama yakın olmalı (±2 tolerans)
        assert abs(len(plan.train) - 70) <= 2
        assert abs(len(plan.val)   - 20) <= 2
        assert abs(len(plan.test)  - 10) <= 2

    def test_small_dataset_still_splits(self, tmp_path: Path) -> None:
        pairs = self._pairs(tmp_path, 3)
        plan = sd.build_split_plan(pairs, 0.7, 0.2, 0.1)
        assert plan.total() == 3

    def test_empty_pairs_returns_empty_plan(self, tmp_path: Path) -> None:
        plan = sd.build_split_plan([], 0.7, 0.2, 0.1)
        assert plan.total() == 0


# ─────────────────────────────────────────────────────────────────────────────
# 4. apply_split (gerçek dosya kopyalama)
# ─────────────────────────────────────────────────────────────────────────────


class TestApplySplit:
    def test_apply_copies_correct_count(self, tmp_path: Path) -> None:
        source = _make_annotated(tmp_path / "src", n_images=10)
        output = tmp_path / "out"
        pairs = sd.complete_pairs(sd.collect_pairs(source))
        plan  = sd.build_split_plan(pairs, 0.7, 0.2, 0.1)
        copied = sd.apply_split(plan, output)
        assert copied == 10

    def test_apply_creates_output_structure(self, tmp_path: Path) -> None:
        source = _make_annotated(tmp_path / "src", n_images=5)
        output = tmp_path / "out"
        pairs  = sd.complete_pairs(sd.collect_pairs(source))
        plan   = sd.build_split_plan(pairs, 0.6, 0.2, 0.2)
        sd.apply_split(plan, output)
        for split in ("train", "val", "test"):
            assert (output / "images" / split).is_dir()
            assert (output / "labels" / split).is_dir()

    def test_apply_preserves_filenames(self, tmp_path: Path) -> None:
        source = _make_annotated(tmp_path / "src", n_images=3)
        output = tmp_path / "out"
        pairs  = sd.complete_pairs(sd.collect_pairs(source))
        plan   = sd.build_split_plan(pairs, 1.0, 0.0, 0.0)  # hepsi train
        sd.apply_split(plan, output)
        train_images = list((output / "images" / "train").iterdir())
        assert len(train_images) == 3

    def test_apply_empty_plan_creates_dirs(self, tmp_path: Path) -> None:
        output = tmp_path / "out"
        plan = sd.SplitPlan(train=[], val=[], test=[])
        copied = sd.apply_split(plan, output)
        assert copied == 0
        assert (output / "images" / "train").is_dir()


# ─────────────────────────────────────────────────────────────────────────────
# 5. run_split
# ─────────────────────────────────────────────────────────────────────────────


class TestRunSplit:
    def test_dry_run_no_copy(self, tmp_path: Path) -> None:
        source = _make_annotated(tmp_path / "src", n_images=5)
        output = tmp_path / "out"
        success, plan, missing = sd.run_split(
            source, output, 0.7, 0.2, 0.1, dry_run=True
        )
        assert success is True
        assert not output.exists()  # dry-run → kopyalama yok

    def test_apply_mode_copies(self, tmp_path: Path) -> None:
        source = _make_annotated(tmp_path / "src", n_images=5)
        output = tmp_path / "out"
        success, plan, missing = sd.run_split(
            source, output, 0.7, 0.2, 0.1, dry_run=False
        )
        assert success is True
        assert plan.total() == 5

    def test_no_pairs_returns_success(self, tmp_path: Path) -> None:
        # Boş source — pair bulunamıyor ama hata değil
        source = tmp_path / "src"
        source.mkdir()
        output = tmp_path / "out"
        success, plan, missing = sd.run_split(
            source, output, 0.7, 0.2, 0.1, dry_run=True
        )
        assert success is True
        assert plan.total() == 0

    def test_missing_labels_reported(self, tmp_path: Path) -> None:
        source = _make_annotated(tmp_path / "src", n_images=5, has_labels=False)
        output = tmp_path / "out"
        success, plan, missing = sd.run_split(
            source, output, 0.7, 0.2, 0.1, dry_run=True
        )
        assert len(missing) == 5
        assert plan.total() == 0  # label'sız pair complete_pairs ile elenir

    def test_invalid_ratio_raises(self, tmp_path: Path) -> None:
        source = tmp_path / "src"
        output = tmp_path / "out"
        with pytest.raises(ValueError):
            sd.run_split(source, output, 0.9, 0.2, 0.1, dry_run=True)  # toplamı > 1


# ─────────────────────────────────────────────────────────────────────────────
# 6. main() çıkış kodu
# ─────────────────────────────────────────────────────────────────────────────


class TestSplitDatasetMain:
    def test_main_dry_run_empty_source_exit_0(self, tmp_path: Path) -> None:
        source = tmp_path / "src"
        source.mkdir()
        output = tmp_path / "out"
        code = sd.main([
            "--source", str(source),
            "--output", str(output),
            "--train", "0.7", "--val", "0.2", "--test", "0.1",
            "--dry-run",
        ])
        assert code == 0

    def test_main_dry_run_with_pairs_exit_0(self, tmp_path: Path) -> None:
        source = _make_annotated(tmp_path / "src", n_images=10)
        output = tmp_path / "out"
        code = sd.main([
            "--source", str(source),
            "--output", str(output),
            "--train", "0.7", "--val", "0.2", "--test", "0.1",
            "--dry-run",
        ])
        assert code == 0

    def test_main_invalid_ratio_exit_1(self, tmp_path: Path) -> None:
        source = tmp_path / "src"
        source.mkdir()
        output = tmp_path / "out"
        code = sd.main([
            "--source", str(source),
            "--output", str(output),
            "--train", "0.8", "--val", "0.4", "--test", "0.1",
            "--dry-run",
        ])
        assert code == 1

    def test_main_apply_mode_exit_0(self, tmp_path: Path) -> None:
        source = _make_annotated(tmp_path / "src", n_images=5)
        output = tmp_path / "out"
        code = sd.main([
            "--source", str(source),
            "--output", str(output),
            "--train", "0.6", "--val", "0.2", "--test", "0.2",
            "--apply",
        ])
        assert code == 0
        assert (output / "images" / "train").is_dir()
