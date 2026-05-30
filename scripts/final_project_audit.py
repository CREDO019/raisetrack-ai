#!/usr/bin/env python3.11
"""Final repository privacy/artifact audit for Evre 11A/11B/11C."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import sys


FORBIDDEN_VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv"}
FORBIDDEN_MODEL_EXTS = {".pt", ".onnx", ".engine", ".tflite"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
ALLOWED_IMAGE_PREFIXES = ("data/samples/", "tests/fixtures/", "docs/samples/")
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache"}
FORBIDDEN_DIRS = ("runs", "wandb")

REQUIRED_DOCS = (
    "README.md",
    "PRIVACY_CHECKLIST.md",
    "HOMOGRAPHY_GUIDE.md",
    "MEDIA_PREVIEW_POLICY.md",
    "FINAL_DEMO_GUIDE.md",
    "FINAL_DELIVERY_CHECKLIST.md",
    "DEMO_REPORT_GUIDE.md",
)


@dataclass(frozen=True)
class StepResult:
    name: str
    passed: bool
    message: str


@dataclass(frozen=True)
class FinalProjectAuditResult:
    passed: bool
    steps: list[StepResult]


def run_final_project_audit(project_root: Path) -> FinalProjectAuditResult:
    steps: list[StepResult] = []
    root = project_root.resolve()

    _check_required_docs(root, steps)
    _check_forbidden_dirs(root, steps)
    _check_forbidden_artifacts(root, steps)
    _check_policy_texts(root, steps)
    _check_field_pilot_audit(root, steps)

    return FinalProjectAuditResult(passed=all(step.passed for step in steps), steps=steps)


def _check_required_docs(root: Path, steps: list[StepResult]) -> None:
    missing = [doc for doc in REQUIRED_DOCS if not (root / doc).exists()]
    if missing:
        _record(steps, "required_docs", False, f"missing docs: {missing}")
        return
    _record(steps, "required_docs", True, "required docs exist")


def _check_forbidden_dirs(root: Path, steps: list[StepResult]) -> None:
    found = [name for name in FORBIDDEN_DIRS if (root / name).exists()]
    if found:
        _record(steps, "forbidden_dirs", False, f"forbidden directories exist: {found}")
        return
    _record(steps, "forbidden_dirs", True, "forbidden directories not found")


def _check_forbidden_artifacts(root: Path, steps: list[StepResult]) -> None:
    violations: list[str] = []
    for path in _iter_repo_files(root):
        rel = path.relative_to(root).as_posix()
        suffix = path.suffix.lower()
        if suffix in FORBIDDEN_VIDEO_EXTS:
            violations.append(rel)
            continue
        if suffix in FORBIDDEN_MODEL_EXTS:
            violations.append(rel)
            continue
        if suffix in IMAGE_EXTS and not rel.startswith(ALLOWED_IMAGE_PREFIXES):
            violations.append(rel)

    if violations:
        _record(steps, "forbidden_artifacts", False, f"forbidden artifacts: {violations[:10]}")
        return
    _record(steps, "forbidden_artifacts", True, "no forbidden artifacts detected")


def _check_policy_texts(root: Path, steps: list[StepResult]) -> None:
    readme = (root / "README.md").read_text(encoding="utf-8").lower()
    privacy = (root / "PRIVACY_CHECKLIST.md").read_text(encoding="utf-8").lower()

    evre_11_ok = "evre 11" in readme
    raw_policy_ok = "/camera/frame" in privacy and "/loop/frame" in privacy
    preview_policy_ok = "preview" in readme or "media_preview_policy" in readme
    homography_ok = "homography_guide.md" in readme or "homography" in readme
    final_demo_guide_ok = "final_demo_guide.md" in readme or (root / "FINAL_DEMO_GUIDE.md").exists()

    _record(steps, "readme_evre11", evre_11_ok, "README includes Evre 11 section")
    _record(steps, "raw_endpoint_policy", raw_policy_ok, "raw endpoint policy documented")
    _record(steps, "preview_policy_docs", preview_policy_ok, "preview policy documented")
    _record(steps, "homography_guide", homography_ok, "homography guide documented")
    _record(steps, "final_demo_guide", final_demo_guide_ok, "final demo guide documented")


def _check_field_pilot_audit(root: Path, steps: list[StepResult]) -> None:
    # 1. verify field pilot docs exist
    docs = [
        "FIELD_PILOT_REPORT_GUIDE.md",
        "FIELD_PILOT_DECISION_POLICY.md",
        "HALL_PILOT_READINESS_CHECKLIST.md",
        "FIELD_VALIDATION_GUIDE.md",
        "VENUE_TEST_REPORT_TEMPLATE.md",
    ]
    missing = [d for d in docs if not (root / d).exists()]
    if missing:
        _record(steps, "field_pilot_docs", False, f"missing field pilot docs: {missing}")
        return
    _record(steps, "field_pilot_docs", True, "field pilot docs exist")

    # 2. check if field pilot report has forbidden artifact or missing privacy confirmation
    report_paths = [
        Path("reports/field/field_pilot_report.json"),
        Path("reports/field/field_pilot_report.md"),
    ]
    
    for rel_path in report_paths:
        p = root / rel_path
        if not p.exists():
            continue
            
        content = p.read_text(encoding="utf-8")
        try:
            content_lower = content.lower()
            
            # Clean allowed
            check_content = content_lower
            check_content = check_content.replace("no_identity_tracking_confirmed", "")
            check_content = check_content.replace("frame_width", "")
            check_content = check_content.replace("frame_height", "")
            check_content = check_content.replace("frame width", "")
            check_content = check_content.replace("frame height", "")
            check_content = check_content.replace("frame resolution", "")
            check_content = check_content.replace("frame dimension", "")
            check_content = check_content.replace("frame size", "")
            check_content = check_content.replace("frame rate", "")
            check_content = check_content.replace("frames", "")

            forbidden = ["base64", "token", "session_id", "ip_address", "image_path", "video_path", "face", "identity", "frame"]
            found = [w for w in forbidden if w in check_content]
            if found:
                _record(steps, f"field_report_forbidden_{rel_path.suffix}", False, f"{rel_path} contains forbidden field: {found}")
                return
                
            if "privacy_confirmed" not in content_lower:
                _record(steps, f"field_report_privacy_{rel_path.suffix}", False, f"{rel_path} lacks privacy confirmation")
                return
                
            _record(steps, f"field_report_safe_{rel_path.suffix}", True, f"{rel_path} passed privacy and security audit")
        except Exception as exc:
            _record(steps, "field_report_audit_failed", False, f"failed to audit {rel_path}: {exc}")
            return


def _iter_repo_files(root: Path):
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        yield path


def _record(steps: list[StepResult], name: str, passed: bool, message: str) -> bool:
    steps.append(StepResult(name=name, passed=passed, message=message))
    return passed


def print_result(result: FinalProjectAuditResult) -> None:
    for step in result.steps:
        prefix = "[PASS]" if step.passed else "[FAIL]"
        print(f"{prefix} {step.message}")
    print("FINAL PROJECT AUDIT PASS" if result.passed else "FINAL PROJECT AUDIT FAIL")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run final project privacy/artifact audit.")
    parser.add_argument("--project-root", default=".")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = run_final_project_audit(Path(args.project_root))
    print_result(result)
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
