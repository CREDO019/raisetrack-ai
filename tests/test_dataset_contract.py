"""
Evre 7A: Dataset contract testleri.

Gerçek model eğitimi gerektirmez.
Dosya varlığı, doküman içeriği, YAML class isimleri
ve validate_dataset_structure yardımcı fonksiyonları test edilir.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# validate_dataset_structure modülünü scripts/ dizininden import et
_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import validate_dataset_structure as vds  # noqa: E402

PROJECT_ROOT = Path(__file__).parent.parent


# ─────────────────────────────────────────────────────────────────────────────
# 1. Dokümantasyon dosyaları var mı?
# ─────────────────────────────────────────────────────────────────────────────


class TestDatasetDocFilesExist:
    @pytest.mark.parametrize("filename", [
        "DATASET_STRATEGY.md",
        "ANNOTATION_GUIDE.md",
        "MODEL_TRAINING_PLAN.md",
        "data/README.md",
        "configs/dataset.example.yaml",
    ])
    def test_doc_exists_and_nonempty(self, filename: str) -> None:
        path = PROJECT_ROOT / filename
        assert path.exists(), f"Beklenen dosya bulunamadı: {filename}"
        assert path.stat().st_size > 100, f"{filename} çok kısa (< 100 byte)"


# ─────────────────────────────────────────────────────────────────────────────
# 2. Veri klasörleri var mı?
# ─────────────────────────────────────────────────────────────────────────────


class TestDataDirectoriesExist:
    @pytest.mark.parametrize("rel_dir", [
        "data/raw",
        "data/annotated",
        "data/yolo",
        "data/samples",
        "configs",
    ])
    def test_directory_exists(self, rel_dir: str) -> None:
        path = PROJECT_ROOT / rel_dir
        assert path.is_dir(), f"Beklenen klasör bulunamadı: {rel_dir}"

    @pytest.mark.parametrize("rel_dir", [
        "data/raw",
        "data/annotated",
        "data/yolo",
        "data/samples",
    ])
    def test_gitkeep_exists(self, rel_dir: str) -> None:
        gitkeep = PROJECT_ROOT / rel_dir / ".gitkeep"
        assert gitkeep.exists(), f".gitkeep bulunamadı: {rel_dir}/.gitkeep"


# ─────────────────────────────────────────────────────────────────────────────
# 3. configs/dataset.example.yaml içeriği
# ─────────────────────────────────────────────────────────────────────────────


class TestDatasetExampleYaml:
    @pytest.fixture(scope="class")
    def yaml_content(self) -> str:
        return (PROJECT_ROOT / "configs" / "dataset.example.yaml").read_text(encoding="utf-8")

    @pytest.mark.parametrize("class_name", ["person", "raised_hand", "ambiguous"])
    def test_yaml_contains_class(self, yaml_content: str, class_name: str) -> None:
        assert class_name in yaml_content, (
            f"dataset.example.yaml '{class_name}' sınıfını içermiyor"
        )

    def test_yaml_has_path_key(self, yaml_content: str) -> None:
        assert "path:" in yaml_content or "path :" in yaml_content, (
            "dataset.example.yaml 'path' anahtarını içermiyor"
        )

    def test_yaml_has_train_val_test_keys(self, yaml_content: str) -> None:
        for key in ["train:", "val:", "test:"]:
            assert key in yaml_content, (
                f"dataset.example.yaml '{key}' anahtarını içermiyor"
            )

    def test_yaml_has_nc_or_names(self, yaml_content: str) -> None:
        assert "names:" in yaml_content or "nc:" in yaml_content, (
            "dataset.example.yaml 'names' veya 'nc' anahtarını içermiyor"
        )

    def test_yaml_has_three_classes(self, yaml_content: str) -> None:
        # person, raised_hand, ambiguous — üçü de olmalı
        required = ["person", "raised_hand", "ambiguous"]
        missing = [c for c in required if c not in yaml_content]
        assert not missing, f"Eksik sınıflar: {missing}"


# ─────────────────────────────────────────────────────────────────────────────
# 4. ANNOTATION_GUIDE.md içeriği
# ─────────────────────────────────────────────────────────────────────────────


class TestAnnotationGuideContent:
    @pytest.fixture(scope="class")
    def guide(self) -> str:
        return (PROJECT_ROOT / "ANNOTATION_GUIDE.md").read_text(encoding="utf-8")

    def test_guide_mentions_ambiguous_class(self, guide: str) -> None:
        assert "ambiguous" in guide.lower(), (
            "ANNOTATION_GUIDE 'ambiguous' sınıfını açıklamıyor"
        )

    def test_guide_mentions_raised_hand(self, guide: str) -> None:
        assert "raised_hand" in guide.lower() or "raised hand" in guide.lower(), (
            "ANNOTATION_GUIDE 'raised_hand' sınıfını açıklamıyor"
        )

    def test_guide_mentions_yolo_format(self, guide: str) -> None:
        assert "yolo" in guide.lower(), (
            "ANNOTATION_GUIDE YOLO formatını belirtmiyor"
        )

    def test_guide_explains_bounding_box(self, guide: str) -> None:
        lower = guide.lower()
        assert "bbox" in lower or "bounding box" in lower or "box" in lower, (
            "ANNOTATION_GUIDE bounding box açıklaması içermiyor"
        )

    def test_guide_mentions_occlusion_handling(self, guide: str) -> None:
        lower = guide.lower()
        assert "oklüzyon" in lower or "occlu" in lower, (
            "ANNOTATION_GUIDE oklüzyon durumunu ele almıyor"
        )

    def test_guide_explains_ambiguous_examples(self, guide: str) -> None:
        # Saç düzeltme, esneme gibi örnekler olmalı
        lower = guide.lower()
        has_examples = any(
            kw in lower for kw in ("saç", "esneme", "telefon", "scratch", "yawn", "stretch")
        )
        assert has_examples, (
            "ANNOTATION_GUIDE ambiguous sınıfı için somut örnek içermiyor"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 5. DATASET_STRATEGY.md içeriği
# ─────────────────────────────────────────────────────────────────────────────


class TestDatasetStrategyContent:
    @pytest.fixture(scope="class")
    def strategy(self) -> str:
        return (PROJECT_ROOT / "DATASET_STRATEGY.md").read_text(encoding="utf-8")

    def test_strategy_mentions_privacy(self, strategy: str) -> None:
        lower = strategy.lower()
        assert "gizlilik" in lower or "privacy" in lower, (
            "DATASET_STRATEGY gizlilik politikasını içermiyor"
        )

    def test_strategy_mentions_no_face_recognition(self, strategy: str) -> None:
        lower = strategy.lower()
        assert "yüz" in lower or "face" in lower, (
            "DATASET_STRATEGY yüz tanıma olmadığını belirtmiyor"
        )

    def test_strategy_mentions_no_identity(self, strategy: str) -> None:
        lower = strategy.lower()
        assert "kimlik" in lower or "identity" in lower, (
            "DATASET_STRATEGY kişi kimliği olmadığını belirtmiyor"
        )

    def test_strategy_has_three_classes(self, strategy: str) -> None:
        for cls in ["person", "raised_hand", "ambiguous"]:
            assert cls in strategy, (
                f"DATASET_STRATEGY '{cls}' sınıfını tanımlamıyor"
            )

    def test_strategy_mentions_raw_not_in_repo(self, strategy: str) -> None:
        lower = strategy.lower()
        assert "commit" in lower or "git" in lower or "repo" in lower, (
            "DATASET_STRATEGY raw görüntülerin repo'ya girmemesi gerektiğini belirtmiyor"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 6. MODEL_TRAINING_PLAN.md içeriği
# ─────────────────────────────────────────────────────────────────────────────


class TestModelTrainingPlanContent:
    @pytest.fixture(scope="class")
    def plan(self) -> str:
        return (PROJECT_ROOT / "MODEL_TRAINING_PLAN.md").read_text(encoding="utf-8")

    def test_plan_mentions_yolov8(self, plan: str) -> None:
        lower = plan.lower()
        assert "yolov8" in lower or "yolo v8" in lower, (
            "MODEL_TRAINING_PLAN YOLOv8 adayını belirtmiyor"
        )

    def test_plan_mentions_yolo11(self, plan: str) -> None:
        lower = plan.lower()
        assert "yolo11" in lower or "yolo 11" in lower, (
            "MODEL_TRAINING_PLAN YOLO11 adayını belirtmiyor"
        )

    def test_plan_says_no_training_this_phase(self, plan: str) -> None:
        lower = plan.lower()
        has_no_training_note = any(
            kw in lower
            for kw in (
                "bu evrede",
                "this phase",
                "henüz",
                "ileride",
                "eğitim yok",
                "no training",
                "yapılmamaktadır",
                "yapılmıyor",
                "7b",
            )
        )
        assert has_no_training_note, (
            "MODEL_TRAINING_PLAN bu evrede eğitim yapılmadığını belirtmiyor"
        )

    def test_plan_defines_recall_metric(self, plan: str) -> None:
        assert "recall" in plan.lower(), (
            "MODEL_TRAINING_PLAN recall metriğini tanımlamıyor"
        )

    def test_plan_defines_precision_metric(self, plan: str) -> None:
        assert "precision" in plan.lower(), (
            "MODEL_TRAINING_PLAN precision metriğini tanımlamıyor"
        )

    def test_plan_mentions_train_val_test_split(self, plan: str) -> None:
        lower = plan.lower()
        has_split = (
            ("train" in lower and "val" in lower and "test" in lower)
            or "70" in plan
            or "80" in plan
        )
        assert has_split, (
            "MODEL_TRAINING_PLAN train/val/test ayrımını açıklamıyor"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 7. validate_dataset_structure yardımcı fonksiyon testleri
# ─────────────────────────────────────────────────────────────────────────────


class TestValidateDatasetStructureHelpers:
    """validate_dataset_structure.py'nin saf fonksiyonlarını test eder."""

    def test_check_directory_exists_pass(self, tmp_path: Path) -> None:
        (tmp_path / "mydir").mkdir()
        result = vds.check_directory_exists(tmp_path, "mydir")
        assert result.passed is True

    def test_check_directory_exists_fail(self, tmp_path: Path) -> None:
        result = vds.check_directory_exists(tmp_path, "nonexistent")
        assert result.passed is False

    def test_check_file_exists_pass(self, tmp_path: Path) -> None:
        f = tmp_path / "test.md"
        f.write_text("hello world — enough content", encoding="utf-8")
        result = vds.check_file_exists(tmp_path, "test.md", min_bytes=5)
        assert result.passed is True

    def test_check_file_exists_fail_missing(self, tmp_path: Path) -> None:
        result = vds.check_file_exists(tmp_path, "missing.md")
        assert result.passed is False

    def test_check_file_exists_fail_too_small(self, tmp_path: Path) -> None:
        f = tmp_path / "tiny.md"
        f.write_text("x", encoding="utf-8")
        result = vds.check_file_exists(tmp_path, "tiny.md", min_bytes=100)
        assert result.passed is False

    def test_check_gitkeep_pass(self, tmp_path: Path) -> None:
        d = tmp_path / "data" / "raw"
        d.mkdir(parents=True)
        (d / ".gitkeep").touch()
        result = vds.check_gitkeep_exists(tmp_path, "data/raw")
        assert result.passed is True

    def test_check_gitkeep_fail_missing(self, tmp_path: Path) -> None:
        (tmp_path / "data" / "raw").mkdir(parents=True)
        result = vds.check_gitkeep_exists(tmp_path, "data/raw")
        assert result.passed is False

    def test_check_yaml_has_classes_pass(self, tmp_path: Path) -> None:
        (tmp_path / "configs").mkdir()
        yaml = tmp_path / "configs" / "dataset.example.yaml"
        yaml.write_text(
            "path: data/yolo\ntrain: images/train\nval: images/val\ntest: images/test\n"
            "names:\n  0: person\n  1: raised_hand\n  2: ambiguous\n",
            encoding="utf-8",
        )
        result = vds.check_yaml_has_classes(tmp_path, "configs/dataset.example.yaml")
        assert result.passed is True

    def test_check_yaml_has_classes_fail_missing_class(self, tmp_path: Path) -> None:
        (tmp_path / "configs").mkdir()
        yaml = tmp_path / "configs" / "dataset.example.yaml"
        yaml.write_text(
            "names:\n  0: person\n  1: raised_hand\n",  # ambiguous eksik
            encoding="utf-8",
        )
        result = vds.check_yaml_has_classes(tmp_path, "configs/dataset.example.yaml")
        assert result.passed is False
        assert "ambiguous" in result.detail

    def test_check_yaml_has_classes_fail_no_file(self, tmp_path: Path) -> None:
        result = vds.check_yaml_has_classes(tmp_path, "configs/nonexistent.yaml")
        assert result.passed is False

    def test_scan_large_binary_files_empty(self, tmp_path: Path) -> None:
        (tmp_path / "data" / "raw").mkdir(parents=True)
        suspects = vds.scan_large_binary_files(tmp_path)
        assert suspects == []

    def test_scan_large_binary_files_detects_large_file(self, tmp_path: Path) -> None:
        data_dir = tmp_path / "data" / "raw"
        data_dir.mkdir(parents=True)
        big_file = data_dir / "test.jpg"
        big_file.write_bytes(b"x" * (600 * 1024))  # 600 KB — eşiği aşıyor
        suspects = vds.scan_large_binary_files(tmp_path)
        assert any("test.jpg" in s for s in suspects)

    def test_scan_large_binary_files_ignores_small_file(self, tmp_path: Path) -> None:
        data_dir = tmp_path / "data" / "samples"
        data_dir.mkdir(parents=True)
        small_file = data_dir / "sample.png"
        small_file.write_bytes(b"x" * (100 * 1024))  # 100 KB — eşiğin altı
        suspects = vds.scan_large_binary_files(tmp_path)
        assert not any("sample.png" in s for s in suspects)

    def test_check_large_binary_files_warning_not_fail(self, tmp_path: Path) -> None:
        # Büyük binary dosya uyarı verir ama PASS'e geçirilir
        data_dir = tmp_path / "data" / "raw"
        data_dir.mkdir(parents=True)
        big_file = data_dir / "large.pt"
        big_file.write_bytes(b"x" * (600 * 1024))
        result = vds.check_large_binary_files(tmp_path)
        assert result.passed is True       # fail etmez
        assert result.is_warning is True   # ama uyarı verir


# ─────────────────────────────────────────────────────────────────────────────
# 8. run_structure_check — entegrasyon (gerçek proje kökü)
# ─────────────────────────────────────────────────────────────────────────────


class TestRunStructureCheckIntegration:
    """Gerçek proje kökünde tam yapı kontrolü."""

    def test_structure_check_passes_on_project_root(self) -> None:
        passed, results = vds.run_structure_check(PROJECT_ROOT)
        failed_results = [r for r in results if not r.passed and not r.is_warning]
        assert passed is True, (
            "Dataset structure check başarısız:\n"
            + "\n".join(f"  FAIL: {r.label} — {r.detail}" for r in failed_results)
        )

    def test_no_hard_failures_in_project(self) -> None:
        _, results = vds.run_structure_check(PROJECT_ROOT)
        hard_fails = [r for r in results if not r.passed and not r.is_warning]
        assert len(hard_fails) == 0, (
            f"Beklenmedik hard fail'ler: {[r.label for r in hard_fails]}"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 9. main() çıkış kodu testleri
# ─────────────────────────────────────────────────────────────────────────────


class TestValidateDatasetMain:
    def test_main_pass_with_project_root(self) -> None:
        code = vds.main(["--root", str(PROJECT_ROOT)])
        assert code == 0

    def test_main_fail_with_missing_root(self, tmp_path: Path) -> None:
        # Boş dizinde — dosyalar yok
        code = vds.main(["--root", str(tmp_path)])
        assert code == 1
