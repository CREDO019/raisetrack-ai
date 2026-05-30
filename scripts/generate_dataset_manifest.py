#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7C: Dataset Manifest Generator
====================================================

Dataset hazırlama adımlarında sürüm ve kalite metadata'sını tek bir
manifest JSON dosyasında toplar.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from dataset_stats import compute_stats  # noqa: E402


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build_manifest(
    dataset_root: Path,
    config_path: Path | None,
    *,
    dataset_version: str,
    source_description: str,
    privacy_reviewed: bool,
    known_limitations: list[str] | None = None,
    excluded_files: list[str] | None = None,
    notes: list[str] | None = None,
) -> dict:
    stats = compute_stats(dataset_root, config_path)

    class_names_map: dict[str, str] = stats.get("class_names", {})
    class_counts: dict[str, int] = stats.get("class_counts", {})

    class_names_list = [name for _, name in sorted(class_names_map.items(), key=lambda item: int(item[0]))]

    bbox_count_by_class: dict[str, int] = {name: 0 for name in class_names_list}
    for class_id, count in class_counts.items():
        class_name = class_names_map.get(class_id, f"class_{class_id}")
        bbox_count_by_class[class_name] = bbox_count_by_class.get(class_name, 0) + int(count)

    splits = {}
    for split_name, split_stats in stats.get("splits", {}).items():
        splits[split_name] = {
            "images": int(split_stats.get("images", 0)),
            "labels": int(split_stats.get("labels", 0)),
        }

    totals = stats.get("totals", {})

    return {
        "dataset_version": dataset_version,
        "created_at": utc_now_iso(),
        "source_description": source_description,
        "privacy_reviewed": privacy_reviewed,
        "class_names": class_names_list,
        "splits": splits,
        "image_count": int(totals.get("images", 0)),
        "label_count": int(totals.get("labels", 0)),
        "bbox_count_by_class": bbox_count_by_class,
        "known_limitations": known_limitations or [],
        "excluded_files": excluded_files or [],
        "notes": notes or [],
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="RaiseTrack AI Evre 7C – Generate dataset manifest JSON.",
    )
    parser.add_argument("--dataset", required=True, help="Dataset root (e.g. data/yolo)")
    parser.add_argument("--config", default=None, help="Dataset config YAML")
    parser.add_argument("--output", required=True, help="Manifest output path")
    parser.add_argument("--dataset-version", default="pilot-v0.1", help="Manifest dataset version")
    parser.add_argument(
        "--source-description",
        default="Permission-based pilot dataset",
        help="Dataset source description",
    )
    parser.add_argument(
        "--privacy-reviewed",
        action="store_true",
        help="Mark privacy_reviewed=true in manifest",
    )
    parser.add_argument("--known-limitation", action="append", default=[], help="Known limitation entry")
    parser.add_argument("--excluded-file", action="append", default=[], help="Excluded file entry")
    parser.add_argument("--note", action="append", default=[], help="Additional notes entry")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Print manifest JSON to stdout")
    mode.add_argument("--apply", action="store_true", help="Write manifest JSON to output path")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    dataset_root = Path(args.dataset).resolve()
    config_path = Path(args.config).resolve() if args.config else None
    output_path = Path(args.output).resolve()

    manifest = build_manifest(
        dataset_root=dataset_root,
        config_path=config_path,
        dataset_version=args.dataset_version,
        source_description=args.source_description,
        privacy_reviewed=bool(args.privacy_reviewed),
        known_limitations=list(args.known_limitation),
        excluded_files=list(args.excluded_file),
        notes=list(args.note),
    )

    if args.dry_run:
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
        return 0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Manifest written: {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
