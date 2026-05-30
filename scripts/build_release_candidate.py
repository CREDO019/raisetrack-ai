#!/usr/bin/env python3.11
"""Build a safe release-candidate package from final project documents."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import shutil
import sys


REQUIRED_FILES = (
    "VERSION",
    "RELEASE_MANIFEST.json",
    "README.md",
    "FINAL_DEMO_GUIDE.md",
    "FINAL_DELIVERY_CHECKLIST.md",
    "PROJECT_FINAL_SUMMARY.md",
    "TECHNICAL_ARCHITECTURE_FINAL.md",
    "PRESENTATION_SCRIPT.md",
    "FINAL_TEST_COMMANDS.md",
    "LIMITATIONS_AND_NEXT_STEPS.md",
    "DEMO_REPORT_GUIDE.md",
    "PRIVACY_CHECKLIST.md",
    "HOMOGRAPHY_GUIDE.md",
    "CALIBRATION_GUIDE.md",
    "FIELD_PILOT_REPORT_GUIDE.md",
    "FIELD_PILOT_DECISION_POLICY.md",
    "HALL_PILOT_READINESS_CHECKLIST.md",
    "FIELD_VALIDATION_GUIDE.md",
    "VENUE_TEST_REPORT_TEMPLATE.md",
)

OPTIONAL_FILES = (
    "reports/demo/demo_report.md",
    "reports/demo/demo_report.json",
    "reports/field/field_pilot_report.md",
    "reports/field/field_pilot_report.json",
)


@dataclass(frozen=True)
class BuildReleaseCandidateResult:
    passed: bool
    copied_files: list[str]
    missing_required_files: list[str]
    output_path: Path


def build_release_candidate(project_root: Path, output_path: Path) -> BuildReleaseCandidateResult:
    root = project_root.resolve()
    out = output_path.resolve()

    missing = [rel for rel in REQUIRED_FILES if not (root / rel).exists()]
    if missing:
        return BuildReleaseCandidateResult(
            passed=False,
            copied_files=[],
            missing_required_files=missing,
            output_path=out,
        )

    out.mkdir(parents=True, exist_ok=True)

    copied_files: list[str] = []
    for rel in REQUIRED_FILES:
        src = root / rel
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied_files.append(rel)

    for rel in OPTIONAL_FILES:
        src = root / rel
        if not src.exists():
            continue
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied_files.append(rel)

    version_file = root / "VERSION"
    version_str = version_file.read_text(encoding="utf-8").strip() if version_file.exists() else "unknown"

    manifest = {
        "built_at": datetime.now(timezone.utc).isoformat(),
        "version": version_str,
        "source_project_root": str(root),
        "output_path": str(out),
        "copied_files": copied_files,
        "required_files": list(REQUIRED_FILES),
        "optional_files": list(OPTIONAL_FILES),
        "excluded_patterns": [
            ".venv",
            "data/raw",
            "runs",
            "wandb",
            "mlruns",
            "*.mp4",
            "*.mov",
            "*.avi",
            "*.mkv",
            "*.pt",
            "*.onnx",
            "*.engine",
            "*.tflite",
        ],
        "privacy_mode": "metadata_only_no_frame_storage",
    }

    package_manifest_path = out / "package_manifest.json"
    package_manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    return BuildReleaseCandidateResult(
        passed=True,
        copied_files=copied_files,
        missing_required_files=[],
        output_path=out,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build release-candidate package.")
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--output", default="release/raisetrack-ai-v1.0.0-rc2", help="Output directory path")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = build_release_candidate(Path(args.project_root), Path(args.output))
    if not result.passed:
        print(f"[FAIL] missing required files: {result.missing_required_files}")
        print("RELEASE CANDIDATE BUILD FAIL")
        return 1

    print(f"[PASS] output directory: {result.output_path}")
    print(f"[PASS] copied files: {len(result.copied_files)}")
    print("RELEASE CANDIDATE BUILD PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
