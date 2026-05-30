#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7A: Dataset Structure Validator
=====================================================

Veri seti klasör yapısını ve dokümantasyon dosyalarını doğrular.
Model eğitimi yapmaz. Sadece hazırlık sözleşmesini kontrol eder.

Kullanım:
    python3.11 scripts/validate_dataset_structure.py
    python3.11 scripts/validate_dataset_structure.py --root /path/to/project

Çıkış kodu:
    0 → DATASET STRUCTURE CHECK PASS
    1 → DATASET STRUCTURE CHECK FAIL

Bağımlılık:
    Sadece standart kütüphane (pathlib, sys, argparse) — yeni bağımlılık yok.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import NamedTuple

# ─────────────────────────────────────────────────────────────────────────────
# ANSI renk sabitleri
# ─────────────────────────────────────────────────────────────────────────────

_COLOR = sys.stdout.isatty()
_GREEN  = "\033[32m" if _COLOR else ""
_YELLOW = "\033[33m" if _COLOR else ""
_RED    = "\033[31m" if _COLOR else ""
_BOLD   = "\033[1m"  if _COLOR else ""
_RESET  = "\033[0m"  if _COLOR else ""


# ─────────────────────────────────────────────────────────────────────────────
# Sonuç tipleri
# ─────────────────────────────────────────────────────────────────────────────


class CheckResult(NamedTuple):
    """Tek bir kontrolün sonucu."""
    label: str
    passed: bool
    is_warning: bool = False
    detail: str = ""


# ─────────────────────────────────────────────────────────────────────────────
# Kontrol fonksiyonları (saf — test edilebilir)
# ─────────────────────────────────────────────────────────────────────────────


def check_directory_exists(root: Path, rel_path: str) -> CheckResult:
    """Klasörün var olup olmadığını kontrol eder."""
    target = root / rel_path
    exists = target.is_dir()
    return CheckResult(
        label=f"dir  {rel_path}/",
        passed=exists,
        detail="" if exists else f"Klasör bulunamadı: {target}",
    )


def check_file_exists(root: Path, rel_path: str, min_bytes: int = 10) -> CheckResult:
    """Dosyanın var olup olmadığını ve minimum boyut eşiğini kontrol eder."""
    target = root / rel_path
    if not target.exists():
        return CheckResult(
            label=f"file {rel_path}",
            passed=False,
            detail=f"Dosya bulunamadı: {target}",
        )
    size = target.stat().st_size
    if size < min_bytes:
        return CheckResult(
            label=f"file {rel_path}",
            passed=False,
            detail=f"Dosya çok küçük ({size} byte < {min_bytes})",
        )
    return CheckResult(label=f"file {rel_path}", passed=True)


def check_gitkeep_exists(root: Path, rel_dir: str) -> CheckResult:
    """.gitkeep dosyasının varlığını kontrol eder."""
    gitkeep = root / rel_dir / ".gitkeep"
    exists = gitkeep.exists()
    return CheckResult(
        label=f"keep {rel_dir}/.gitkeep",
        passed=exists,
        detail="" if exists else f".gitkeep bulunamadı: {gitkeep}",
    )


def scan_large_binary_files(root: Path) -> list[str]:
    """
    data/ ve configs/ içinde yanlışlıkla commit edilmiş büyük binary dosyaları tarar.

    Taranan uzantılar: .jpg, .jpeg, .png, .mp4, .avi, .mov, .pt, .pth, .onnx, .engine
    Büyük eşiği: 500 KB

    Returns:
        Yanlış yere girmiş olabilecek dosyaların listesi.
    """
    suspect_extensions = {
        ".jpg", ".jpeg", ".png", ".bmp", ".webp",
        ".mp4", ".avi", ".mov", ".mkv",
        ".pt", ".pth", ".onnx", ".engine", ".tflite",
    }
    size_threshold_bytes = 500 * 1024  # 500 KB
    suspects: list[str] = []

    scan_dirs = [root / "data", root / "configs"]
    for scan_dir in scan_dirs:
        if not scan_dir.is_dir():
            continue
        for fpath in scan_dir.rglob("*"):
            if fpath.is_file() and fpath.suffix.lower() in suspect_extensions:
                if fpath.stat().st_size > size_threshold_bytes:
                    rel = str(fpath.relative_to(root))
                    size_mb = fpath.stat().st_size / (1024 * 1024)
                    suspects.append(f"{rel}  ({size_mb:.1f} MB)")

    return suspects


def check_large_binary_files(root: Path) -> CheckResult:
    """Büyük binary dosya tarama kontrolü (uyarı, fail değil)."""
    suspects = scan_large_binary_files(root)
    if suspects:
        detail = "Büyük dosyalar bulundu (Git'e commit edilmemeli):\n" + "\n".join(
            f"  ⚠  {s}" for s in suspects
        )
        return CheckResult(
            label="warn büyük binary dosyalar",
            passed=True,  # uyarı — fail etmez
            is_warning=True,
            detail=detail,
        )
    return CheckResult(label="warn büyük binary dosyalar", passed=True, detail="temiz")


def check_yaml_has_classes(root: Path, yaml_path: str) -> CheckResult:
    """YAML dosyasında person, raised_hand, ambiguous sınıflarını kontrol eder."""
    target = root / yaml_path
    if not target.exists():
        return CheckResult(
            label=f"yaml {yaml_path} → class names",
            passed=False,
            detail=f"YAML dosyası bulunamadı: {target}",
        )

    content = target.read_text(encoding="utf-8")
    required_classes = ["person", "raised_hand", "ambiguous"]
    missing = [cls for cls in required_classes if cls not in content]

    if missing:
        return CheckResult(
            label=f"yaml {yaml_path} → class names",
            passed=False,
            detail=f"Eksik sınıflar: {missing}",
        )
    return CheckResult(label=f"yaml {yaml_path} → class names", passed=True)


# ─────────────────────────────────────────────────────────────────────────────
# Rapor yardımcıları
# ─────────────────────────────────────────────────────────────────────────────


def _print_result(result: CheckResult) -> None:
    if result.is_warning:
        prefix = f"{_YELLOW}[WARN]{_RESET}"
    elif result.passed:
        prefix = f"{_GREEN}[PASS]{_RESET}"
    else:
        prefix = f"{_RED}[FAIL]{_RESET}"

    print(f"{prefix} {result.label}")
    if result.detail and (result.is_warning or not result.passed):
        for line in result.detail.splitlines():
            print(f"       {line}")


# ─────────────────────────────────────────────────────────────────────────────
# Ana kontrol akışı
# ─────────────────────────────────────────────────────────────────────────────


def run_structure_check(root: Path) -> tuple[bool, list[CheckResult]]:
    """
    Tüm dataset yapı kontrollerini çalıştırır.

    Returns:
        (passed: bool, results: list[CheckResult])
    """
    results: list[CheckResult] = []

    # ── 1. Veri klasörleri ────────────────────────────────────────────────────
    for rel_dir in ["data/raw", "data/annotated", "data/yolo", "data/samples"]:
        results.append(check_directory_exists(root, rel_dir))
        results.append(check_gitkeep_exists(root, rel_dir))

    # ── 2. Config dosyaları ───────────────────────────────────────────────────
    results.append(check_directory_exists(root, "configs"))
    results.append(check_file_exists(root, "configs/dataset.example.yaml", min_bytes=50))
    results.append(check_yaml_has_classes(root, "configs/dataset.example.yaml"))

    # ── 3. Dokümantasyon dosyaları ────────────────────────────────────────────
    for doc in [
        "DATASET_STRATEGY.md",
        "ANNOTATION_GUIDE.md",
        "MODEL_TRAINING_PLAN.md",
        "data/README.md",
    ]:
        results.append(check_file_exists(root, doc, min_bytes=200))

    # ── 4. Büyük binary dosya uyarısı ─────────────────────────────────────────
    results.append(check_large_binary_files(root))

    # Fail sonuç var mı? (uyarılar dahil değil)
    failed = any(not r.passed and not r.is_warning for r in results)
    return not failed, results


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "RaiseTrack AI Evre 7A – Dataset Structure Validator\n"
            "Veri seti klasör yapısını ve sözleşme dosyalarını doğrular."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "--root",
        default=None,
        help=(
            "Proje kök dizini "
            "(varsayılan: bu script'in iki üst klasörü)"
        ),
    )
    return p


def _resolve_root(root_arg: str | None) -> Path:
    if root_arg is not None:
        return Path(root_arg).resolve()
    # scripts/validate_dataset_structure.py → iki üst: proje kökü
    return Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    """CLI giriş noktası. 0 → PASS, 1 → FAIL."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    root = _resolve_root(args.root)

    print(f"RaiseTrack AI – Dataset Structure Check  [{root}]")
    print("=" * 56)

    passed, results = run_structure_check(root)

    for result in results:
        _print_result(result)

    print()
    if passed:
        print(f"{_BOLD}{_GREEN}DATASET STRUCTURE CHECK PASS{_RESET}")
    else:
        print(f"{_BOLD}{_RED}DATASET STRUCTURE CHECK FAIL{_RESET}", file=sys.stderr)

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
