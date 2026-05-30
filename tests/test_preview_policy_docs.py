"""
tests/test_preview_policy_docs.py
==================================
Evre 9A.1 – Preview policy dokümanlarının varlığını ve zorunlu güvenlik
ifadelerini içerdiğini doğrular.

Bu testler:
  - Dokümanların var olduğunu doğrular.
  - Zorunlu güvenlik ifadelerini kontrol eder.
  - "yüz tanıma yok", "kişi kimliği yok", "görüntü kaydı yok" içeriklerini doğrular.
  - "default kapalı", "local-only", "token" ifadelerini doğrular.
"""

from __future__ import annotations

from pathlib import Path

import pytest

# ─────────────────────────────────────────────────────────────────────────────
# Proje kökü
# ─────────────────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).parent.parent


def _read(relative: str) -> str:
    return (PROJECT_ROOT / relative).read_text(encoding="utf-8")


def _lower(relative: str) -> str:
    return _read(relative).lower()


# ─────────────────────────────────────────────────────────────────────────────
# Doküman varlık testleri
# ─────────────────────────────────────────────────────────────────────────────


class TestDocumentExistence:
    """Zorunlu policy dokümanlarının mevcut olduğunu doğrular."""

    def test_media_preview_policy_exists(self) -> None:
        assert (PROJECT_ROOT / "MEDIA_PREVIEW_POLICY.md").exists(), (
            "MEDIA_PREVIEW_POLICY.md bulunamadı"
        )

    def test_preview_threat_model_exists(self) -> None:
        assert (PROJECT_ROOT / "PREVIEW_THREAT_MODEL.md").exists(), (
            "PREVIEW_THREAT_MODEL.md bulunamadı"
        )

    def test_preview_operator_consent_exists(self) -> None:
        assert (PROJECT_ROOT / "PREVIEW_OPERATOR_CONSENT.md").exists(), (
            "PREVIEW_OPERATOR_CONSENT.md bulunamadı"
        )

    def test_preview_audit_policy_exists(self) -> None:
        assert (PROJECT_ROOT / "PREVIEW_AUDIT_POLICY.md").exists(), (
            "PREVIEW_AUDIT_POLICY.md bulunamadı"
        )

    def test_media_preview_example_config_exists(self) -> None:
        assert (PROJECT_ROOT / "configs" / "media_preview.example.json").exists(), (
            "configs/media_preview.example.json bulunamadı"
        )


# ─────────────────────────────────────────────────────────────────────────────
# Zorunlu güvenlik ifadeleri: yüz tanıma / kişi kimliği / görüntü kaydı
# ─────────────────────────────────────────────────────────────────────────────


class TestNoFaceRecognitionStatements:
    """Dokümanların yüz tanıma yasağını belirttiğini doğrular."""

    def test_media_preview_policy_no_face_recognition(self) -> None:
        content = _lower("MEDIA_PREVIEW_POLICY.md")
        assert "yüz tanıma" in content, (
            "MEDIA_PREVIEW_POLICY.md 'yüz tanıma' ifadesini içermeli"
        )

    def test_threat_model_no_face_recognition(self) -> None:
        content = _lower("PREVIEW_THREAT_MODEL.md")
        assert "yüz tanıma" in content, (
            "PREVIEW_THREAT_MODEL.md 'yüz tanıma' ifadesini içermeli"
        )

    def test_operator_consent_no_face_recognition(self) -> None:
        content = _lower("PREVIEW_OPERATOR_CONSENT.md")
        assert "yüz tanıma" in content, (
            "PREVIEW_OPERATOR_CONSENT.md 'yüz tanıma' ifadesini içermeli"
        )


class TestNoPersonIdentityStatements:
    """Dokümanların kişi kimliği takibi yasağını belirttiğini doğrular."""

    def test_media_preview_policy_no_person_identity(self) -> None:
        content = _lower("MEDIA_PREVIEW_POLICY.md")
        assert "kişi kimliği" in content, (
            "MEDIA_PREVIEW_POLICY.md 'kişi kimliği' ifadesini içermeli"
        )

    def test_threat_model_no_person_identity(self) -> None:
        content = _lower("PREVIEW_THREAT_MODEL.md")
        assert "kişi kimliği" in content, (
            "PREVIEW_THREAT_MODEL.md 'kişi kimliği' ifadesini içermeli"
        )

    def test_operator_consent_no_person_identity(self) -> None:
        content = _lower("PREVIEW_OPERATOR_CONSENT.md")
        assert "kişi kimliği" in content or "kimlik takibi" in content, (
            "PREVIEW_OPERATOR_CONSENT.md 'kişi kimliği' ifadesini içermeli"
        )


class TestNoImageRecordingStatements:
    """Dokümanların görüntü kaydı yasağını belirttiğini doğrular."""

    def test_media_preview_policy_no_image_recording(self) -> None:
        content = _lower("MEDIA_PREVIEW_POLICY.md")
        assert "görüntü kaydı" in content or "video kaydı" in content, (
            "MEDIA_PREVIEW_POLICY.md 'görüntü kaydı' veya 'video kaydı' ifadesini içermeli"
        )

    def test_threat_model_no_recording(self) -> None:
        content = _lower("PREVIEW_THREAT_MODEL.md")
        assert "görüntü kaydı" in content or "kayıt" in content, (
            "PREVIEW_THREAT_MODEL.md kayıt ile ilgili ifade içermeli"
        )

    def test_operator_consent_no_recording(self) -> None:
        content = _lower("PREVIEW_OPERATOR_CONSENT.md")
        assert "kayıt yapılmayacak" in content or "görüntü kaydedilmez" in content, (
            "PREVIEW_OPERATOR_CONSENT.md kayıt yasağını belirtmeli"
        )

    def test_audit_policy_no_frame_logging(self) -> None:
        content = _lower("PREVIEW_AUDIT_POLICY.md")
        assert "frame" in content, (
            "PREVIEW_AUDIT_POLICY.md 'frame' ifadesini içermeli"
        )
        assert "base64" in content, (
            "PREVIEW_AUDIT_POLICY.md 'base64' ifadesini içermeli"
        )


# ─────────────────────────────────────────────────────────────────────────────
# Default kapalı / local-only / token ifadeleri
# ─────────────────────────────────────────────────────────────────────────────


class TestSecurityDefaultStatements:
    """Dokümanların default kapalı, local-only ve token ifadelerini içerdiğini doğrular."""

    def test_media_preview_policy_mentions_default_disabled(self) -> None:
        content = _lower("MEDIA_PREVIEW_POLICY.md")
        assert "varsayılan" in content or "default" in content, (
            "MEDIA_PREVIEW_POLICY.md 'varsayılan' veya 'default' ifadesini içermeli"
        )

    def test_media_preview_policy_mentions_local(self) -> None:
        content = _lower("MEDIA_PREVIEW_POLICY.md")
        assert "local" in content, (
            "MEDIA_PREVIEW_POLICY.md 'local' ifadesini içermeli"
        )

    def test_media_preview_policy_mentions_token(self) -> None:
        content = _lower("MEDIA_PREVIEW_POLICY.md")
        assert "token" in content, (
            "MEDIA_PREVIEW_POLICY.md 'token' ifadesini içermeli"
        )

    def test_threat_model_mentions_default_disabled(self) -> None:
        content = _lower("PREVIEW_THREAT_MODEL.md")
        assert "default kapalı" in content, (
            "PREVIEW_THREAT_MODEL.md 'default kapalı' ifadesini içermeli"
        )

    def test_threat_model_mentions_local_only(self) -> None:
        content = _lower("PREVIEW_THREAT_MODEL.md")
        assert "local-only" in content, (
            "PREVIEW_THREAT_MODEL.md 'local-only' ifadesini içermeli"
        )

    def test_threat_model_mentions_token(self) -> None:
        content = _lower("PREVIEW_THREAT_MODEL.md")
        assert "token" in content, (
            "PREVIEW_THREAT_MODEL.md 'token' ifadesini içermeli"
        )

    def test_operator_consent_mentions_local(self) -> None:
        content = _lower("PREVIEW_OPERATOR_CONSENT.md")
        assert "local" in content or "localhost" in content, (
            "PREVIEW_OPERATOR_CONSENT.md 'local' ifadesini içermeli"
        )

    def test_operator_consent_mentions_token(self) -> None:
        content = _lower("PREVIEW_OPERATOR_CONSENT.md")
        assert "token" in content, (
            "PREVIEW_OPERATOR_CONSENT.md 'token' ifadesini içermeli"
        )

    def test_audit_policy_mentions_token_not_logged(self) -> None:
        content = _lower("PREVIEW_AUDIT_POLICY.md")
        assert "token" in content, (
            "PREVIEW_AUDIT_POLICY.md token gizliliğini belirtmeli"
        )


# ─────────────────────────────────────────────────────────────────────────────
# Config içeriği
# ─────────────────────────────────────────────────────────────────────────────


class TestExampleConfigContent:
    """media_preview.example.json içeriğini doğrular."""

    @pytest.fixture
    def config(self) -> dict:
        import json
        config_path = PROJECT_ROOT / "configs" / "media_preview.example.json"
        return json.loads(config_path.read_text(encoding="utf-8"))

    def test_media_preview_enabled_is_false(self, config: dict) -> None:
        assert config.get("media_preview_enabled") is False

    def test_allow_recording_is_false(self, config: dict) -> None:
        assert config.get("media_preview_allow_recording") is False

    def test_allow_snapshot_is_false(self, config: dict) -> None:
        assert config.get("media_preview_allow_snapshot") is False

    def test_allow_stream_is_false(self, config: dict) -> None:
        assert config.get("media_preview_allow_stream") is False

    def test_production_allowed_is_false(self, config: dict) -> None:
        assert config.get("production_allowed") is False

    def test_local_only_is_true(self, config: dict) -> None:
        assert config.get("media_preview_local_only") is True

    def test_intended_use_is_local_calibration(self, config: dict) -> None:
        assert config.get("intended_use") == "local_calibration_only"


# ─────────────────────────────────────────────────────────────────────────────
# Raw endpoint dokümentasyonu
# ─────────────────────────────────────────────────────────────────────────────


class TestRawEndpointDocumentation:
    """MEDIA_PREVIEW_POLICY.md raw endpoint yasağını belgelediğini doğrular."""

    @pytest.mark.parametrize("endpoint", [
        "/camera/frame",
        "/camera/snapshot",
        "/camera/stream",
        "/loop/frame",
        "/loop/snapshot",
        "/loop/stream",
    ])
    def test_raw_endpoint_documented_in_policy(self, endpoint: str) -> None:
        content = _read("MEDIA_PREVIEW_POLICY.md")
        assert endpoint in content, (
            f"MEDIA_PREVIEW_POLICY.md raw endpoint'i belgelemiyor: {endpoint}"
        )
