"""
tests/test_media_policy.py
============================
Unit tests for MediaPolicy service.

Evre 9B additions:
  - validate_token tests
  - validate_operator_consent tests
  - evaluate_handshake tests (all 4 gates)
  - Token value non-leakage in HandshakeResult
"""

from __future__ import annotations

import pytest

from app.config import Settings
from app.services.media_policy import HandshakeResult, MediaPolicy


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

_TOKEN_VALUE = "super-secret-preview-token"
_WRONG_TOKEN = "wrong-token"


def _policy_disabled() -> MediaPolicy:
    return MediaPolicy(Settings())


def _policy_enabled(monkeypatch: pytest.MonkeyPatch, **extra) -> MediaPolicy:
    monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _TOKEN_VALUE)
    return MediaPolicy(Settings().with_values({"media_preview_enabled": True, **extra}))


# ─────────────────────────────────────────────────────────────────────────────
# Existing tests (Evre 9A — unchanged behaviour)
# ─────────────────────────────────────────────────────────────────────────────


def test_default_preview_policy_is_disabled() -> None:
    policy = MediaPolicy(Settings())

    assert policy.is_preview_enabled() is False
    assert policy.can_use_snapshot() is False
    assert policy.can_use_stream() is False
    assert policy.can_record() is False
    assert policy.status()["local_only"] is True
    assert policy.status()["require_token"] is True


def test_disabled_policy_rejects_access_even_with_token(monkeypatch) -> None:
    monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", "secret")
    policy = MediaPolicy(Settings())

    assert policy.can_access_preview("127.0.0.1", "secret") is False


def test_enabled_policy_requires_token(monkeypatch) -> None:
    monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", "secret")
    policy = MediaPolicy(Settings().with_values({"media_preview_enabled": True}))

    assert policy.can_access_preview("127.0.0.1", None) is False
    assert policy.can_access_preview("127.0.0.1", "wrong") is False
    assert policy.can_access_preview("127.0.0.1", "secret") is True


def test_enabled_policy_rejects_non_local_client(monkeypatch) -> None:
    monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", "secret")
    policy = MediaPolicy(Settings().with_values({"media_preview_enabled": True}))

    assert policy.can_access_preview("192.168.1.24", "secret") is False


def test_explicit_media_permissions_still_require_preview_flag() -> None:
    policy = MediaPolicy(
        Settings().with_values(
            {
                "media_preview_allow_snapshot": True,
                "media_preview_allow_stream": True,
                "media_preview_allow_recording": True,
            }
        )
    )

    assert policy.can_use_snapshot() is False
    assert policy.can_use_stream() is False
    assert policy.can_record() is False


def test_enabled_permissions_are_reported_only_when_explicit() -> None:
    policy = MediaPolicy(
        Settings().with_values(
            {
                "media_preview_enabled": True,
                "media_preview_allow_snapshot": True,
                "media_preview_allow_stream": True,
                "media_preview_allow_recording": True,
            }
        )
    )

    assert policy.can_use_snapshot() is True
    assert policy.can_use_stream() is True
    assert policy.can_record() is True


def test_disabled_reason_is_clear() -> None:
    policy = MediaPolicy(Settings())

    assert policy.disabled_reason() == "Media preview is disabled by default."


# ─────────────────────────────────────────────────────────────────────────────
# Evre 9B: validate_token
# ─────────────────────────────────────────────────────────────────────────────


class TestValidateToken:
    def test_correct_token_passes(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _TOKEN_VALUE)
        policy = MediaPolicy(Settings())
        assert policy.validate_token(_TOKEN_VALUE) is True

    def test_wrong_token_fails(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _TOKEN_VALUE)
        policy = MediaPolicy(Settings())
        assert policy.validate_token(_WRONG_TOKEN) is False

    def test_none_token_fails(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _TOKEN_VALUE)
        policy = MediaPolicy(Settings())
        assert policy.validate_token(None) is False

    def test_empty_string_fails(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RAISETRACK_PREVIEW_TOKEN", _TOKEN_VALUE)
        policy = MediaPolicy(Settings())
        assert policy.validate_token("") is False

    def test_missing_env_token_fails(self) -> None:
        """When no token is configured, provided token should fail."""
        policy = MediaPolicy(Settings())
        assert policy.validate_token(_TOKEN_VALUE) is False

    def test_require_token_false_skips_check(self) -> None:
        policy = MediaPolicy(
            Settings().with_values({"media_preview_require_token": False})
        )
        assert policy.validate_token(None) is True
        assert policy.validate_token("anything") is True


# ─────────────────────────────────────────────────────────────────────────────
# Evre 9B: validate_operator_consent
# ─────────────────────────────────────────────────────────────────────────────


class TestValidateOperatorConsent:
    def test_true_bool_passes(self) -> None:
        assert MediaPolicy(Settings()).validate_operator_consent(True) is True

    def test_false_bool_fails(self) -> None:
        assert MediaPolicy(Settings()).validate_operator_consent(False) is False

    def test_string_true_passes(self) -> None:
        assert MediaPolicy(Settings()).validate_operator_consent("true") is True

    def test_string_True_passes(self) -> None:
        assert MediaPolicy(Settings()).validate_operator_consent("True") is True

    def test_string_1_passes(self) -> None:
        assert MediaPolicy(Settings()).validate_operator_consent("1") is True

    def test_string_yes_passes(self) -> None:
        assert MediaPolicy(Settings()).validate_operator_consent("yes") is True

    def test_string_false_fails(self) -> None:
        assert MediaPolicy(Settings()).validate_operator_consent("false") is False

    def test_none_fails(self) -> None:
        assert MediaPolicy(Settings()).validate_operator_consent(None) is False

    def test_empty_string_fails(self) -> None:
        assert MediaPolicy(Settings()).validate_operator_consent("") is False

    def test_garbage_string_fails(self) -> None:
        assert MediaPolicy(Settings()).validate_operator_consent("maybe") is False


# ─────────────────────────────────────────────────────────────────────────────
# Evre 9B: evaluate_handshake — gate 1: preview disabled
# ─────────────────────────────────────────────────────────────────────────────


class TestEvaluateHandshakeGate1Disabled:
    def test_disabled_preview_returns_preview_disabled(self) -> None:
        policy = _policy_disabled()
        result = policy.evaluate_handshake("127.0.0.1", _TOKEN_VALUE, True)
        assert result.allowed is False
        assert result.reason == "preview_disabled"

    def test_disabled_result_is_immutable_dataclass(self) -> None:
        policy = _policy_disabled()
        result = policy.evaluate_handshake("127.0.0.1", None, None)
        assert isinstance(result, HandshakeResult)

    def test_disabled_preview_enabled_field_false(self) -> None:
        policy = _policy_disabled()
        result = policy.evaluate_handshake("127.0.0.1", None, None)
        assert result.preview_enabled is False


# ─────────────────────────────────────────────────────────────────────────────
# Evre 9B: evaluate_handshake — gate 2: local only
# ─────────────────────────────────────────────────────────────────────────────


class TestEvaluateHandshakeGate2LocalOnly:
    def test_non_local_rejected(self, monkeypatch: pytest.MonkeyPatch) -> None:
        policy = _policy_enabled(
            monkeypatch,
            media_preview_require_token=False,
            media_preview_operator_consent_required=False,
        )
        result = policy.evaluate_handshake("192.168.1.1", None, None)
        assert result.allowed is False
        assert result.reason == "non_local_client"

    def test_local_127_passes_gate2(self, monkeypatch: pytest.MonkeyPatch) -> None:
        policy = _policy_enabled(
            monkeypatch,
            media_preview_require_token=False,
            media_preview_operator_consent_required=False,
        )
        result = policy.evaluate_handshake("127.0.0.1", None, None)
        assert result.allowed is True

    def test_local_ipv6_loopback_passes(self, monkeypatch: pytest.MonkeyPatch) -> None:
        policy = _policy_enabled(
            monkeypatch,
            media_preview_require_token=False,
            media_preview_operator_consent_required=False,
        )
        result = policy.evaluate_handshake("::1", None, None)
        assert result.allowed is True

    def test_local_client_flag_set_correctly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        policy = _policy_enabled(monkeypatch)
        result_local = policy.evaluate_handshake("127.0.0.1", _TOKEN_VALUE, True)
        result_remote = policy.evaluate_handshake("10.0.0.1", _TOKEN_VALUE, True)
        assert result_local.local_client is True
        assert result_remote.local_client is False


# ─────────────────────────────────────────────────────────────────────────────
# Evre 9B: evaluate_handshake — gate 3: token
# ─────────────────────────────────────────────────────────────────────────────


class TestEvaluateHandshakeGate3Token:
    def test_missing_token_returns_token_missing(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(
            monkeypatch,
            media_preview_operator_consent_required=False,
        )
        result = policy.evaluate_handshake("127.0.0.1", None, None)
        assert result.allowed is False
        assert result.reason == "token_missing"

    def test_wrong_token_returns_token_invalid(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(
            monkeypatch,
            media_preview_operator_consent_required=False,
        )
        result = policy.evaluate_handshake("127.0.0.1", _WRONG_TOKEN, None)
        assert result.allowed is False
        assert result.reason == "token_invalid"

    def test_correct_token_passes_gate3(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(
            monkeypatch,
            media_preview_operator_consent_required=False,
        )
        result = policy.evaluate_handshake("127.0.0.1", _TOKEN_VALUE, None)
        assert result.allowed is True

    def test_token_present_field_true_when_token_provided(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(monkeypatch)
        result = policy.evaluate_handshake("127.0.0.1", _TOKEN_VALUE, True)
        assert result.token_present is True

    def test_token_present_field_false_when_no_token(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(monkeypatch)
        result = policy.evaluate_handshake("127.0.0.1", None, True)
        assert result.token_present is False


# ─────────────────────────────────────────────────────────────────────────────
# Evre 9B: evaluate_handshake — gate 4: operator consent
# ─────────────────────────────────────────────────────────────────────────────


class TestEvaluateHandshakeGate4Consent:
    def test_missing_consent_returns_consent_missing(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(monkeypatch)
        result = policy.evaluate_handshake("127.0.0.1", _TOKEN_VALUE, None)
        assert result.allowed is False
        assert result.reason == "operator_consent_missing"

    def test_false_consent_returns_consent_invalid(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(monkeypatch)
        result = policy.evaluate_handshake("127.0.0.1", _TOKEN_VALUE, "false")
        assert result.allowed is False
        assert result.reason in {"operator_consent_missing", "operator_consent_invalid"}

    def test_true_consent_passes_gate4(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(monkeypatch)
        result = policy.evaluate_handshake("127.0.0.1", _TOKEN_VALUE, "true")
        assert result.allowed is True
        assert result.reason == "handshake_ok"

    def test_consent_field_true_on_success(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(monkeypatch)
        result = policy.evaluate_handshake("127.0.0.1", _TOKEN_VALUE, True)
        assert result.operator_consent is True


# ─────────────────────────────────────────────────────────────────────────────
# Evre 9B: Token value never leaks into HandshakeResult
# ─────────────────────────────────────────────────────────────────────────────


class TestTokenNonLeakage:
    def test_token_value_not_in_result_message(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(monkeypatch)
        result = policy.evaluate_handshake("127.0.0.1", _TOKEN_VALUE, True)
        assert _TOKEN_VALUE not in result.message

    def test_token_value_not_in_reason(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(monkeypatch)
        result = policy.evaluate_handshake("127.0.0.1", _WRONG_TOKEN, True)
        assert _WRONG_TOKEN not in result.reason
        assert _TOKEN_VALUE not in result.reason

    def test_wrong_token_value_not_in_message(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(monkeypatch)
        result = policy.evaluate_handshake("127.0.0.1", _WRONG_TOKEN, True)
        assert _WRONG_TOKEN not in result.message
        assert _TOKEN_VALUE not in result.message

    def test_result_fields_dont_contain_token(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        policy = _policy_enabled(monkeypatch)
        result = policy.evaluate_handshake("127.0.0.1", _TOKEN_VALUE, True)
        # Serialize to string and verify token not present
        import dataclasses
        result_str = str(dataclasses.asdict(result))
        assert _TOKEN_VALUE not in result_str


# ─────────────────────────────────────────────────────────────────────────────
# Evre 9B: Operator consent required default
# ─────────────────────────────────────────────────────────────────────────────


class TestOperatorConsentRequiredDefault:
    def test_operator_consent_required_true_by_default(self) -> None:
        policy = MediaPolicy(Settings())
        assert policy.operator_consent_required() is True

    def test_operator_consent_required_can_be_disabled(self) -> None:
        policy = MediaPolicy(
            Settings().with_values({"media_preview_operator_consent_required": False})
        )
        assert policy.operator_consent_required() is False
