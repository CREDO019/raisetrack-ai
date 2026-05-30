#!/usr/bin/env python3.11
"""Validate release-candidate package completeness and privacy safety."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
import sys


REQUIRED_FILES = (
    "VERSION",
    "RELEASE_MANIFEST.json",
    "package_manifest.json",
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
)

FORBIDDEN_VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv"}
FORBIDDEN_MODEL_EXTS = {".pt", ".onnx", ".engine", ".tflite"}
FORBIDDEN_IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
ALLOWED_IMAGE_PREFIXES = ("docs/",)
FORBIDDEN_DIRS = {"runs", "wandb", "mlruns"}
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache"}


@dataclass(frozen=True)
class StepResult:
    name: str
    passed: bool
    message: str


@dataclass(frozen=True)
class CheckReleaseCandidateResult:
    passed: bool
    steps: list[StepResult]


def run_release_candidate_check(path: Path) -> CheckReleaseCandidateResult:
    root = path.resolve()
    steps: list[StepResult] = []

    if not root.exists() or not root.is_dir():
        _record(steps, "candidate_path", False, f"candidate path invalid: {root}")
        return CheckReleaseCandidateResult(False, steps)

    _check_required_files(root, steps)
    _check_manifests_parse(root, steps)
    _check_forbidden_dirs(root, steps)
    _check_forbidden_artifacts(root, steps)
    _check_privacy_docs(root, steps)

    return CheckReleaseCandidateResult(passed=all(step.passed for step in steps), steps=steps)


def _check_required_files(root: Path, steps: list[StepResult]) -> None:
    missing = [rel for rel in REQUIRED_FILES if not (root / rel).exists()]
    if missing:
        _record(steps, "required_files", False, f"missing required files: {missing}")
        return
    _record(steps, "required_files", True, "required release files exist")


def _check_manifests_parse(root: Path, steps: list[StepResult]) -> None:
    for name in ("RELEASE_MANIFEST.json", "package_manifest.json"):
        try:
            content = (root / name).read_text(encoding="utf-8")
            data = json.loads(content)
            
            # Check v1.0.0-rc2 compliance
            if name == "RELEASE_MANIFEST.json":
                version = data.get("version", "")
                if version != "v1.0.0-rc2":
                    _record(steps, f"manifest_{name}_version", False, f"Expected version v1.0.0-rc2, got {version}")
                else:
                    _record(steps, f"manifest_{name}_version", True, "RELEASE_MANIFEST.json version is v1.0.0-rc2")

                features = data.get("features", {})
                new_features = ["web_preview_overlay", "dashboard_auth", "control_endpoint_protection", "operator_roles_lite"]
                missing_features = [f for f in new_features if f not in features]
                if missing_features:
                    _record(steps, f"manifest_{name}_features", False, f"Missing rc2 features in manifest: {missing_features}")
                else:
                    _record(steps, f"manifest_{name}_features", True, "All rc2 features present in manifest")

        except (OSError, json.JSONDecodeError) as exc:
            _record(steps, f"manifest_{name}", False, f"{name} parse error: {exc}")
            continue
        _record(steps, f"manifest_{name}", True, f"{name} parse ok")


def _check_forbidden_dirs(root: Path, steps: list[StepResult]) -> None:
    found = [name for name in FORBIDDEN_DIRS if (root / name).exists()]
    if found:
        _record(steps, "forbidden_dirs", False, f"forbidden directories found: {found}")
        return
    _record(steps, "forbidden_dirs", True, "forbidden directories not found")


def _check_forbidden_artifacts(root: Path, steps: list[StepResult]) -> None:
    violations: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue

        rel = path.relative_to(root).as_posix()
        suffix = path.suffix.lower()

        if suffix in FORBIDDEN_VIDEO_EXTS or suffix in FORBIDDEN_MODEL_EXTS:
            violations.append(rel)
            continue

        if suffix in FORBIDDEN_IMAGE_EXTS and not rel.startswith(ALLOWED_IMAGE_PREFIXES):
            violations.append(rel)

    if violations:
        _record(steps, "forbidden_artifacts", False, f"forbidden artifacts found: {violations[:10]}")
        return
    _record(steps, "forbidden_artifacts", True, "forbidden artifacts not found")


def _check_privacy_docs(root: Path, steps: list[StepResult]) -> None:
    privacy_text = (root / "PRIVACY_CHECKLIST.md").read_text(encoding="utf-8").lower() if (root / "PRIVACY_CHECKLIST.md").exists() else ""
    presentation_text = (root / "PRESENTATION_SCRIPT.md").read_text(encoding="utf-8").lower() if (root / "PRESENTATION_SCRIPT.md").exists() else ""
    commands_text = (root / "FINAL_TEST_COMMANDS.md").read_text(encoding="utf-8").lower() if (root / "FINAL_TEST_COMMANDS.md").exists() else ""

    _record(steps, "privacy_checklist", "yüz tanıma" in privacy_text or "face" in privacy_text, "privacy checklist present")
    _record(steps, "presentation_script", "demo" in presentation_text and "gizlilik" in presentation_text, "presentation script present")
    _record(steps, "final_commands", "pytest" in commands_text and "final_project_audit" in commands_text, "final commands present")
    _record(steps, "auth_documentation", "dashboard auth" in privacy_text or "dashboard auth" in commands_text or "control endpoint" in privacy_text, "dashboard auth and control endpoint protection are documented")


def _record(steps: list[StepResult], name: str, passed: bool, message: str) -> bool:
    steps.append(StepResult(name=name, passed=passed, message=message))
    return passed


def print_result(result: CheckReleaseCandidateResult) -> None:
    for step in result.steps:
        prefix = "[PASS]" if step.passed else "[FAIL]"
        print(f"{prefix} {step.message}")
    print("RELEASE CANDIDATE CHECK PASS" if result.passed else "RELEASE CANDIDATE CHECK FAIL")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check release-candidate package.")
    parser.add_argument("--path", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = run_release_candidate_check(Path(args.path))
    print_result(result)
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
