from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import start_live_demo  # noqa: E402


def _project_root(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    (root / "app").mkdir(parents=True)
    (root / "app" / "main.py").write_text("# test app\n", encoding="utf-8")
    return root


def _parse(argv: list[str]) -> Any:
    return start_live_demo.build_parser().parse_args(argv)


def test_dry_run_does_not_write_zone_file(tmp_path: Path, capsys) -> None:
    root = _project_root(tmp_path)
    zone_path = root / "app" / "data" / "zones.live_test.example.json"

    exit_code = start_live_demo.run_start_live_demo(
        _parse(["--create-zone", "--zone-path", str(zone_path), "--dry-run"]),
        project_root=root,
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "LIVE DEMO READY" in output
    assert "Dry-run" in output
    assert not zone_path.exists()


def test_project_root_check_failure(tmp_path: Path, capsys) -> None:
    root = tmp_path / "not_project"
    root.mkdir()

    exit_code = start_live_demo.run_start_live_demo(
        _parse(["--create-zone", "--dry-run"]),
        project_root=root,
    )

    output = capsys.readouterr().out
    assert exit_code == 1
    assert "app/main.py bulunamadı" in output


def test_missing_model_path_prints_turkish_warning(tmp_path: Path, capsys) -> None:
    root = _project_root(tmp_path)
    zone_path = root / "app" / "data" / "zones.live_test.example.json"
    zone_path.parent.mkdir(parents=True)
    zone_path.write_text("{}", encoding="utf-8")

    exit_code = start_live_demo.run_start_live_demo(
        _parse(["--zone-path", str(zone_path), "--model-path", "missing.task", "--dry-run"]),
        project_root=root,
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "MediaPipe HandLandmarker model dosyası bulunamadı" in output


def test_print_command_contains_env_vars(tmp_path: Path, capsys) -> None:
    root = _project_root(tmp_path)
    zone_path = root / "app" / "data" / "zones.live_test.example.json"
    model_path = root / "models" / "mediapipe" / "hand_landmarker.task"
    zone_path.parent.mkdir(parents=True)
    model_path.parent.mkdir(parents=True)
    zone_path.write_text("{}", encoding="utf-8")
    model_path.write_text("model", encoding="utf-8")

    exit_code = start_live_demo.run_start_live_demo(
        _parse(
            [
                "--zone-path",
                str(zone_path),
                "--model-path",
                str(model_path),
                "--print-command",
                "--dry-run",
            ]
        ),
        project_root=root,
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "RAISETRACK_ZONES_PATH=" in output
    assert "RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH=" in output
    assert "python3.11 -m uvicorn app.main:app" in output


def test_create_zone_option_writes_live_zone(tmp_path: Path, capsys) -> None:
    root = _project_root(tmp_path)
    zone_path = root / "app" / "data" / "zones.live_test.example.json"

    exit_code = start_live_demo.run_start_live_demo(
        _parse(["--create-zone", "--zone-path", str(zone_path)]),
        project_root=root,
    )

    output = capsys.readouterr().out
    data = json.loads(zone_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert "Live zone dosyası oluşturuldu" in output
    assert data["zones"][0]["zone_id"] == "live-test-zone"
    assert data["zones"][0]["polygon"] == [[550, 120], [1780, 120], [1780, 820], [550, 820]]


def test_run_server_uses_mock_runner(tmp_path: Path, capsys) -> None:
    root = _project_root(tmp_path)
    zone_path = root / "app" / "data" / "zones.live_test.example.json"
    model_path = root / "models" / "mediapipe" / "hand_landmarker.task"
    zone_path.parent.mkdir(parents=True)
    model_path.parent.mkdir(parents=True)
    zone_path.write_text("{}", encoding="utf-8")
    model_path.write_text("model", encoding="utf-8")
    calls: list[dict[str, Any]] = []

    def runner(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess:
        calls.append({"command": command, **kwargs})
        return subprocess.CompletedProcess(command, 0)

    exit_code = start_live_demo.run_start_live_demo(
        _parse(
            [
                "--zone-path",
                str(zone_path),
                "--model-path",
                str(model_path),
                "--run-server",
                "--no-reload",
            ]
        ),
        project_root=root,
        runner=runner,
    )

    capsys.readouterr()
    assert exit_code == 0
    assert calls
    assert calls[0]["command"] == ["python3.11", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]
    assert calls[0]["env"]["RAISETRACK_ZONES_PATH"] == str(zone_path)
    assert calls[0]["env"]["RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH"] == str(model_path)


def test_output_has_no_embedded_media_payloads(tmp_path: Path, capsys) -> None:
    root = _project_root(tmp_path)

    exit_code = start_live_demo.run_start_live_demo(
        _parse(["--create-zone", "--dry-run"]),
        project_root=root,
    )

    output = capsys.readouterr().out.lower()
    assert exit_code == 0
    assert "data:image" not in output
    assert "data:video" not in output
    assert "base64," not in output
    assert "<video" not in output
