#!/usr/bin/env python3.11
"""Export demo report JSON or Markdown from backend endpoints."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


FORBIDDEN_KEY_NAMES = {"frame", "image", "video", "base64", "token", "session_id", "client_host"}
FORBIDDEN_TEXT_PATTERNS = (
    re.compile(r"data:image", re.IGNORECASE),
    re.compile(r"data:video", re.IGNORECASE),
    re.compile(r"base64,[a-z0-9+/=]{20,}", re.IGNORECASE),
    re.compile(r'"session_id"\s*:', re.IGNORECASE),
    re.compile(r'"token"\s*:', re.IGNORECASE),
    re.compile(r'"client_host"\s*:', re.IGNORECASE),
)


def _request(base_url: str, path: str, accept: str) -> tuple[int, str]:
    url = f"{base_url.rstrip('/')}{path}"
    request = urllib.request.Request(url, method="GET", headers={"Accept": accept})
    try:
        with urllib.request.urlopen(request, timeout=10.0) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")
    except (urllib.error.URLError, OSError) as exc:
        raise ConnectionError(f"Backend unavailable at {url}: {exc}") from exc


def _scan_for_forbidden_json(value: Any) -> list[str]:
    issues: list[str] = []
    if isinstance(value, dict):
        for key, nested in value.items():
            normalized_key = str(key).strip().lower()
            if normalized_key in FORBIDDEN_KEY_NAMES:
                issues.append(f"forbidden key: {key}")
            issues.extend(_scan_for_forbidden_json(nested))
        return issues
    if isinstance(value, list):
        for item in value:
            issues.extend(_scan_for_forbidden_json(item))
        return issues
    if isinstance(value, str):
        for pattern in FORBIDDEN_TEXT_PATTERNS:
            if pattern.search(value):
                issues.append(f"forbidden value pattern: {pattern.pattern}")
    return issues


def _scan_for_forbidden_text(text: str) -> list[str]:
    issues: list[str] = []
    for pattern in FORBIDDEN_TEXT_PATTERNS:
        if pattern.search(text):
            issues.append(f"forbidden text pattern: {pattern.pattern}")
    return issues


def export_demo_report(
    *,
    base_url: str,
    output_path: Path,
    fmt: str,
) -> str:
    if fmt == "json":
        status, raw = _request(base_url, "/demo/report", "application/json")
        if status != 200:
            raise RuntimeError(f"/demo/report returned HTTP {status}")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"demo report is not valid json: {exc}") from exc
        issues = _scan_for_forbidden_json(payload)
        if issues:
            raise RuntimeError(f"forbidden report content detected: {issues}")
        content = json.dumps(payload, indent=2, sort_keys=True)
    else:
        status, raw = _request(base_url, "/demo/report/markdown", "text/markdown")
        if status != 200:
            raise RuntimeError(f"/demo/report/markdown returned HTTP {status}")
        issues = _scan_for_forbidden_text(raw)
        if issues:
            raise RuntimeError(f"forbidden markdown content detected: {issues}")
        if "Privacy Summary" not in raw and "Privacy" not in raw:
            raise RuntimeError("markdown report missing privacy summary section")
        content = raw

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    return content


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Export demo report from backend.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--format", choices=("json", "markdown"), required=True)
    parser.add_argument("--output", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        export_demo_report(
            base_url=args.base_url,
            output_path=Path(args.output).resolve(),
            fmt=args.format,
        )
    except (ConnectionError, RuntimeError, OSError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    print("DEMO REPORT EXPORT PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
