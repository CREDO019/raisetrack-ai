#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7E: Intake Manifest Creator
================================================

Annotated staging klasorunden metadata-only intake manifest uretir.
Goruntu icerigini analiz etmez, yuz tanima yapmaz, training calistirmaz.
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

from validate_annotations import is_name_like_filename  # noqa: E402
from validate_yolo_dataset import IMAGE_EXTENSIONS  # noqa: E402


FORBIDDEN_EXTENSIONS: frozenset[str] = frozenset(
    {".pt", ".onnx", ".engine", ".tflite", ".mp4", ".mov", ".avi", ".mkv"}
)
LARGE_FILE_BYTES = 2 * 1024 * 1024


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def collect_manifest_files(source: Path) -> tuple[list[dict], list[dict], list[str], dict]:
    images_dir = source / "images"
    labels_dir = source / "labels"
    images: dict[str, Path] = {}
    labels: dict[str, Path] = {}
    files: list[dict] = []
    excluded_files: list[dict] = []
    warnings: list[str] = []

    if images_dir.is_dir():
        for path in sorted(images_dir.iterdir()):
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
                images[path.stem] = path

    if labels_dir.is_dir():
        for path in sorted(labels_dir.iterdir()):
            if path.is_file() and path.suffix.lower() == ".txt":
                labels[path.stem] = path

    for path in sorted(source.rglob("*")) if source.exists() else []:
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix in FORBIDDEN_EXTENSIONS or path.stat().st_size >= LARGE_FILE_BYTES:
            reason = "forbidden_or_large_file"
            excluded_files.append({"path": _rel(path, source), "reason": reason})
            warnings.append(f"Excluded {reason}: {_rel(path, source)}")

    all_stems = sorted(set(images) | set(labels))
    for stem in all_stems:
        image_path = images.get(stem)
        label_path = labels.get(stem)
        entry = {
            "stem": stem,
            "image": _rel(image_path, source) if image_path else None,
            "label": _rel(label_path, source) if label_path else None,
            "has_image": image_path is not None,
            "has_label": label_path is not None,
        }
        files.append(entry)
        if image_path is None:
            warnings.append(f"Orphan label without image: {label_path.name if label_path else stem}")
        if label_path is None:
            warnings.append(f"Image without label: {image_path.name if image_path else stem}")
        if is_name_like_filename(stem):
            warnings.append(f"Name-like filename risk: {stem}")

    summary = {
        "image_count": len(images),
        "label_count": len(labels),
        "pair_count": sum(1 for item in files if item["has_image"] and item["has_label"]),
        "missing_label_count": sum(1 for item in files if item["has_image"] and not item["has_label"]),
        "orphan_label_count": sum(1 for item in files if item["has_label"] and not item["has_image"]),
    }
    return files, excluded_files, warnings, summary


def build_intake_manifest(
    *,
    source: Path,
    source_description: str,
    consent_confirmed: bool,
    privacy_reviewed: bool,
    contains_real_people: bool,
    face_blurring_applied: bool,
) -> dict:
    files, excluded_files, warnings, summary = collect_manifest_files(source)
    return {
        "intake_version": "pilot-intake-v0.1",
        "created_at": utc_now_iso(),
        "source_description": source_description,
        "source_path": str(source),
        "consent_confirmed": consent_confirmed,
        "privacy_review_required": True,
        "privacy_reviewed": privacy_reviewed,
        "allowed_use": "hand_raise_detection_only",
        "contains_real_people": contains_real_people,
        "face_blurring_applied": face_blurring_applied,
        "summary": summary,
        "files": files,
        "excluded_files": excluded_files,
        "warnings": warnings,
        "notes": [],
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create a metadata-only pilot data intake manifest.",
    )
    parser.add_argument("--source", required=True, help="Annotated source root")
    parser.add_argument("--output", required=True, help="Manifest output path")
    parser.add_argument(
        "--source-description",
        default="Permission-based pilot capture",
        help="Human-readable source description",
    )
    parser.add_argument("--consent-confirmed", action="store_true")
    parser.add_argument("--privacy-reviewed", action="store_true")
    parser.add_argument("--contains-real-people", action="store_true")
    parser.add_argument("--face-blurring-applied", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    source = Path(args.source).resolve()
    output = Path(args.output).resolve()

    manifest = build_intake_manifest(
        source=source,
        source_description=args.source_description,
        consent_confirmed=bool(args.consent_confirmed),
        privacy_reviewed=bool(args.privacy_reviewed),
        contains_real_people=bool(args.contains_real_people),
        face_blurring_applied=bool(args.face_blurring_applied),
    )

    payload = json.dumps(manifest, ensure_ascii=False, indent=2)
    if args.dry_run:
        print(payload)
        return 0

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(payload + "\n", encoding="utf-8")
    print(f"Intake manifest written: {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
