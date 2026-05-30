#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7D.0: YOLO Training Plan Printer
======================================================

Training config scaffold'u okur ve egitim plani basar.
YOLO train calistirmaz, ultralytics import etmez, model indirmez.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any


class TrainingConfigError(RuntimeError):
    """Controlled config parsing failure."""


def _parse_scalar(value: str) -> Any:
    value = value.strip()
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False
    try:
        return int(value)
    except ValueError:
        return value


def load_simple_yaml(path: Path) -> dict[str, Any]:
    """
    Parse the small YAML subset used by configs/training.example.yaml.

    Supported:
    - top-level key: value
    - top-level key with list children
    - top-level key with nested key: value children
    """
    if not path.exists():
        raise TrainingConfigError(f"Training config not found: {path}")

    result: dict[str, Any] = {}
    current_key: str | None = None
    current_mode: str | None = None

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line_without_comment = raw_line.split("#", 1)[0].rstrip()
        if not line_without_comment.strip():
            continue

        indent = len(line_without_comment) - len(line_without_comment.lstrip(" "))
        stripped = line_without_comment.strip()

        if indent == 0:
            if ":" not in stripped:
                raise TrainingConfigError(f"Invalid YAML line: {raw_line}")
            key, value = stripped.split(":", 1)
            key = key.strip()
            value = value.strip()
            if value:
                result[key] = _parse_scalar(value)
                current_key = None
                current_mode = None
            else:
                result[key] = []
                current_key = key
                current_mode = None
            continue

        if current_key is None:
            raise TrainingConfigError(f"Unexpected indented line: {raw_line}")

        if stripped.startswith("- "):
            if current_mode is None:
                current_mode = "list"
                result[current_key] = []
            if current_mode != "list":
                raise TrainingConfigError(f"Mixed nested YAML modes under {current_key}")
            result[current_key].append(_parse_scalar(stripped[2:]))
            continue

        if ":" in stripped:
            if current_mode is None:
                current_mode = "dict"
                result[current_key] = {}
            if current_mode != "dict":
                raise TrainingConfigError(f"Mixed nested YAML modes under {current_key}")
            nested_key, nested_value = stripped.split(":", 1)
            result[current_key][nested_key.strip()] = _parse_scalar(nested_value.strip())
            continue

        raise TrainingConfigError(f"Unsupported YAML line: {raw_line}")

    return result


def build_training_plan(config: dict[str, Any]) -> dict[str, Any]:
    required = [
        "project_name",
        "dataset_config",
        "candidate_models",
        "default_model",
        "epochs",
        "imgsz",
        "batch",
        "device",
        "output_dir",
        "metrics",
        "privacy",
    ]
    missing = [key for key in required if key not in config]
    if missing:
        raise TrainingConfigError(f"Missing training config keys: {', '.join(missing)}")

    return {
        "project_name": config["project_name"],
        "dataset_config": config["dataset_config"],
        "candidate_models": config["candidate_models"],
        "default_model": config["default_model"],
        "epochs": config["epochs"],
        "imgsz": config["imgsz"],
        "batch": config["batch"],
        "device": config["device"],
        "output_dir": config["output_dir"],
        "experiment_name": config.get("experiment_name", ""),
        "metrics": config["metrics"],
        "privacy": config["privacy"],
    }


def print_plan(plan: dict[str, Any]) -> None:
    print("RaiseTrack AI – YOLO Training Plan")
    print("=" * 44)
    print("TRAINING NOT EXECUTED")
    print()
    print(f"Project       : {plan['project_name']}")
    print(f"Dataset config: {plan['dataset_config']}")
    print(f"Default model : {plan['default_model']}")
    print(f"Candidates    : {', '.join(plan['candidate_models'])}")
    print(f"Epochs        : {plan['epochs']}")
    print(f"Image size    : {plan['imgsz']}")
    print(f"Batch         : {plan['batch']}")
    print(f"Device        : {plan['device']}")
    print(f"Output dir    : {plan['output_dir']}")
    print(f"Experiment    : {plan['experiment_name']}")
    print(f"Metrics       : {', '.join(plan['metrics'])}")
    print()
    print("Privacy flags:")
    for key, value in plan["privacy"].items():
        print(f"  - {key}: {value}")
    print()
    print("YOLO TRAINING PLAN READY")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Print a YOLO training plan without executing training.",
    )
    parser.add_argument("--config", required=True, help="Training config path")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        config = load_simple_yaml(Path(args.config).resolve())
        plan = build_training_plan(config)
    except TrainingConfigError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    print_plan(plan)
    return 0


if __name__ == "__main__":
    sys.exit(main())
