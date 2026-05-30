#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7D.1: Readiness Fixture Generator
=======================================================

Creates a tiny synthetic YOLO split dataset for readiness checks.
No real person images, model training, inference, downloads, or artifacts.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from create_dummy_dataset import (  # noqa: E402
    DummyDatasetError,
    DummyLabel,
    build_labels,
    make_png,
    scan_for_forbidden_outputs,
)


SPLITS: tuple[str, ...] = ("train", "val", "test")


@dataclass(frozen=True)
class ReadinessFixtureItem:
    index: int
    split: str
    image_path: Path
    label_path: Path
    labels: list[DummyLabel]


@dataclass(frozen=True)
class ReadinessFixturePlan:
    output: Path
    items: list[ReadinessFixtureItem]

    def split_counts(self) -> dict[str, int]:
        return {split: sum(1 for item in self.items if item.split == split) for split in SPLITS}

    @property
    def image_count(self) -> int:
        return len(self.items)

    @property
    def label_count(self) -> int:
        return len(self.items)


def split_distribution(count: int) -> dict[str, int]:
    if count < 3:
        raise DummyDatasetError("count must be at least 3 so train/val/test are non-empty.")

    train = max(1, int(count * 0.7))
    val = max(1, int(count * 0.2))
    test = count - train - val
    if test < 1:
        test = 1
        train = count - val - test
    if train < 1:
        train = 1
        val = count - train - test

    return {"train": train, "val": val, "test": test}


def build_plan(output: Path, count: int) -> ReadinessFixturePlan:
    distribution = split_distribution(count)
    items: list[ReadinessFixtureItem] = []
    index = 0
    for split in SPLITS:
        for _ in range(distribution[split]):
            stem = f"readiness_{split}_{index:04d}"
            items.append(
                ReadinessFixtureItem(
                    index=index,
                    split=split,
                    image_path=output / "images" / split / f"{stem}.png",
                    label_path=output / "labels" / split / f"{stem}.txt",
                    labels=build_labels(index),
                )
            )
            index += 1
    return ReadinessFixturePlan(output=output, items=items)


def output_has_content(output: Path) -> bool:
    return output.exists() and any(output.iterdir())


def prepare_output(output: Path, *, overwrite: bool) -> None:
    if output_has_content(output) and not overwrite:
        raise DummyDatasetError(f"Output directory is not empty: {output}. Use --overwrite.")
    output.mkdir(parents=True, exist_ok=True)
    if overwrite:
        for child in output.iterdir():
            if child.name in {"README.md", ".gitkeep"}:
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()


def write_fixture(plan: ReadinessFixturePlan, *, overwrite: bool) -> ReadinessFixturePlan:
    prepare_output(plan.output, overwrite=overwrite)
    for split in SPLITS:
        (plan.output / "images" / split).mkdir(parents=True, exist_ok=True)
        (plan.output / "labels" / split).mkdir(parents=True, exist_ok=True)

    for item in plan.items:
        item.image_path.write_bytes(make_png(seed=item.index))
        item.label_path.write_text(
            "\n".join(label.to_yolo_line() for label in item.labels) + "\n",
            encoding="utf-8",
        )

    forbidden = scan_for_forbidden_outputs(plan.output)
    if forbidden:
        raise DummyDatasetError(f"Forbidden model/video files were generated: {forbidden}")
    return plan


def run_create_readiness_fixture(
    output: Path,
    *,
    count: int,
    apply: bool,
    overwrite: bool = False,
) -> ReadinessFixturePlan:
    plan = build_plan(output, count)
    if apply:
        write_fixture(plan, overwrite=overwrite)
    return plan


def print_plan(plan: ReadinessFixturePlan, *, dry_run: bool) -> None:
    print("RaiseTrack AI – Readiness Fixture")
    print("=" * 44)
    print(f"Output: {plan.output}")
    print(f"Count : {plan.image_count}")
    print(f"Mode  : {'dry-run' if dry_run else 'apply'}")
    print(f"Splits: {plan.split_counts()}")
    print()
    if dry_run:
        print("READINESS FIXTURE PLAN READY")
    else:
        print("READINESS FIXTURE CREATED")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create a synthetic YOLO readiness fixture without training.",
    )
    parser.add_argument("--output", required=True, help="Output YOLO dataset root")
    parser.add_argument("--count", type=int, default=9, help="Number of image-label pairs")
    parser.add_argument("--overwrite", action="store_true", help="Regenerate existing output")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Plan only, write nothing")
    mode.add_argument("--apply", action="store_true", help="Write fixture files")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        plan = run_create_readiness_fixture(
            Path(args.output).resolve(),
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
