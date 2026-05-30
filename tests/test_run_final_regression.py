"""Unit/integration tests for scripts/run_final_regression.py in Evre 15A/15B."""

from __future__ import annotations

import os
from unittest import mock
import pytest

from scripts.run_final_regression import main, run_command, verify_leak_prevention


def test_verify_leak_prevention() -> None:
    """Verify that verify_leak_prevention detects base64, token and raw media patterns."""
    # Clean text should pass
    assert verify_leak_prevention("Everything was processed with PASS status.") is True

    # Forbidden items should fail
    assert verify_leak_prevention("Detailed results: token-value = 12345") is False
    assert verify_leak_prevention("Image frame: data:image/jpeg;base64,xxxx") is False
    assert verify_leak_prevention("Image response: base64 encoded text here") is False


def test_run_command_success() -> None:
    """Test run_command executes standard process and returns success."""
    import sys
    ok, out = run_command([sys.executable, "-c", "print('hello regression')"])
    assert ok is True
    assert "hello regression" in out


def test_run_command_failure() -> None:
    """Test run_command handles exit failures cleanly."""
    import sys
    ok, out = run_command([sys.executable, "-c", "import sys; sys.exit(42)"])
    assert ok is False


@mock.patch("scripts.run_final_regression.run_command")
@mock.patch("scripts.run_final_regression.check_raw_endpoints")
def test_regression_main_chain_pass(mock_raw_endpoints: mock.Mock, mock_run_cmd: mock.Mock) -> None:
    """Test main regression flow when all scripts return success."""
    mock_run_cmd.return_value = (
        True,
        "DASHBOARD AUTH CHECK PASS "
        "PREVIEW POLICY CHECK PASS "
        "FINAL PROJECT AUDIT PASS "
        "FINAL DEMO CHECKLIST PASS "
        "CALIBRATION VALIDATION PASS "
        "HOMOGRAPHY COMPUTATION PASS "
        "All operations completed."
    )
    mock_raw_endpoints.return_value = True

    # Should run and exit 0
    exit_code = main(["--base-url", "http://127.0.0.1:8000"])
    assert exit_code == 0
    assert mock_run_cmd.call_count >= 8  # check auth, policy, audit, checklist, validate*2, compute, debug


@mock.patch("scripts.run_final_regression.run_command")
@mock.patch("scripts.run_final_regression.check_raw_endpoints")
def test_regression_main_chain_fail(mock_raw_endpoints: mock.Mock, mock_run_cmd: mock.Mock) -> None:
    """Test main regression flow when one of the scripts fails."""
    # We mock first run to succeed, but the second one (e.g. check_dashboard_auth) to fail
    mock_run_cmd.side_effect = [
        (True, "pytest ok"),
        (False, "auth failed!"),
        (True, "pass"),
        (True, "pass"),
        (True, "pass"),
        (True, "pass"),
        (True, "pass"),
        (True, "pass"),
        (True, "pass"),
    ]
    mock_raw_endpoints.return_value = True

    # Should run and exit 1 due to failure in the chain
    exit_code = main(["--base-url", "http://127.0.0.1:8000", "--include-pytest"])
    assert exit_code == 1


@mock.patch("scripts.run_final_regression.run_command")
@mock.patch("scripts.run_final_regression.check_raw_endpoints")
def test_regression_include_pytest_flag(mock_raw_endpoints: mock.Mock, mock_run_cmd: mock.Mock) -> None:
    """Test that pytest is only included in the chain if the flag is passed."""
    mock_run_cmd.return_value = (
        True,
        "DASHBOARD AUTH CHECK PASS "
        "PREVIEW POLICY CHECK PASS "
        "FINAL PROJECT AUDIT PASS "
        "FINAL DEMO CHECKLIST PASS "
        "CALIBRATION VALIDATION PASS "
        "HOMOGRAPHY COMPUTATION PASS "
        "All operations completed."
    )
    mock_raw_endpoints.return_value = True

    # Without include-pytest, pytest shouldn't be executed
    main(["--base-url", "http://127.0.0.1:8000"])
    # Inspect first call's command to verify it wasn't pytest
    assert "pytest" not in mock_run_cmd.call_args_list[0][0][0]

    mock_run_cmd.reset_mock()

    # With include-pytest, pytest should be the first call
    main(["--base-url", "http://127.0.0.1:8000", "--include-pytest"])
    assert "pytest" in mock_run_cmd.call_args_list[0][0][0]
