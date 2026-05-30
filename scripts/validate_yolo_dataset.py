#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7B: YOLO Dataset Validator
================================================

Bir YOLO formatındaki dataset klasörünü doğrular:
  - Klasör yapısı (images/train, images/val, images/test, labels/*)
  - Her image için karşılık gelen label dosyası
  - Label satır formatı: class_id x y w h (normalise edilmiş 0-1)
  - class_id değerinin config'deki sınıf listesinde yer alıp almadığı
  - Boş label dosyası uyarısı (allowed — nesne yok)
  - Orphan label tespiti (image'siz label)
  - Desteklenmeyen dosya uzantısı uyarısı

Kullanım:
    python3.11 scripts/validate_yolo_dataset.py \\
        --dataset data/yolo \\
        --config  configs/dataset.example.yaml

    # Sadece yapı kontrolü (config gerektirmez):
    python3.11 scripts/validate_yolo_dataset.py --dataset data/yolo

Çıkış kodu:
    0 → YOLO DATASET VALIDATION PASS
    1 → YOLO DATASET VALIDATION FAIL (veya dataset klasörü boş/yok)

Bağımlılık: Yalnızca standart kütüphane.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import NamedTuple

# ─────────────────────────────────────────────────────────────────────────────
# ANSI renk sabitleri
# ─────────────────────────────────────────────────────────────────────────────

_COLOR  = sys.stdout.isatty()
_GREEN  = "\033[32m" if _COLOR else ""
_YELLOW = "\033[33m" if _COLOR else ""
_RED    = "\033[31m" if _COLOR else ""
_BOLD   = "\033[1m"  if _COLOR else ""
_RESET  = "\033[0m"  if _COLOR else ""

# ─────────────────────────────────────────────────────────────────────────────
# Sabitler
# ─────────────────────────────────────────────────────────────────────────────

SPLITS: tuple[str, ...] = ("train", "val", "test")
IMAGE_EXTENSIONS: frozenset[str] = frozenset({".jpg", ".jpeg", ".png"})
WARN_EXTENSIONS: frozenset[str] = frozenset({".pt", ".onnx", ".engine", ".mp4", ".avi"})


# ─────────────────────────────────────────────────────────────────────────────
# Veri yapıları
# ─────────────────────────────────────────────────────────────────────────────


class ValidationIssue(NamedTuple):
    kind: str          # "error" | "warning"
    path: str          # İlgili dosya/klasör yolu
    message: str       # Açıklama


class ValidationReport(NamedTuple):
    issues: list[ValidationIssue]
    image_count: int
    label_count: int
    bbox_count: int
    empty_label_count: int
    orphan_label_count: int

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.kind == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.kind == "warning"]

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0


# ─────────────────────────────────────────────────────────────────────────────
# YAML'dan sınıf listesi okuma (stdlib — PyYAML gerektirmez)
# ─────────────────────────────────────────────────────────────────────────────


def parse_class_names_from_yaml(yaml_path: Path) -> dict[int, str] | None:
    """
    YOLO dataset YAML'ındaki `names:` bloğunu stdlib ile ayrıştırır.

    Desteklenen formatlar:
        names:
          0: person
          1: raised_hand

        names: [person, raised_hand, ambiguous]

    Returns:
        {int_id: class_name} veya ayrıştırılamazsa None.
    """
    if not yaml_path.exists():
        return None

    text = yaml_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    names: dict[int, str] = {}

    # Liste formatı: names: [a, b, c]
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("names:") and "[" in stripped:
            inner = stripped[stripped.index("[") + 1 : stripped.rindex("]")]
            parts = [p.strip().strip("'\"") for p in inner.split(",")]
            return {i: p for i, p in enumerate(parts) if p}

    # Blok formatı: 0: person
    in_names = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("names:"):
            in_names = True
            continue
        if in_names:
            if not line.startswith(" ") and not line.startswith("\t") and stripped:
                break  # names bloğu bitti
            if ":" in stripped:
                try:
                    id_part, name_part = stripped.split(":", 1)
                    # Satır içi YAML yorumlarını (#...) temizle
                    raw_name = name_part.strip().strip("'\"")
                    clean_name = raw_name.split("#")[0].strip()
                    if clean_name:
                        names[int(id_part.strip())] = clean_name
                except ValueError:
                    pass

    return names if names else None


# ─────────────────────────────────────────────────────────────────────────────
# Label satır doğrulama
# ─────────────────────────────────────────────────────────────────────────────


def validate_label_line(
    line: str,
    line_no: int,
    label_path: Path,
    valid_class_ids: set[int] | None,
) -> list[ValidationIssue]:
    """Tek bir label satırını doğrular.

    Format: class_id x_center y_center width height
    Tüm değerler boşlukla ayrılmış olmalı.
    """
    issues: list[ValidationIssue] = []
    parts = line.strip().split()

    if len(parts) != 5:
        issues.append(ValidationIssue(
            kind="error",
            path=str(label_path),
            message=f"Satır {line_no}: beklenen 5 sütun, gelen {len(parts)} → '{line.strip()}'",
        ))
        return issues

    try:
        class_id = int(parts[0])
    except ValueError:
        issues.append(ValidationIssue(
            kind="error",
            path=str(label_path),
            message=f"Satır {line_no}: class_id tam sayı değil → '{parts[0]}'",
        ))
        return issues

    if valid_class_ids is not None and class_id not in valid_class_ids:
        issues.append(ValidationIssue(
            kind="error",
            path=str(label_path),
            message=(
                f"Satır {line_no}: class_id={class_id} config'de tanımlı sınıflar "
                f"{sorted(valid_class_ids)} içinde yok"
            ),
        ))

    try:
        coords = [float(p) for p in parts[1:]]
    except ValueError:
        issues.append(ValidationIssue(
            kind="error",
            path=str(label_path),
            message=f"Satır {line_no}: koordinatlar sayısal değil → {parts[1:]}",
        ))
        return issues

    x_c, y_c, w, h = coords

    for name, val in [("x_center", x_c), ("y_center", y_c), ("width", w), ("height", h)]:
        if not (0.0 <= val <= 1.0):
            issues.append(ValidationIssue(
                kind="error",
                path=str(label_path),
                message=f"Satır {line_no}: {name}={val:.4f} — 0.0–1.0 aralığı dışında",
            ))

    if w <= 0.0:
        issues.append(ValidationIssue(
            kind="error",
            path=str(label_path),
            message=f"Satır {line_no}: width={w} — pozitif olmalı",
        ))

    if h <= 0.0:
        issues.append(ValidationIssue(
            kind="error",
            path=str(label_path),
            message=f"Satır {line_no}: height={h} — pozitif olmalı",
        ))

    return issues


# ─────────────────────────────────────────────────────────────────────────────
# Temel kontrol fonksiyonları
# ─────────────────────────────────────────────────────────────────────────────


def check_split_directories(dataset_root: Path) -> list[ValidationIssue]:
    """images/* ve labels/* split klasörlerinin var olup olmadığını kontrol eder."""
    issues: list[ValidationIssue] = []
    for sub in ("images", "labels"):
        for split in SPLITS:
            path = dataset_root / sub / split
            if not path.is_dir():
                issues.append(ValidationIssue(
                    kind="error",
                    path=str(path),
                    message=f"Klasör bulunamadı: {sub}/{split}/",
                ))
    return issues


def collect_image_label_pairs(
    dataset_root: Path,
    split: str,
) -> tuple[dict[str, Path], dict[str, Path]]:
    """
    Verilen split için image ve label dosyalarını toplar.

    Returns:
        (images: {stem: path}, labels: {stem: path})
    """
    img_dir = dataset_root / "images" / split
    lbl_dir = dataset_root / "labels" / split

    images: dict[str, Path] = {}
    if img_dir.is_dir():
        for f in img_dir.iterdir():
            if f.suffix.lower() in IMAGE_EXTENSIONS:
                images[f.stem] = f

    labels: dict[str, Path] = {}
    if lbl_dir.is_dir():
        for f in lbl_dir.iterdir():
            if f.suffix == ".txt":
                labels[f.stem] = f

    return images, labels


def check_image_label_pairing(
    dataset_root: Path,
    split: str,
) -> tuple[list[ValidationIssue], int, int]:
    """Her image için label var mı ve her label için image var mı kontrol eder.

    Returns:
        (issues, matched_count, orphan_label_count)
    """
    issues: list[ValidationIssue] = []
    images, labels = collect_image_label_pairs(dataset_root, split)

    # Label'ı olmayan image'ler
    for stem, img_path in images.items():
        if stem not in labels:
            issues.append(ValidationIssue(
                kind="error",
                path=str(img_path),
                message=f"[{split}] image için label dosyası bulunamadı: {stem}.txt",
            ))

    # Image'ı olmayan (orphan) label'lar
    orphan_count = 0
    for stem, lbl_path in labels.items():
        if stem not in images:
            orphan_count += 1
            issues.append(ValidationIssue(
                kind="warning",
                path=str(lbl_path),
                message=f"[{split}] orphan label (karşılık gelen image yok): {stem}.txt",
            ))

    return issues, len(images), orphan_count


def check_label_file(
    label_path: Path,
    split: str,
    valid_class_ids: set[int] | None,
) -> tuple[list[ValidationIssue], int, bool]:
    """Tek bir label dosyasının içeriğini doğrular.

    Returns:
        (issues, bbox_count, is_empty)
    """
    issues: list[ValidationIssue] = []
    content = label_path.read_text(encoding="utf-8").strip()

    if not content:
        issues.append(ValidationIssue(
            kind="warning",
            path=str(label_path),
            message=f"[{split}] Boş label dosyası (nesne yok — geçerli): {label_path.name}",
        ))
        return issues, 0, True

    bbox_count = 0
    for line_no, line in enumerate(content.splitlines(), start=1):
        if not line.strip():
            continue
        line_issues = validate_label_line(line, line_no, label_path, valid_class_ids)
        issues.extend(line_issues)
        if not line_issues:
            bbox_count += 1

    return issues, bbox_count, False


def check_warn_files(dataset_root: Path) -> list[ValidationIssue]:
    """Yanlışlıkla commit edilmiş büyük binary dosyaları uyarır."""
    issues: list[ValidationIssue] = []
    for fpath in dataset_root.rglob("*"):
        if fpath.is_file() and fpath.suffix.lower() in WARN_EXTENSIONS:
            size_mb = fpath.stat().st_size / (1024 * 1024)
            issues.append(ValidationIssue(
                kind="warning",
                path=str(fpath),
                message=f"Binary/model dosyası ({size_mb:.1f} MB) — Git'e commit edilmemeli",
            ))
    return issues


# ─────────────────────────────────────────────────────────────────────────────
# Ana doğrulama akışı
# ─────────────────────────────────────────────────────────────────────────────


def validate_yolo_dataset(
    dataset_root: Path,
    config_path: Path | None = None,
) -> ValidationReport:
    """
    YOLO dataset doğrulamasını çalıştırır ve rapor döner.

    Args:
        dataset_root: data/yolo gibi dataset kök klasörü.
        config_path:  dataset.example.yaml gibi YOLO config (opsiyonel).
    """
    issues: list[ValidationIssue] = []
    total_images = 0
    total_labels = 0
    total_bboxes = 0
    total_empty = 0
    total_orphans = 0

    # Config'den sınıf ID'leri
    valid_class_ids: set[int] | None = None
    if config_path is not None:
        names = parse_class_names_from_yaml(config_path)
        if names:
            valid_class_ids = set(names.keys())
        else:
            issues.append(ValidationIssue(
                kind="warning",
                path=str(config_path),
                message="Config'deki 'names' bloğu ayrıştırılamadı; class_id kontrolü atlandı",
            ))

    # ── 1. Klasör yapısı ──────────────────────────────────────────────────────
    dir_issues = check_split_directories(dataset_root)
    issues.extend(dir_issues)

    # Klasör hataları varsa label kontrolü yapma
    if any(i.kind == "error" for i in dir_issues):
        return ValidationReport(
            issues=issues,
            image_count=0,
            label_count=0,
            bbox_count=0,
            empty_label_count=0,
            orphan_label_count=0,
        )

    # ── 2. Her split için image-label kontrolü ─────────────────────────────────
    for split in SPLITS:
        pair_issues, img_count, orphan_count = check_image_label_pairing(
            dataset_root, split
        )
        issues.extend(pair_issues)
        total_images += img_count
        total_orphans += orphan_count

        # ── 3. Label dosyası içerik kontrolü ─────────────────────────────────
        _, labels = collect_image_label_pairs(dataset_root, split)
        for stem, lbl_path in labels.items():
            lbl_issues, bbox_count, is_empty = check_label_file(
                lbl_path, split, valid_class_ids
            )
            issues.extend(lbl_issues)
            total_bboxes += bbox_count
            total_labels += 1
            if is_empty:
                total_empty += 1

    # ── 4. Binary/model dosyası uyarıları ─────────────────────────────────────
    issues.extend(check_warn_files(dataset_root))

    return ValidationReport(
        issues=issues,
        image_count=total_images,
        label_count=total_labels,
        bbox_count=total_bboxes,
        empty_label_count=total_empty,
        orphan_label_count=total_orphans,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Rapor yazdırma
# ─────────────────────────────────────────────────────────────────────────────


def print_report(report: ValidationReport, dataset_root: Path) -> None:
    print(f"\nÖzet:")
    print(f"  Görüntü       : {report.image_count}")
    print(f"  Label dosyası : {report.label_count}")
    print(f"  Toplam bbox   : {report.bbox_count}")
    print(f"  Boş label     : {report.empty_label_count}")
    print(f"  Orphan label  : {report.orphan_label_count}")

    if report.warnings:
        print(f"\n{_YELLOW}Uyarılar ({len(report.warnings)}):{_RESET}")
        for w in report.warnings:
            print(f"  {_YELLOW}[WARN]{_RESET} {w.message}")
            print(f"         {w.path}")

    if report.errors:
        print(f"\n{_RED}Hatalar ({len(report.errors)}):{_RESET}")
        for e in report.errors:
            print(f"  {_RED}[FAIL]{_RESET} {e.message}")
            print(f"         {e.path}")


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="RaiseTrack AI Evre 7B – YOLO Dataset Validator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "--dataset",
        required=True,
        help="Dataset kök klasörü (örn: data/yolo)",
    )
    p.add_argument(
        "--config",
        default=None,
        help="YOLO dataset config YAML (örn: configs/dataset.example.yaml)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    dataset_root = Path(args.dataset).resolve()
    config_path = Path(args.config).resolve() if args.config else None

    print(f"RaiseTrack AI – YOLO Dataset Validation  [{dataset_root}]")
    print("=" * 56)

    if not dataset_root.exists():
        print(f"{_RED}[FAIL]{_RESET} Dataset klasörü bulunamadı: {dataset_root}", file=sys.stderr)
        print(f"\n{_BOLD}{_RED}YOLO DATASET VALIDATION FAIL{_RESET}", file=sys.stderr)
        return 1

    report = validate_yolo_dataset(dataset_root, config_path)
    print_report(report, dataset_root)

    print()
    if report.passed:
        print(f"{_BOLD}{_GREEN}YOLO DATASET VALIDATION PASS{_RESET}")
        return 0
    else:
        print(f"{_BOLD}{_RED}YOLO DATASET VALIDATION FAIL{_RESET}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
