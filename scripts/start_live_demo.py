#!/usr/bin/env python3.11
"""Türkçe, metadata-only canlı demo başlatıcı."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Callable

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from create_live_test_zone import LiveZoneConfig, write_live_test_zone  # noqa: E402


PRIVACY_MODE = "metadata_only_no_frame_storage"
DEFAULT_ZONE_WIDTH = 1920
DEFAULT_ZONE_HEIGHT = 1080


@dataclass(frozen=True)
class LiveDemoConfig:
    host: str
    port: int
    source: int | str
    zone_path: Path
    model_path: Path
    create_zone: bool
    dry_run: bool
    print_command: bool
    run_server: bool
    reload: bool
    python: str
    project_root: Path


@dataclass
class LiveDemoPlan:
    config: LiveDemoConfig
    command: list[str]
    env: dict[str, str]
    messages: list[tuple[str, str]] = field(default_factory=list)

    @property
    def dashboard_url(self) -> str:
        return f"http://{self.config.host}:{self.config.port}/dashboard/"

    @property
    def ready(self) -> bool:
        return not any(level == "FAIL" for level, _ in self.messages)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RaiseTrack AI canlı demo başlatıcı.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--source", default="0")
    parser.add_argument("--zone-path", default="app/data/zones.live_test.example.json")
    parser.add_argument("--model-path", default="models/mediapipe/hand_landmarker.task")
    parser.add_argument("--create-zone", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--print-command", action="store_true")
    parser.add_argument("--run-server", action="store_true")
    parser.add_argument("--no-reload", action="store_true")
    parser.add_argument("--python", default="python3.11")
    return parser


def parse_source(value: str) -> int | str:
    text = str(value).strip()
    if text.lstrip("-").isdigit():
        return int(text)
    return text


def build_config(args: argparse.Namespace, *, project_root: Path | None = None) -> LiveDemoConfig:
    root = (project_root or Path.cwd()).resolve()
    return LiveDemoConfig(
        host=str(args.host),
        port=int(args.port),
        source=parse_source(args.source),
        zone_path=_resolve_under_root(root, args.zone_path),
        model_path=_resolve_under_root(root, args.model_path),
        create_zone=bool(args.create_zone),
        dry_run=bool(args.dry_run),
        print_command=bool(args.print_command),
        run_server=bool(args.run_server),
        reload=not bool(args.no_reload),
        python=str(args.python),
        project_root=root,
    )


def create_plan(config: LiveDemoConfig) -> LiveDemoPlan:
    env = {
        "RAISETRACK_ZONES_PATH": str(config.zone_path),
        "RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH": str(config.model_path),
        "RAISETRACK_CAMERA_SOURCE": str(config.source),
    }
    command = [
        config.python,
        "-m",
        "uvicorn",
        "app.main:app",
    ]
    if config.reload:
        command.append("--reload")
    command.extend(["--host", config.host, "--port", str(config.port)])

    plan = LiveDemoPlan(config=config, command=command, env=env)
    _validate_plan(plan)
    return plan


def run_start_live_demo(
    args: argparse.Namespace,
    *,
    project_root: Path | None = None,
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> int:
    plan = create_plan(build_config(args, project_root=project_root))
    print_plan(plan)

    if not plan.ready:
        return 1

    if plan.config.create_zone and plan.config.dry_run:
        print("[BİLGİ] Dry-run: live zone dosyası yazılmadı.")
    elif plan.config.create_zone:
        write_live_test_zone(
            LiveZoneConfig(
                output=plan.config.zone_path,
                width=DEFAULT_ZONE_WIDTH,
                height=DEFAULT_ZONE_HEIGHT,
                zone_id="live-test-zone",
                label="Live Test Zone",
                left=550,
                top=120,
                right=1780,
                bottom=820,
            )
        )
        print(f"[OK] Live zone dosyası oluşturuldu: {plan.config.zone_path}")

    if plan.config.print_command:
        print("Çalıştırılacak komut:")
        print(format_command(plan))

    if plan.config.dry_run:
        print("LIVE DEMO READY")
        return 0

    if plan.config.run_server:
        print(f"Dashboard: {plan.dashboard_url}")
        print("Sunucu başlatılıyor. Kapatmak için Ctrl+C kullanın.")
        env = os.environ.copy()
        env.update(plan.env)
        completed = runner(plan.command, cwd=plan.config.project_root, env=env)
        return int(getattr(completed, "returncode", 0) or 0)

    print("LIVE DEMO READY")
    return 0


def _validate_plan(plan: LiveDemoPlan) -> None:
    root = plan.config.project_root
    if (root / "app" / "main.py").exists():
        plan.messages.append(("OK", "Proje kökü doğrulandı"))
    else:
        plan.messages.append(("FAIL", "Proje kökü doğrulanamadı: app/main.py bulunamadı"))

    if plan.config.create_zone:
        message = "Live zone dosyası oluşturulacak" if not plan.config.dry_run else "Live zone dosyası oluşturulabilir"
        plan.messages.append(("OK", message))
    elif plan.config.zone_path.exists():
        plan.messages.append(("OK", "Live zone dosyası hazır"))
    else:
        plan.messages.append(("FAIL", f"Live zone dosyası bulunamadı: {plan.config.zone_path}"))

    if plan.config.model_path.exists():
        plan.messages.append(("OK", "MediaPipe model dosyası bulundu"))
    else:
        plan.messages.append(
            (
                "UYARI",
                "MediaPipe HandLandmarker model dosyası bulunamadı. El algılama çalışmayabilir.",
            )
        )

    plan.messages.append(("OK", f"Gizlilik modu: {PRIVACY_MODE}"))


def print_plan(plan: LiveDemoPlan) -> None:
    print("RaiseTrack AI - Canlı Demo Başlatıcı")
    for level, message in plan.messages:
        print(f"[{level}] {message}")
    print(f"Dashboard: {plan.dashboard_url}")
    print(f"Kamera kaynağı: source={plan.config.source}")
    print("Öneri: iPhone Continuity Camera kullanıyorsanız source diagnostics ile doğrulayın.")


def format_command(plan: LiveDemoPlan) -> str:
    env_parts = [f"{key}={shlex.quote(value)}" for key, value in plan.env.items()]
    command_parts = [shlex.quote(part) for part in plan.command]
    return " ".join(env_parts + command_parts)


def _resolve_under_root(root: Path, value: str | Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = root / path
    return path.resolve()


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return run_start_live_demo(args)


if __name__ == "__main__":
    sys.exit(main())
