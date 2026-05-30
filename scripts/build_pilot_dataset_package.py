#!/usr/bin/env python3.11
"""
RaiseTrack AI - Evre 7F: Pilot Dataset Package Builder
======================================================

Intake/privacy/annotation/prepare/split/validate/stats/manifest/readiness
zincirini tek komutla orkestre eder. YOLO train calistirmaz, ultralytics
import etmez, model indirmez, inference yapmaz.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

_SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _SCRIPTS_DIR.parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import check_pilot_readiness as pilot_readiness  # noqa: E402
import check_privacy_review as privacy_gate  # noqa: E402
import dataset_stats  # noqa: E402
import generate_dataset_manifest  # noqa: E402
import prepare_dataset  # noqa: E402
import split_dataset  # noqa: E402
import validate_annotations  # noqa: E402
import validate_intake_manifest  # noqa: E402
import validate_yolo_dataset  # noqa: E402


PackageStatus = Literal[
    "PACKAGE_READY",
    "NOT_READY_INTAKE_MANIFEST",
    "NOT_READY_PRIVACY_REVIEW",
    "NOT_READY_ANNOTATIONS",
    "NOT_READY_DATASET_VALIDATION",
    "NOT_READY_TRAINING_READINESS",
    "PACKAGE_POLICY_VIOLATION",
    "PACKAGE_DRY_RUN_READY",
]
StepStatus = Literal["PASS", "WARN", "FAIL", "SKIP"]
FORBIDDEN_ARTIFACT_EXTENSIONS: frozenset[str] = frozenset(
    {".pt", ".onnx", ".engine", ".tflite", ".mp4", ".mov", ".avi", ".mkv"}
)


@dataclass
class PackageStep:
    name: str
    status: StepStatus
    message: str

    def as_dict(self) -> dict:
        return {"name": self.name, "status": self.status, "message": self.message}


@dataclass
class PackageContext:
    package_version: str
    source: Path
    output: Path
    dataset_config: Path
    training_config: Path
    intake_manifest: Path
    dataset_manifest: Path
    report_output: Path
    train: float
    val: float
    test: float
    privacy_required: bool
    allow_dummy: bool


@dataclass
class PackageBuildResult:
    status: PackageStatus
    report: dict
    steps: list[PackageStep] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        return 1 if self.status == "PACKAGE_POLICY_VIOLATION" else 0


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _resolve_path(value: str, *, base: Path = PROJECT_ROOT) -> Path:
    path = Path(value)
    return path if path.is_absolute() else (base / path).resolve()


def load_package_config(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError("Package config root must be a JSON object.")
    return payload


def context_from_config(
    config: dict,
    *,
    source_override: str | None = None,
    output_override: str | None = None,
    report_output_override: str | None = None,
    allow_dummy_override: bool = False,
) -> PackageContext:
    return PackageContext(
        package_version=str(config.get("package_version", "pilot-package-v0.1")),
        source=_resolve_path(source_override or str(config["source"])),
        output=_resolve_path(output_override or str(config["output"])),
        dataset_config=_resolve_path(str(config["dataset_config"])),
        training_config=_resolve_path(str(config["training_config"])),
        intake_manifest=_resolve_path(str(config["intake_manifest"])),
        dataset_manifest=_resolve_path(str(config["dataset_manifest"])),
        report_output=_resolve_path(report_output_override or str(config["report_output"])),
        train=float(config.get("train", 0.7)),
        val=float(config.get("val", 0.2)),
        test=float(config.get("test", 0.1)),
        privacy_required=bool(config.get("privacy_required", True)),
        allow_dummy=bool(config.get("allow_dummy", False)) or allow_dummy_override,
    )


def looks_like_dummy_source(path: Path) -> bool:
    dummy_tokens = {"dummy", "synthetic", "fixture", "sample", "samples"}
    return any(any(token in part.lower() for token in dummy_tokens) for part in path.parts)


def scan_for_forbidden_artifacts(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return [
        path
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.suffix.lower() in FORBIDDEN_ARTIFACT_EXTENSIONS
    ]


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


def _base_report(ctx: PackageContext, status: PackageStatus, steps: list[PackageStep]) -> dict:
    return {
        "package_version": ctx.package_version,
        "created_at": utc_now_iso(),
        "source": str(ctx.source),
        "output": str(ctx.output),
        "status": status,
        "steps": [step.as_dict() for step in steps],
        "counts": {"images": 0, "labels": 0, "bboxes": 0},
        "privacy": {
            "intake_manifest": str(ctx.intake_manifest),
            "dataset_manifest": str(ctx.dataset_manifest),
            "privacy_reviewed": False,
            "consent_confirmed": False,
            "allowed_use": None,
        },
        "warnings": [],
        "forbidden_artifacts": [],
        "notes": ["TRAINING NOT EXECUTED", "metadata_only_report"],
    }


def _finish(
    ctx: PackageContext,
    status: PackageStatus,
    steps: list[PackageStep],
    *,
    stats: dict | None = None,
    intake_manifest: dict | None = None,
    warnings: list[str] | None = None,
    forbidden_artifacts: list[Path] | None = None,
    apply: bool = False,
) -> PackageBuildResult:
    report = _base_report(ctx, status, steps)
    if stats:
        totals = stats.get("totals", {})
        report["counts"] = {
            "images": int(totals.get("images", 0)),
            "labels": int(totals.get("labels", 0)),
            "bboxes": int(totals.get("bboxes", 0)),
        }
    if intake_manifest:
        report["privacy"].update(
            {
                "privacy_reviewed": bool(intake_manifest.get("privacy_reviewed", False)),
                "consent_confirmed": bool(intake_manifest.get("consent_confirmed", False)),
                "allowed_use": intake_manifest.get("allowed_use"),
            }
        )
    if warnings:
        report["warnings"].extend(warnings)
    if forbidden_artifacts:
        report["forbidden_artifacts"] = [_rel(path) for path in forbidden_artifacts]

    if apply:
        ctx.report_output.parent.mkdir(parents=True, exist_ok=True)
        ctx.report_output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return PackageBuildResult(status=status, report=report, steps=steps)


def _reset_output_dataset_dirs(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    for child_name in ("images", "labels", "_prepared"):
        child = output / child_name
        if child.exists():
            shutil.rmtree(child)


def build_pilot_dataset_package(ctx: PackageContext, *, apply: bool) -> PackageBuildResult:
    steps: list[PackageStep] = []
    warnings: list[str] = []
    intake_payload: dict | None = None

    if not ctx.source.exists():
        steps.append(PackageStep("source", "FAIL", f"Source not found: {ctx.source}"))
        return _finish(ctx, "NOT_READY_ANNOTATIONS", steps, apply=apply)
    steps.append(PackageStep("source", "PASS", f"Source exists: {ctx.source}"))

    forbidden = scan_for_forbidden_artifacts(ctx.source)
    if forbidden:
        steps.append(PackageStep("forbidden_artifacts", "FAIL", f"{len(forbidden)} forbidden artifact(s) found."))
        return _finish(
            ctx,
            "PACKAGE_POLICY_VIOLATION",
            steps,
            warnings=warnings,
            forbidden_artifacts=forbidden,
            apply=apply,
        )
    steps.append(PackageStep("forbidden_artifacts", "PASS", "No forbidden model/video artifacts found in source."))

    if looks_like_dummy_source(ctx.source) and not ctx.allow_dummy:
        steps.append(PackageStep("dummy_policy", "FAIL", "Dummy-like source requires allow_dummy=true."))
        return _finish(ctx, "PACKAGE_POLICY_VIOLATION", steps, apply=apply)
    dummy_message = "Dummy source allowed." if looks_like_dummy_source(ctx.source) else "Source is not marked dummy."
    steps.append(PackageStep("dummy_policy", "PASS", dummy_message))

    if not ctx.intake_manifest.exists():
        steps.append(PackageStep("intake_manifest", "FAIL", f"Missing intake manifest: {ctx.intake_manifest}"))
        return _finish(ctx, "NOT_READY_INTAKE_MANIFEST", steps, apply=apply)

    intake_payload, intake_error = validate_intake_manifest.load_manifest(ctx.intake_manifest)
    if intake_error or intake_payload is None:
        steps.append(PackageStep("intake_manifest", "FAIL", intake_error or "Intake manifest could not be loaded."))
        return _finish(ctx, "NOT_READY_INTAKE_MANIFEST", steps, apply=apply)
    steps.append(PackageStep("intake_manifest", "PASS", "Intake manifest loaded."))

    intake_report = validate_intake_manifest.validate_intake_manifest(intake_payload)
    warnings.extend(intake_report.warnings)
    if intake_report.status == "FAIL":
        steps.append(PackageStep("validate_intake_manifest", "FAIL", "; ".join(intake_report.errors)))
        return _finish(
            ctx,
            "NOT_READY_INTAKE_MANIFEST",
            steps,
            intake_manifest=intake_payload,
            warnings=warnings,
            apply=apply,
        )
    if ctx.privacy_required and intake_report.status != "PASS":
        steps.append(PackageStep("validate_intake_manifest", "FAIL", intake_report.status))
        return _finish(
            ctx,
            "NOT_READY_PRIVACY_REVIEW",
            steps,
            intake_manifest=intake_payload,
            warnings=warnings,
            apply=apply,
        )
    steps.append(PackageStep("validate_intake_manifest", "PASS", intake_report.status))

    annotation_report = validate_annotations.validate_annotations(
        ctx.source / "images",
        ctx.source / "labels",
        ctx.dataset_config,
    )
    warnings.extend(annotation_report.warnings)
    if not annotation_report.passed or annotation_report.image_count <= 0 or annotation_report.bbox_count <= 0:
        steps.append(
            PackageStep(
                "validate_annotations",
                "FAIL",
                f"errors={len(annotation_report.errors)} images={annotation_report.image_count} bboxes={annotation_report.bbox_count}",
            )
        )
        return _finish(
            ctx,
            "NOT_READY_ANNOTATIONS",
            steps,
            intake_manifest=intake_payload,
            warnings=warnings,
            apply=apply,
        )
    steps.append(
        PackageStep(
            "validate_annotations",
            "PASS",
            f"images={annotation_report.image_count} labels={annotation_report.label_count} bboxes={annotation_report.bbox_count}",
        )
    )

    if not apply:
        split_dataset.validate_ratios(ctx.train, ctx.val, ctx.test)
        success, plan, missing = split_dataset.run_split(
            source=ctx.source,
            output=ctx.output,
            train_ratio=ctx.train,
            val_ratio=ctx.val,
            test_ratio=ctx.test,
            dry_run=True,
        )
        status: StepStatus = "PASS" if success and not missing and plan.total() > 0 else "WARN"
        steps.append(PackageStep("split_plan", status, f"planned_pairs={plan.total()} missing_labels={len(missing)}"))
        return _finish(
            ctx,
            "PACKAGE_DRY_RUN_READY",
            steps,
            intake_manifest=intake_payload,
            warnings=warnings,
            apply=False,
        )

    _reset_output_dataset_dirs(ctx.output)

    prepare_report = prepare_dataset.run_prepare(ctx.source, ctx.output, apply=True)
    if prepare_report.suspect_files:
        steps.append(PackageStep("prepare_dataset", "FAIL", "Suspect files detected during prepare."))
        return _finish(
            ctx,
            "PACKAGE_POLICY_VIOLATION",
            steps,
            intake_manifest=intake_payload,
            warnings=warnings,
            forbidden_artifacts=prepare_report.suspect_files,
            apply=apply,
        )
    steps.append(PackageStep("prepare_dataset", "PASS", f"copied_pairs={prepare_report.copied_pairs}"))

    success, plan, missing = split_dataset.run_split(
        source=ctx.source,
        output=ctx.output,
        train_ratio=ctx.train,
        val_ratio=ctx.val,
        test_ratio=ctx.test,
        dry_run=False,
    )
    if not success or missing or plan.total() <= 0:
        steps.append(PackageStep("split_dataset", "FAIL", f"pairs={plan.total()} missing_labels={len(missing)}"))
        return _finish(
            ctx,
            "NOT_READY_DATASET_VALIDATION",
            steps,
            intake_manifest=intake_payload,
            warnings=warnings,
            apply=apply,
        )
    steps.append(PackageStep("split_dataset", "PASS", f"pairs={plan.total()}"))

    yolo_report = validate_yolo_dataset.validate_yolo_dataset(ctx.output, ctx.dataset_config)
    if not yolo_report.passed:
        steps.append(PackageStep("validate_yolo_dataset", "FAIL", f"errors={len(yolo_report.errors)}"))
        return _finish(
            ctx,
            "NOT_READY_DATASET_VALIDATION",
            steps,
            intake_manifest=intake_payload,
            warnings=warnings,
            apply=apply,
        )
    steps.append(
        PackageStep(
            "validate_yolo_dataset",
            "PASS",
            f"images={yolo_report.image_count} labels={yolo_report.label_count} bboxes={yolo_report.bbox_count}",
        )
    )

    stats = dataset_stats.compute_stats(ctx.output, ctx.dataset_config)
    steps.append(PackageStep("dataset_stats", "PASS", f"bboxes={stats['totals'].get('bboxes', 0)}"))

    dataset_manifest_payload = generate_dataset_manifest.build_manifest(
        dataset_root=ctx.output,
        config_path=ctx.dataset_config,
        dataset_version=ctx.package_version,
        source_description="Pilot dataset package output",
        privacy_reviewed=bool(intake_payload.get("privacy_reviewed", False)),
        notes=["Generated by build_pilot_dataset_package.py", "TRAINING NOT EXECUTED"],
    )
    ctx.dataset_manifest.parent.mkdir(parents=True, exist_ok=True)
    ctx.dataset_manifest.write_text(
        json.dumps(dataset_manifest_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    steps.append(PackageStep("generate_dataset_manifest", "PASS", f"written={ctx.dataset_manifest}"))

    privacy_report = privacy_gate.check_privacy_review(intake_payload, dataset_manifest_payload)
    if privacy_report.status == "FAIL":
        steps.append(PackageStep("check_privacy_review", "FAIL", "; ".join(privacy_report.errors)))
        return _finish(
            ctx,
            "PACKAGE_POLICY_VIOLATION",
            steps,
            stats=stats,
            intake_manifest=intake_payload,
            warnings=[*warnings, *privacy_report.warnings],
            apply=apply,
        )
    if ctx.privacy_required and privacy_report.status != "READY":
        steps.append(PackageStep("check_privacy_review", "FAIL", privacy_report.status))
        return _finish(
            ctx,
            "NOT_READY_PRIVACY_REVIEW",
            steps,
            stats=stats,
            intake_manifest=intake_payload,
            warnings=[*warnings, *privacy_report.warnings],
            apply=apply,
        )
    steps.append(PackageStep("check_privacy_review", "PASS", privacy_report.status))

    readiness_report = pilot_readiness.check_pilot_readiness(
        dataset_root=ctx.output,
        dataset_config=ctx.dataset_config,
        training_config=ctx.training_config,
        manifest_path=ctx.dataset_manifest,
    )
    if readiness_report.status != "READY":
        steps.append(PackageStep("check_pilot_readiness", "FAIL", readiness_report.status))
        status = (
            "PACKAGE_POLICY_VIOLATION"
            if readiness_report.status == "POLICY_VIOLATION_FORBIDDEN_ARTIFACT"
            else "NOT_READY_TRAINING_READINESS"
        )
        return _finish(
            ctx,
            status,
            steps,
            stats=stats,
            intake_manifest=intake_payload,
            warnings=[*warnings, *readiness_report.warnings],
            apply=apply,
        )
    steps.append(PackageStep("check_pilot_readiness", "PASS", "READY"))

    return _finish(
        ctx,
        "PACKAGE_READY",
        steps,
        stats=stats,
        intake_manifest=intake_payload,
        warnings=warnings,
        apply=apply,
    )


def print_result(result: PackageBuildResult) -> None:
    print("RaiseTrack AI - Pilot Dataset Package Builder")
    print("=" * 54)
    print("TRAINING NOT EXECUTED")
    print(json.dumps(result.report, ensure_ascii=False, indent=2))
    print(f"PILOT DATASET PACKAGE: {result.status}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build a metadata-only pilot dataset package.")
    parser.add_argument("--config", required=True, help="Package config JSON path")
    parser.add_argument("--source", default=None, help="Override source path")
    parser.add_argument("--output", default=None, help="Override output path")
    parser.add_argument("--report-output", default=None, help="Override package report output path")
    parser.add_argument("--allow-dummy", action="store_true", help="Allow dummy/synthetic source paths")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        config = load_package_config(Path(args.config).resolve())
        ctx = context_from_config(
            config,
            source_override=args.source,
            output_override=args.output,
            report_output_override=args.report_output,
            allow_dummy_override=bool(args.allow_dummy),
        )
        result = build_pilot_dataset_package(ctx, apply=bool(args.apply))
    except Exception as exc:  # Controlled CLI boundary; helpers are unit-tested separately.
        fallback_steps = [PackageStep("package_config", "FAIL", str(exc))]
        ctx = PackageContext(
            package_version="pilot-package-v0.1",
            source=Path("."),
            output=Path("."),
            dataset_config=Path("."),
            training_config=Path("."),
            intake_manifest=Path("."),
            dataset_manifest=Path("."),
            report_output=Path("."),
            train=0.7,
            val=0.2,
            test=0.1,
            privacy_required=True,
            allow_dummy=False,
        )
        result = _finish(ctx, "PACKAGE_POLICY_VIOLATION", fallback_steps)
    print_result(result)
    return result.exit_code


if __name__ == "__main__":
    sys.exit(main())
