#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7C: Pilot Dataset Preparation Tool
========================================================

Annotated kaynak klasöründeki image/label eşlerini kontrol eder ve
isteğe bağlı olarak staging klasörüne kopyalar.

Bu araç video'dan frame çıkarmaz, model çalıştırmaz.
Sadece dosya eşleşme ve staging amaçlıdır.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

IMAGE_EXTENSIONS: frozenset[str] = frozenset({".jpg", ".jpeg", ".png"})
SUSPECT_EXTENSIONS: frozenset[str] = frozenset(
    {".mp4", ".avi", ".mov", ".mkv", ".pt", ".onnx", ".engine", ".pth", ".tflite"}
)
SUSPECT_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB


@dataclass(frozen=True)
class ImageLabelPair:
    stem: str
    image_path: Path
    label_path: Path


@dataclass
class PrepareReport:
    source: Path
    output: Path
    pairs: list[ImageLabelPair]
    missing_labels: list[Path]
    orphan_labels: list[Path]
    suspect_files: list[Path]
    copied_pairs: int = 0

    @property
    def pair_count(self) -> int:
        return len(self.pairs)

    @property
    def missing_label_count(self) -> int:
        return len(self.missing_labels)

    @property
    def orphan_label_count(self) -> int:
        return len(self.orphan_labels)


def collect_files(source: Path) -> tuple[dict[str, Path], dict[str, Path]]:
    """data/annotated altından image ve label haritalarını toplar."""
    image_dir = source / "images"
    label_dir = source / "labels"

    images: dict[str, Path] = {}
    labels: dict[str, Path] = {}

    if image_dir.is_dir():
        for path in sorted(image_dir.iterdir()):
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
                images[path.stem] = path

    if label_dir.is_dir():
        for path in sorted(label_dir.iterdir()):
            if path.is_file() and path.suffix.lower() == ".txt":
                labels[path.stem] = path

    return images, labels


def collect_pairs(source: Path) -> PrepareReport:
    """
    Eşleşen image-label çiftlerini ve eşleşmeyen dosyaları raporlar.
    """
    images, labels = collect_files(source)

    pairs: list[ImageLabelPair] = []
    missing_labels: list[Path] = []
    orphan_labels: list[Path] = []

    for stem, image_path in images.items():
        label_path = labels.get(stem)
        if label_path is None:
            missing_labels.append(image_path)
            continue
        pairs.append(ImageLabelPair(stem=stem, image_path=image_path, label_path=label_path))

    for stem, label_path in labels.items():
        if stem not in images:
            orphan_labels.append(label_path)

    return PrepareReport(
        source=source,
        output=Path("."),
        pairs=pairs,
        missing_labels=missing_labels,
        orphan_labels=orphan_labels,
        suspect_files=[],
    )


def scan_suspect_files(source: Path) -> list[Path]:
    """
    Kaynak klasörde video/model veya büyük dosya olabilecek öğeleri işaretler.
    """
    suspects: list[Path] = []
    if not source.exists():
        return suspects

    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        is_suspect_type = suffix in SUSPECT_EXTENSIONS
        is_large = path.stat().st_size >= SUSPECT_SIZE_BYTES
        if is_suspect_type or is_large:
            suspects.append(path)
    return suspects


def stage_pairs(pairs: list[ImageLabelPair], output: Path) -> int:
    """
    Pair dosyalarını data/yolo/_prepared altına kopyalar.
    """
    image_out = output / "_prepared" / "images"
    label_out = output / "_prepared" / "labels"
    image_out.mkdir(parents=True, exist_ok=True)
    label_out.mkdir(parents=True, exist_ok=True)

    copied = 0
    for pair in pairs:
        shutil.copy2(pair.image_path, image_out / pair.image_path.name)
        shutil.copy2(pair.label_path, label_out / pair.label_path.name)
        copied += 1
    return copied


def run_prepare(source: Path, output: Path, *, apply: bool) -> PrepareReport:
    """Ana hazırlık akışı."""
    report = collect_pairs(source)
    report.output = output
    report.suspect_files = scan_suspect_files(source)

    if apply and report.pairs:
        report.copied_pairs = stage_pairs(report.pairs, output)

    return report


def print_report(report: PrepareReport, *, dry_run: bool) -> None:
    print("RaiseTrack AI – Prepare Dataset")
    print("=" * 44)
    print(f"Source: {report.source}")
    print(f"Output: {report.output}")
    print(f"Mode  : {'dry-run' if dry_run else 'apply'}")
    print()
    print(f"Pairs          : {report.pair_count}")
    print(f"Missing labels : {report.missing_label_count}")
    print(f"Orphan labels  : {report.orphan_label_count}")
    print(f"Suspect files  : {len(report.suspect_files)}")
    if not dry_run:
        print(f"Copied pairs   : {report.copied_pairs}")

    if report.missing_labels:
        print("\n[WARN] Missing label files:")
        for path in report.missing_labels[:10]:
            print(f"  - {path}")
        if len(report.missing_labels) > 10:
            print(f"  ... +{len(report.missing_labels) - 10} more")

    if report.orphan_labels:
        print("\n[WARN] Orphan label files:")
        for path in report.orphan_labels[:10]:
            print(f"  - {path}")
        if len(report.orphan_labels) > 10:
            print(f"  ... +{len(report.orphan_labels) - 10} more")

    if report.suspect_files:
        print("\n[WARN] Large/binary/video/model files detected:")
        for path in report.suspect_files[:10]:
            print(f"  - {path}")
        if len(report.suspect_files) > 10:
            print(f"  ... +{len(report.suspect_files) - 10} more")

    if dry_run:
        print("\nPREPARE DATASET DRY-RUN COMPLETE")
    else:
        print("\nPREPARE DATASET APPLY COMPLETE")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="RaiseTrack AI Evre 7C – Prepare dataset pairs for staging.",
    )
    parser.add_argument("--source", required=True, help="Annotated source root (e.g. data/annotated)")
    parser.add_argument("--output", required=True, help="Output root (e.g. data/yolo)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Only report, no file copy")
    mode.add_argument("--apply", action="store_true", help="Copy pairs to output/_prepared/")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    source = Path(args.source).resolve()
    output = Path(args.output).resolve()
    dry_run = bool(args.dry_run)

    if not source.exists():
        print(f"[FAIL] Source path not found: {source}", file=sys.stderr)
        return 1

    report = run_prepare(source, output, apply=bool(args.apply))
    print_report(report, dry_run=dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
