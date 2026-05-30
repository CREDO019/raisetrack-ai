#!/usr/bin/env python3.11
"""Export a slim presentation package from final release documents."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import shutil
import sys


REQUIRED_FILES = (
    "PRESENTATION_SCRIPT.md",
    "PROJECT_FINAL_SUMMARY.md",
    "TECHNICAL_ARCHITECTURE_FINAL.md",
    "FINAL_DEMO_GUIDE.md",
    "DEMO_REPORT_GUIDE.md",
    "RELEASE_CANDIDATE.md",
    "FIELD_PILOT_REPORT_GUIDE.md",
)

OPTIONAL_FILES = (
    "reports/demo/demo_report.md",
    "reports/field/field_pilot_report.md",
)


@dataclass(frozen=True)
class ExportPresentationPackageResult:
    passed: bool
    copied_files: list[str]
    missing_required_files: list[str]


def export_presentation_package(project_root: Path, output_path: Path) -> ExportPresentationPackageResult:
    root = project_root.resolve()
    out = output_path.resolve()

    missing = [rel for rel in REQUIRED_FILES if not (root / rel).exists()]
    if missing:
        return ExportPresentationPackageResult(passed=False, copied_files=[], missing_required_files=missing)

    out.mkdir(parents=True, exist_ok=True)

    copied: list[str] = []
    for rel in REQUIRED_FILES:
        src = root / rel
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied.append(rel)

    for rel in OPTIONAL_FILES:
        src = root / rel
        if not src.exists():
            continue
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied.append(rel)

    return ExportPresentationPackageResult(passed=True, copied_files=copied, missing_required_files=[])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Export presentation package.")
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--output", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = export_presentation_package(Path(args.project_root), Path(args.output))
    if not result.passed:
        print(f"[FAIL] missing required files: {result.missing_required_files}")
        print("PRESENTATION PACKAGE EXPORT FAIL")
        return 1

    print(f"[PASS] copied files: {len(result.copied_files)}")
    print("PRESENTATION PACKAGE EXPORT PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
