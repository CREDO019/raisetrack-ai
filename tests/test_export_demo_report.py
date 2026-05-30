from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest


_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import export_demo_report as edr  # noqa: E402


def test_json_export_writes_file_and_creates_directory(tmp_path: Path, monkeypatch) -> None:
    payload = {"generated_at": "2026-05-30T00:00:00+00:00", "privacy_mode": "metadata_only_no_frame_storage"}

    def _fake_request(base_url: str, path: str, accept: str):
        _ = base_url
        _ = accept
        assert path == "/demo/report"
        return 200, json.dumps(payload)

    monkeypatch.setattr(edr, "_request", _fake_request)
    output = tmp_path / "reports" / "demo" / "demo_report.json"

    content = edr.export_demo_report(
        base_url="http://127.0.0.1:8000",
        output_path=output,
        fmt="json",
    )

    assert output.exists()
    assert json.loads(output.read_text(encoding="utf-8"))["generated_at"] == payload["generated_at"]
    assert "generated_at" in content


def test_markdown_export_writes_file(tmp_path: Path, monkeypatch) -> None:
    markdown = "# Demo\n\n## Privacy Summary\n- metadata-only\n"

    def _fake_request(base_url: str, path: str, accept: str):
        _ = base_url
        _ = accept
        assert path == "/demo/report/markdown"
        return 200, markdown

    monkeypatch.setattr(edr, "_request", _fake_request)
    output = tmp_path / "demo_report.md"
    content = edr.export_demo_report(
        base_url="http://127.0.0.1:8000",
        output_path=output,
        fmt="markdown",
    )

    assert output.exists()
    assert output.read_text(encoding="utf-8") == markdown
    assert "Privacy Summary" in content


def test_forbidden_json_content_detection(monkeypatch) -> None:
    payload = {"generated_at": "2026-05-30T00:00:00+00:00", "token": "secret"}

    def _fake_request(base_url: str, path: str, accept: str):
        _ = base_url
        _ = path
        _ = accept
        return 200, json.dumps(payload)

    monkeypatch.setattr(edr, "_request", _fake_request)
    with pytest.raises(RuntimeError):
        edr.export_demo_report(
            base_url="http://127.0.0.1:8000",
            output_path=Path("/tmp/unused.json"),
            fmt="json",
        )


def test_markdown_requires_privacy_summary(monkeypatch) -> None:
    def _fake_request(base_url: str, path: str, accept: str):
        _ = base_url
        _ = path
        _ = accept
        return 200, "# Demo\nNo privacy block\n"

    monkeypatch.setattr(edr, "_request", _fake_request)
    with pytest.raises(RuntimeError):
        edr.export_demo_report(
            base_url="http://127.0.0.1:8000",
            output_path=Path("/tmp/unused.md"),
            fmt="markdown",
        )
