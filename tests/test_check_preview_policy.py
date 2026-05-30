"""
tests/test_check_preview_policy.py
====================================
Evre 9A.1 – check_preview_policy.py script'inin helper fonksiyonlarını
ve exit code davranışını doğrular.

Bu testler:
  - Script helper fonksiyonlarını birim test eder.
  - Güvenli config → PASS.
  - enabled=true → FAIL.
  - recording=true → FAIL.
  - snapshot=true → FAIL.
  - stream=true → FAIL.
  - Eksik dokümanlar → FAIL.
  - main() exit code testleri.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

# sys.path'e scripts/ ekle
_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from check_preview_policy import (
    check_config_field_false,
    check_config_safe_defaults,
    check_doc_contains_phrase,
    check_doc_exists,
    check_raw_endpoint_policy,
    load_preview_config,
    main,
    run_preview_policy_check,
)

# ─────────────────────────────────────────────────────────────────────────────
# Proje kökü (gerçek dosyalara erişim için)
# ─────────────────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).parent.parent


# ─────────────────────────────────────────────────────────────────────────────
# check_doc_exists
# ─────────────────────────────────────────────────────────────────────────────


class TestCheckDocExists:
    def test_existing_doc_returns_true(self, tmp_path: Path) -> None:
        doc = tmp_path / "TEST.md"
        doc.write_text("içerik", encoding="utf-8")
        assert check_doc_exists(tmp_path, "TEST.md") is True

    def test_missing_doc_returns_false(self, tmp_path: Path) -> None:
        assert check_doc_exists(tmp_path, "MISSING.md") is False


# ─────────────────────────────────────────────────────────────────────────────
# load_preview_config
# ─────────────────────────────────────────────────────────────────────────────


class TestLoadPreviewConfig:
    def test_loads_valid_json(self, tmp_path: Path) -> None:
        cfg = tmp_path / "configs"
        cfg.mkdir()
        (cfg / "media_preview.example.json").write_text(
            '{"media_preview_enabled": false}', encoding="utf-8"
        )
        result = load_preview_config(tmp_path)
        assert result == {"media_preview_enabled": False}

    def test_returns_none_if_missing(self, tmp_path: Path) -> None:
        result = load_preview_config(tmp_path)
        assert result is None

    def test_returns_none_if_invalid_json(self, tmp_path: Path) -> None:
        cfg = tmp_path / "configs"
        cfg.mkdir()
        (cfg / "media_preview.example.json").write_text(
            "bu geçersiz json {{{", encoding="utf-8"
        )
        result = load_preview_config(tmp_path)
        assert result is None


# ─────────────────────────────────────────────────────────────────────────────
# check_config_field_false
# ─────────────────────────────────────────────────────────────────────────────


class TestCheckConfigFieldFalse:
    def test_false_field_returns_true(self) -> None:
        assert check_config_field_false({"field": False}, "field") is True

    def test_true_field_returns_false(self) -> None:
        assert check_config_field_false({"field": True}, "field") is False

    def test_none_field_returns_false(self) -> None:
        assert check_config_field_false({"field": None}, "field") is False

    def test_missing_field_returns_false(self) -> None:
        assert check_config_field_false({}, "field") is False


# ─────────────────────────────────────────────────────────────────────────────
# check_config_safe_defaults — safe config
# ─────────────────────────────────────────────────────────────────────────────

_SAFE_CONFIG = {
    "media_preview_enabled": False,
    "media_preview_local_only": True,
    "media_preview_require_token": True,
    "media_preview_allow_snapshot": False,
    "media_preview_allow_stream": False,
    "media_preview_allow_recording": False,
    "intended_use": "local_calibration_only",
    "production_allowed": False,
}


def _write_config(tmp_path: Path, config: dict) -> None:
    cfg_dir = tmp_path / "configs"
    cfg_dir.mkdir(exist_ok=True)
    (cfg_dir / "media_preview.example.json").write_text(
        json.dumps(config), encoding="utf-8"
    )


class TestCheckConfigSafeDefaults:
    def test_safe_config_passes(self, tmp_path: Path) -> None:
        _write_config(tmp_path, _SAFE_CONFIG)
        assert check_config_safe_defaults(tmp_path) is True

    def test_enabled_true_fails(self, tmp_path: Path) -> None:
        config = {**_SAFE_CONFIG, "media_preview_enabled": True}
        _write_config(tmp_path, config)
        assert check_config_safe_defaults(tmp_path) is False

    def test_recording_true_fails(self, tmp_path: Path) -> None:
        config = {**_SAFE_CONFIG, "media_preview_allow_recording": True}
        _write_config(tmp_path, config)
        assert check_config_safe_defaults(tmp_path) is False

    def test_snapshot_true_fails(self, tmp_path: Path) -> None:
        config = {**_SAFE_CONFIG, "media_preview_allow_snapshot": True}
        _write_config(tmp_path, config)
        assert check_config_safe_defaults(tmp_path) is False

    def test_stream_true_fails(self, tmp_path: Path) -> None:
        config = {**_SAFE_CONFIG, "media_preview_allow_stream": True}
        _write_config(tmp_path, config)
        assert check_config_safe_defaults(tmp_path) is False

    def test_production_allowed_true_fails(self, tmp_path: Path) -> None:
        config = {**_SAFE_CONFIG, "production_allowed": True}
        _write_config(tmp_path, config)
        assert check_config_safe_defaults(tmp_path) is False

    def test_wrong_intended_use_fails(self, tmp_path: Path) -> None:
        config = {**_SAFE_CONFIG, "intended_use": "production_use"}
        _write_config(tmp_path, config)
        assert check_config_safe_defaults(tmp_path) is False

    def test_missing_config_fails(self, tmp_path: Path) -> None:
        assert check_config_safe_defaults(tmp_path) is False


# ─────────────────────────────────────────────────────────────────────────────
# check_doc_contains_phrase
# ─────────────────────────────────────────────────────────────────────────────


class TestCheckDocContainsPhrase:
    def test_phrase_found_returns_true(self, tmp_path: Path) -> None:
        (tmp_path / "DOC.md").write_text("yüz tanıma yok burada", encoding="utf-8")
        assert check_doc_contains_phrase(tmp_path, "DOC.md", "yüz tanıma yok") is True

    def test_phrase_not_found_returns_false(self, tmp_path: Path) -> None:
        (tmp_path / "DOC.md").write_text("başka içerik", encoding="utf-8")
        assert check_doc_contains_phrase(tmp_path, "DOC.md", "yüz tanıma yok") is False

    def test_missing_doc_returns_false(self, tmp_path: Path) -> None:
        assert check_doc_contains_phrase(tmp_path, "MISSING.md", "herhangi ifade") is False

    def test_case_insensitive_match(self, tmp_path: Path) -> None:
        # Python str.lower() handles ASCII case correctly; Turkish 'Ü' may not fold
        # So we test with ASCII-compatible mixed case
        (tmp_path / "DOC.md").write_text("Token zorunlu local-only", encoding="utf-8")
        assert check_doc_contains_phrase(tmp_path, "DOC.md", "TOKEN ZORUNLU") is True


# ─────────────────────────────────────────────────────────────────────────────
# Eksik dokümanlar → FAIL
# ─────────────────────────────────────────────────────────────────────────────


class TestMissingDocsControlledFail:
    """Dokümanlar eksikse run_preview_policy_check False döner."""

    def test_missing_media_preview_policy_fails(self, tmp_path: Path) -> None:
        # Diğer dokümanlar var ama MEDIA_PREVIEW_POLICY.md yok
        _write_config(tmp_path, _SAFE_CONFIG)
        for doc in [
            "PREVIEW_THREAT_MODEL.md",
            "PREVIEW_OPERATOR_CONSENT.md",
            "PREVIEW_AUDIT_POLICY.md",
        ]:
            (tmp_path / doc).write_text("placeholder", encoding="utf-8")
        result = run_preview_policy_check(tmp_path)
        assert result is False

    def test_missing_threat_model_fails(self, tmp_path: Path) -> None:
        _write_config(tmp_path, _SAFE_CONFIG)
        for doc in [
            "MEDIA_PREVIEW_POLICY.md",
            "PREVIEW_OPERATOR_CONSENT.md",
            "PREVIEW_AUDIT_POLICY.md",
        ]:
            (tmp_path / doc).write_text("placeholder", encoding="utf-8")
        result = run_preview_policy_check(tmp_path)
        assert result is False

    def test_missing_operator_consent_fails(self, tmp_path: Path) -> None:
        _write_config(tmp_path, _SAFE_CONFIG)
        for doc in [
            "MEDIA_PREVIEW_POLICY.md",
            "PREVIEW_THREAT_MODEL.md",
            "PREVIEW_AUDIT_POLICY.md",
        ]:
            (tmp_path / doc).write_text("placeholder", encoding="utf-8")
        result = run_preview_policy_check(tmp_path)
        assert result is False

    def test_missing_audit_policy_fails(self, tmp_path: Path) -> None:
        _write_config(tmp_path, _SAFE_CONFIG)
        for doc in [
            "MEDIA_PREVIEW_POLICY.md",
            "PREVIEW_THREAT_MODEL.md",
            "PREVIEW_OPERATOR_CONSENT.md",
        ]:
            (tmp_path / doc).write_text("placeholder", encoding="utf-8")
        result = run_preview_policy_check(tmp_path)
        assert result is False


# ─────────────────────────────────────────────────────────────────────────────
# check_raw_endpoint_policy
# ─────────────────────────────────────────────────────────────────────────────


class TestCheckRawEndpointPolicy:
    def test_all_endpoints_documented_passes(self, tmp_path: Path) -> None:
        content = (
            "/camera/frame\n/camera/snapshot\n/camera/stream\n"
            "/loop/frame\n/loop/snapshot\n/loop/stream\n"
        )
        (tmp_path / "MEDIA_PREVIEW_POLICY.md").write_text(content, encoding="utf-8")
        assert check_raw_endpoint_policy(tmp_path) is True

    def test_missing_endpoint_fails(self, tmp_path: Path) -> None:
        content = "/camera/frame\n/camera/snapshot\n/camera/stream\n"
        # loop endpoint'leri yok
        (tmp_path / "MEDIA_PREVIEW_POLICY.md").write_text(content, encoding="utf-8")
        assert check_raw_endpoint_policy(tmp_path) is False

    def test_missing_doc_fails(self, tmp_path: Path) -> None:
        assert check_raw_endpoint_policy(tmp_path) is False


# ─────────────────────────────────────────────────────────────────────────────
# Gerçek proje dosyalarıyla entegrasyon
# ─────────────────────────────────────────────────────────────────────────────


class TestRealProjectIntegration:
    """Gerçek proje dosyalarıyla tam policy check'i çalıştırır."""

    def test_real_project_policy_check_passes(self) -> None:
        """Gerçek proje kökünde run_preview_policy_check PASS döner."""
        result = run_preview_policy_check(PROJECT_ROOT)
        assert result is True, (
            "Gerçek proje dosyalarıyla preview policy check başarısız — "
            "policy dokümanları veya config güvenli varsayılanları karşılamıyor"
        )


# ─────────────────────────────────────────────────────────────────────────────
# main() exit code testleri
# ─────────────────────────────────────────────────────────────────────────────


class TestMainExitCode:
    def test_main_with_real_project_returns_zero(self) -> None:
        """Gerçek proje kökünde main() 0 döner."""
        exit_code = main(["--root", str(PROJECT_ROOT)])
        assert exit_code == 0

    def test_main_with_empty_dir_returns_one(self, tmp_path: Path) -> None:
        """Boş dizinde main() 1 döner."""
        exit_code = main(["--root", str(tmp_path)])
        assert exit_code == 1

    def test_main_with_unsafe_config_returns_one(self, tmp_path: Path) -> None:
        """Güvensiz config'de main() 1 döner."""
        unsafe_config = {**_SAFE_CONFIG, "media_preview_enabled": True}
        _write_config(tmp_path, unsafe_config)
        # Dokümanlar yok → zaten fail, ama config da fail olmalı
        exit_code = main(["--root", str(tmp_path)])
        assert exit_code == 1
