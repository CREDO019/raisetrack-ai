#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7C.5: Dummy YOLO Dataset Generator
========================================================

Gerçek kişi görüntüsü kullanmadan küçük sentetik PNG + YOLO label çiftleri
üretir. Model eğitimi veya inference çalıştırmaz.
"""

from __future__ import annotations

import argparse
import binascii
import shutil
import struct
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path

MODEL_OR_VIDEO_EXTENSIONS: frozenset[str] = frozenset(
    {".pt", ".onnx", ".engine", ".pth", ".tflite", ".mp4", ".avi", ".mov", ".mkv"}
)
PRIVACY_RISK_TERMS: tuple[str, ...] = (
    "name",
    "student",
    "ogrenci",
    "isim",
    "soyad",
    "person_",
    "face",
)
PNG_SIZE = 64


class DummyDatasetError(RuntimeError):
    """Controlled failure for invalid dummy dataset generation requests."""


@dataclass(frozen=True)
class DummyLabel:
    class_id: int
    x_center: float
    y_center: float
    width: float
    height: float

    def to_yolo_line(self) -> str:
        return (
            f"{self.class_id} "
            f"{self.x_center:.6f} {self.y_center:.6f} "
            f"{self.width:.6f} {self.height:.6f}"
        )


@dataclass(frozen=True)
class DummyItem:
    index: int
    image_path: Path
    label_path: Path
    labels: list[DummyLabel]


@dataclass(frozen=True)
class DummyDatasetPlan:
    output: Path
    items: list[DummyItem]

    @property
    def image_count(self) -> int:
        return len(self.items)

    @property
    def label_count(self) -> int:
        return len(self.items)


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    crc = binascii.crc32(kind + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)


def make_png(width: int = PNG_SIZE, height: int = PNG_SIZE, *, seed: int = 0) -> bytes:
    """Create a tiny valid RGB PNG using only the Python standard library."""
    if width <= 0 or height <= 0:
        raise ValueError("PNG width and height must be positive.")

    rows: list[bytes] = []
    for y in range(height):
        row = bytearray([0])  # PNG filter type 0.
        for x in range(width):
            r = (seed * 37 + x * 3) % 256
            g = (seed * 53 + y * 5) % 256
            b = (seed * 17 + x + y) % 256
            row.extend((r, g, b))
        rows.append(bytes(row))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    compressed = zlib.compress(b"".join(rows))
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", compressed)
        + _png_chunk(b"IEND", b"")
    )


def build_labels(index: int) -> list[DummyLabel]:
    """Return deterministic valid YOLO labels covering classes 0, 1, and 2."""
    first_class = index % 3
    labels = [
        DummyLabel(
            class_id=first_class,
            x_center=0.500000,
            y_center=0.500000,
            width=0.400000,
            height=0.500000,
        )
    ]
    if index % 2 == 1:
        labels.append(
            DummyLabel(
                class_id=(first_class + 1) % 3,
                x_center=0.600000,
                y_center=0.250000,
                width=0.150000,
                height=0.200000,
            )
        )
    if index % 5 == 0:
        labels.append(
            DummyLabel(
                class_id=2,
                x_center=0.300000,
                y_center=0.300000,
                width=0.200000,
                height=0.200000,
            )
        )
    return labels


def build_plan(output: Path, count: int) -> DummyDatasetPlan:
    if count <= 0:
        raise DummyDatasetError("count must be greater than zero.")

    items: list[DummyItem] = []
    image_dir = output / "images"
    label_dir = output / "labels"
    for index in range(count):
        stem = f"dummy_{index:04d}"
        items.append(
            DummyItem(
                index=index,
                image_path=image_dir / f"{stem}.png",
                label_path=label_dir / f"{stem}.txt",
                labels=build_labels(index),
            )
        )
    return DummyDatasetPlan(output=output, items=items)


def output_has_content(output: Path) -> bool:
    return output.exists() and any(output.iterdir())


def prepare_output(output: Path, *, overwrite: bool) -> None:
    if output_has_content(output) and not overwrite:
        raise DummyDatasetError(
            f"Output directory is not empty: {output}. Use --overwrite to regenerate."
        )

    output.mkdir(parents=True, exist_ok=True)
    if overwrite:
        for child in output.iterdir():
            if child.name in {"README.md", ".gitkeep"}:
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()


def write_dataset(plan: DummyDatasetPlan, *, overwrite: bool) -> DummyDatasetPlan:
    prepare_output(plan.output, overwrite=overwrite)
    image_dir = plan.output / "images"
    label_dir = plan.output / "labels"
    image_dir.mkdir(parents=True, exist_ok=True)
    label_dir.mkdir(parents=True, exist_ok=True)

    for item in plan.items:
        item.image_path.write_bytes(make_png(seed=item.index))
        item.label_path.write_text(
            "\n".join(label.to_yolo_line() for label in item.labels) + "\n",
            encoding="utf-8",
        )

    return plan


def scan_for_forbidden_outputs(output: Path) -> list[Path]:
    if not output.exists():
        return []
    return [
        path
        for path in output.rglob("*")
        if path.is_file() and path.suffix.lower() in MODEL_OR_VIDEO_EXTENSIONS
    ]


def has_privacy_risky_name(path: Path) -> bool:
    lower_name = path.name.lower()
    return any(term in lower_name for term in PRIVACY_RISK_TERMS)


def run_create_dummy_dataset(
    output: Path,
    *,
    count: int,
    apply: bool,
    overwrite: bool = False,
) -> DummyDatasetPlan:
    plan = build_plan(output, count)
    if apply:
        write_dataset(plan, overwrite=overwrite)
        forbidden = scan_for_forbidden_outputs(output)
        if forbidden:
            raise DummyDatasetError(f"Forbidden model/video files were generated: {forbidden}")
    return plan


def print_plan(plan: DummyDatasetPlan, *, dry_run: bool) -> None:
    print("RaiseTrack AI – Dummy YOLO Dataset")
    print("=" * 44)
    print(f"Output: {plan.output}")
    print(f"Count : {len(plan.items)}")
    print(f"Mode  : {'dry-run' if dry_run else 'apply'}")
    print()
    for item in plan.items[:10]:
        print(f"- {item.image_path.name} + {item.label_path.name}")
    if len(plan.items) > 10:
        print(f"... +{len(plan.items) - 10} more")
    print()
    if dry_run:
        print(f"[PASS] planned dummy dataset: count={len(plan.items)}")
    else:
        print(f"[PASS] dummy dataset written: images={plan.image_count} labels={plan.label_count}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="RaiseTrack AI Evre 7C.5 – Create a tiny dummy YOLO dataset.",
    )
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--count", type=int, default=6, help="Number of image-label pairs")
    parser.add_argument("--overwrite", action="store_true", help="Regenerate existing output")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Show planned files, write nothing")
    mode.add_argument("--apply", action="store_true", help="Write dummy files")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    output = Path(args.output).resolve()
    try:
        plan = run_create_dummy_dataset(
            output,
            count=args.count,
            apply=bool(args.apply),
            overwrite=bool(args.overwrite),
        )
    except DummyDatasetError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    print_plan(plan, dry_run=bool(args.dry_run))
    return 0


if __name__ == "__main__":
    sys.exit(main())
