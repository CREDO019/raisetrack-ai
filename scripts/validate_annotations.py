#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7C: Annotation Quality Validator
======================================================

Annotated image/label çiftleri için kalite ve format kontrolleri yapar.
Model eğitimi veya inference çalıştırmaz.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from validate_yolo_dataset import IMAGE_EXTENSIONS, parse_class_names_from_yaml, validate_label_line  # noqa: E402


NAME_LIKE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(^|[_-])(ad|soyad|isim|name|firstname|lastname|student|ogrenci)($|[_-])", re.IGNORECASE),
    re.compile(r"^[a-z]{3,}_[a-z]{3,}$", re.IGNORECASE),
)


@dataclass
class AnnotationValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    image_count: int = 0
    label_count: int = 0
    bbox_count: int = 0
    empty_label_count: int = 0
    orphan_label_count: int = 0
    missing_label_count: int = 0

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0


def _collect_images(images_dir: Path) -> dict[str, Path]:
    images: dict[str, Path] = {}
    if not images_dir.is_dir():
        return images
    for path in sorted(images_dir.iterdir()):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            images[path.stem] = path
    return images


def _collect_labels(labels_dir: Path) -> dict[str, Path]:
    labels: dict[str, Path] = {}
    if not labels_dir.is_dir():
        return labels
    for path in sorted(labels_dir.iterdir()):
        if path.is_file() and path.suffix.lower() == ".txt":
            labels[path.stem] = path
    return labels


def is_name_like_filename(stem: str) -> bool:
    """Dosya adında kişisel veri riski olabilecek desenleri kontrol eder."""
    normalized = stem.strip().lower()
    if not normalized:
        return False
    if any(char.isdigit() for char in normalized):
        return False
    return any(pattern.search(normalized) is not None for pattern in NAME_LIKE_PATTERNS)


def validate_annotations(
    images_dir: Path,
    labels_dir: Path,
    config_path: Path | None = None,
) -> AnnotationValidationReport:
    report = AnnotationValidationReport()

    images = _collect_images(images_dir)
    labels = _collect_labels(labels_dir)
    report.image_count = len(images)
    report.label_count = len(labels)

    valid_class_ids: set[int] | None = None
    if config_path is not None:
        names = parse_class_names_from_yaml(config_path)
        if names is None:
            report.warnings.append(
                f"Config parse edilemedi veya bulunamadı: {config_path}. class_id kontrolü atlandı."
            )
        else:
            valid_class_ids = set(names.keys())

    for stem, image_path in images.items():
        if stem not in labels:
            report.missing_label_count += 1
            report.warnings.append(f"Missing label: {image_path.name}")
        if is_name_like_filename(stem):
            report.warnings.append(f"Name-like filename risk: {image_path.name}")

    for stem, label_path in labels.items():
        if stem not in images:
            report.orphan_label_count += 1
            report.warnings.append(f"Orphan label: {label_path.name}")

        if is_name_like_filename(stem):
            report.warnings.append(f"Name-like filename risk: {label_path.name}")

        content = label_path.read_text(encoding="utf-8").strip()
        if not content:
            report.empty_label_count += 1
            report.warnings.append(f"Empty label: {label_path.name}")
            continue

        for line_no, line in enumerate(content.splitlines(), start=1):
            if not line.strip():
                continue
            line_issues = validate_label_line(
                line=line,
                line_no=line_no,
                label_path=label_path,
                valid_class_ids=valid_class_ids,
            )
            if line_issues:
                for issue in line_issues:
                    report.errors.append(f"{issue.path}: {issue.message}")
            else:
                report.bbox_count += 1

    if report.image_count == 0 and report.label_count == 0:
        report.warnings.append("No images or labels found; empty annotated dataset.")

    return report


def print_report(report: AnnotationValidationReport, images_dir: Path, labels_dir: Path) -> None:
    print("RaiseTrack AI – Annotation Validation")
    print("=" * 46)
    print(f"Images dir: {images_dir}")
    print(f"Labels dir: {labels_dir}")
    print()
    print(f"Images         : {report.image_count}")
    print(f"Labels         : {report.label_count}")
    print(f"BBoxes         : {report.bbox_count}")
    print(f"Empty labels   : {report.empty_label_count}")
    print(f"Missing labels : {report.missing_label_count}")
    print(f"Orphan labels  : {report.orphan_label_count}")

    if report.warnings:
        print(f"\nWarnings ({len(report.warnings)}):")
        for warning in report.warnings:
            print(f"  [WARN] {warning}")

    if report.errors:
        print(f"\nErrors ({len(report.errors)}):")
        for error in report.errors:
            print(f"  [FAIL] {error}")

    print()
    if report.passed:
        print("ANNOTATION VALIDATION PASS")
    else:
        print("ANNOTATION VALIDATION FAIL", file=sys.stderr)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="RaiseTrack AI Evre 7C – Validate annotation quality.",
    )
    parser.add_argument("--images", required=True, help="Images directory (e.g. data/annotated/images)")
    parser.add_argument("--labels", required=True, help="Labels directory (e.g. data/annotated/labels)")
    parser.add_argument(
        "--config",
        default=None,
        help="Dataset config yaml (e.g. configs/dataset.example.yaml)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    images_dir = Path(args.images).resolve()
    labels_dir = Path(args.labels).resolve()
    config_path = Path(args.config).resolve() if args.config else None

    report = validate_annotations(images_dir, labels_dir, config_path)
    print_report(report, images_dir, labels_dir)
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
