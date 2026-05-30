#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 15A/15B: Final Regression Lock Script
==========================================================

Runs the complete validation and regression checklist in a single command.
Verifies all backend components, calibration, homography, privacy constraints,
and raw 404 endpoints.

Usage:
    python3.11 scripts/run_final_regression.py --base-url http://127.0.0.1:8000
    python3.11 scripts/run_final_regression.py --base-url http://127.0.0.1:8000 --include-pytest
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ANSI colors
_COLOR = sys.stdout.isatty()
_GREEN = "\033[32m" if _COLOR else ""
_RED   = "\033[31m" if _COLOR else ""
_BOLD  = "\033[1m"  if _COLOR else ""
_RESET = "\033[0m"  if _COLOR else ""


def _log_pass(msg: str) -> None:
    print(f"{_GREEN}[PASS]{_RESET} {msg}")


def _log_fail(msg: str) -> None:
    print(f"{_RED}[FAIL]{_RESET} {msg}", file=sys.stderr)


def run_command(cmd: list[str], cwd: Path = ROOT) -> tuple[bool, str]:
    """Execute a shell command and return (success, output)."""
    try:
        res = subprocess.run(
            cmd,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        return res.returncode == 0, res.stdout
    except Exception as exc:
        return False, str(exc)


def check_raw_endpoints(base_url: str) -> bool:
    """Verify that all 6 legacy raw-media endpoints return 404."""
    endpoints = [
        "/camera/frame",
        "/camera/snapshot",
        "/camera/stream",
        "/loop/frame",
        "/loop/snapshot",
        "/loop/stream",
    ]
    success = True
    for ep in endpoints:
        url = f"{base_url.rstrip('/')}{ep}"
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req) as resp:
                _log_fail(f"Raw endpoint {ep} allowed access with status: {resp.status}!")
                success = False
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                _log_pass(f"Raw endpoint {ep} successfully blocked with 404.")
            else:
                _log_fail(f"Raw endpoint {ep} returned unexpected status: {exc.code}")
                success = False
        except Exception as exc:
            _log_fail(f"Raw endpoint {ep} connection failed: {exc}")
            success = False
    return success


def verify_leak_prevention(output_text: str) -> bool:
    """Ensure no plain-text tokens or base64 images exist in output payload."""
    forbidden = ["token-value", "base64", "data:image/jpeg"]
    for word in forbidden:
        if word in output_text.lower():
            _log_fail(f"Leak prevention failed: detected forbidden phrase '{word}' in command output.")
            return False
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="RaiseTrack AI Final Regression Lock")
    parser.add_argument(
        "--base-url",
        type=str,
        default="http://127.0.0.1:8000",
        help="Base URL of the running backend server",
    )
    parser.add_argument(
        "--include-pytest",
        action="store_true",
        help="Optionally run full pytest suite during regression",
    )
    args = parser.parse_args(argv)

    print(f"{_BOLD}Starting Final Regression Lock Chain...{_RESET}\n")
    overall_success = True

    # 1. Pytest (if requested)
    if args.include_pytest:
        print(f"{_BOLD}Step 1: Running pytest suite...{_RESET}")
        ok, out = run_command([sys.executable, "-m", "pytest"])
        if ok:
            _log_pass("pytest suite passed.")
        else:
            _log_fail(f"pytest suite failed:\n{out}")
            overall_success = False
        print()

    # 2. check_dashboard_auth.py
    print(f"{_BOLD}Step 2: Checking Dashboard Authentication...{_RESET}")
    ok, out = run_command([sys.executable, "scripts/check_dashboard_auth.py"])
    if ok and "DASHBOARD AUTH CHECK PASS" in out:
        _log_pass("Dashboard Auth checks passed.")
    else:
        _log_fail(f"Dashboard Auth checks failed:\n{out}")
        overall_success = False
    print()

    # 3. check_preview_policy.py
    print(f"{_BOLD}Step 3: Checking Preview Policy...{_RESET}")
    ok, out = run_command([sys.executable, "scripts/check_preview_policy.py"])
    if ok and "PREVIEW POLICY CHECK PASS" in out:
        _log_pass("Preview Policy checks passed.")
    else:
        _log_fail(f"Preview Policy checks failed:\n{out}")
        overall_success = False
    print()

    # 4. final_project_audit.py
    print(f"{_BOLD}Step 4: Checking Final Project Audit...{_RESET}")
    ok, out = run_command([sys.executable, "scripts/final_project_audit.py"])
    if ok and "FINAL PROJECT AUDIT PASS" in out:
        _log_pass("Final Project Audit passed.")
    else:
        _log_fail(f"Final Project Audit failed:\n{out}")
        overall_success = False
    print()

    # 5. final_demo_checklist.py
    print(f"{_BOLD}Step 5: Running Final Demo Checklist against {args.base_url}...{_RESET}")
    ok, out = run_command([sys.executable, "scripts/final_demo_checklist.py", "--base-url", args.base_url])
    if ok and "FINAL DEMO CHECKLIST PASS" in out:
        _log_pass("Final Demo Checklist passed.")
    else:
        _log_fail(f"Final Demo Checklist failed:\n{out}")
        overall_success = False
    print()

    # 6. Calibration Validation (Basic configs/calibration.example.json)
    print(f"{_BOLD}Step 6: Validating Basic Calibration JSON...{_RESET}")
    ok, out = run_command([
        sys.executable,
        "scripts/validate_calibration.py",
        "--path",
        "configs/calibration.example.json",
    ])
    if ok and "CALIBRATION VALIDATION PASS" in out:
        _log_pass("Basic Calibration JSON validation passed.")
    else:
        _log_fail(f"Basic Calibration JSON validation failed:\n{out}")
        overall_success = False
    print()

    # 7. Calibration Validation (Homography configs/calibration.homography.example.json)
    print(f"{_BOLD}Step 7: Validating Homography Calibration JSON...{_RESET}")
    ok, out = run_command([
        sys.executable,
        "scripts/validate_calibration.py",
        "--path",
        "configs/calibration.homography.example.json",
        "--require-homography-ready",
    ])
    if ok and "CALIBRATION VALIDATION PASS" in out:
        _log_pass("Homography Calibration JSON validation passed.")
    else:
        _log_fail(f"Homography Calibration JSON validation failed:\n{out}")
        overall_success = False
    print()

    # 8. Compute Homography Matrix
    print(f"{_BOLD}Step 8: Computing Homography Matrix...{_RESET}")
    ok, out = run_command([
        sys.executable,
        "scripts/compute_homography.py",
        "--path",
        "configs/calibration.homography.example.json",
    ])
    if ok and "HOMOGRAPHY COMPUTATION PASS" in out:
        _log_pass("Homography Matrix computation passed.")
    else:
        _log_fail(f"Homography Matrix computation failed:\n{out}")
        overall_success = False
    print()

    # 9. Homography Debug Point Mapping
    print(f"{_BOLD}Step 9: Debugging Homography Point Mapping...{_RESET}")
    ok, out = run_command([
        sys.executable,
        "scripts/homography_debug.py",
        "--path",
        "configs/calibration.homography.example.json",
        "--x", "1343",
        "--y", "449",
    ])
    if ok and verify_leak_prevention(out):
        _log_pass("Homography point mapping debug passed.")
    else:
        _log_fail(f"Homography point mapping debug failed:\n{out}")
        overall_success = False
    print()

    # 10. Raw Endpoint 404 Checks
    print(f"{_BOLD}Step 10: Checking raw endpoint blockages against {args.base_url}...{_RESET}")
    endpoints_ok = check_raw_endpoints(args.base_url)
    if endpoints_ok:
        _log_pass("Raw legacy endpoints strictly verified as 404.")
    else:
        _log_fail("Raw legacy endpoints check failed (found unblocked routes or connection errors).")
        overall_success = False
    print()

    # Final summary
    if overall_success:
        print(f"{_GREEN}{_BOLD}FINAL REGRESSION PASS{_RESET}")
        return 0
    else:
        print(f"{_RED}{_BOLD}FINAL REGRESSION FAIL{_RESET}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
