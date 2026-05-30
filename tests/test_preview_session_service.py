"""
tests/test_preview_session_service.py
=====================================
Evre 9D – PreviewSessionService birim testleri.

Token değeri bu serviste asla saklanmaz ve döndürülmez.
Sadece kısa ömürlü session_id'ler yönetilir.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from app.services.preview_session_service import PreviewSession, PreviewSessionService


# ─────────────────────────────────────────────────────────────────────────────
# create_session
# ─────────────────────────────────────────────────────────────────────────────


class TestCreateSession:
    def test_returns_preview_session(self) -> None:
        svc = PreviewSessionService()
        session = svc.create_session("127.0.0.1")
        assert isinstance(session, PreviewSession)

    def test_session_id_is_non_empty_string(self) -> None:
        svc = PreviewSessionService()
        session = svc.create_session("127.0.0.1")
        assert isinstance(session.session_id, str)
        assert len(session.session_id) > 0

    def test_session_id_minimum_length(self) -> None:
        """secrets.token_urlsafe(32) üretir — en az 16 karakter."""
        svc = PreviewSessionService()
        session = svc.create_session("127.0.0.1")
        assert len(session.session_id) >= 16

    def test_session_ids_are_unique(self) -> None:
        svc = PreviewSessionService()
        ids = {svc.create_session("127.0.0.1").session_id for _ in range(20)}
        assert len(ids) == 20, "Her session_id benzersiz olmalı"

    def test_client_host_stored(self) -> None:
        svc = PreviewSessionService()
        session = svc.create_session("192.168.1.1")
        assert session.client_host == "192.168.1.1"

    def test_expires_at_after_created_at(self) -> None:
        svc = PreviewSessionService()
        session = svc.create_session("127.0.0.1")
        assert session.expires_at > session.created_at

    def test_default_ttl_applied(self) -> None:
        svc = PreviewSessionService(ttl_seconds=60)
        session = svc.create_session("127.0.0.1")
        ttl = session.expires_at - session.created_at
        assert 59 <= ttl <= 61

    def test_custom_ttl_applied(self) -> None:
        svc = PreviewSessionService()
        session = svc.create_session("127.0.0.1", ttl_seconds=30)
        ttl = session.expires_at - session.created_at
        assert 29 <= ttl <= 31

    def test_not_revoked_by_default(self) -> None:
        svc = PreviewSessionService()
        session = svc.create_session("127.0.0.1")
        assert session.revoked is False

    def test_session_added_to_store(self) -> None:
        svc = PreviewSessionService()
        assert svc.session_count() == 0
        svc.create_session("127.0.0.1")
        assert svc.session_count() == 1

    def test_multiple_sessions_created(self) -> None:
        svc = PreviewSessionService()
        for _ in range(5):
            svc.create_session("127.0.0.1")
        assert svc.session_count() == 5

    def test_session_is_frozen_dataclass(self) -> None:
        """PreviewSession değiştirilemez olmalı."""
        svc = PreviewSessionService()
        session = svc.create_session("127.0.0.1")
        with pytest.raises((TypeError, AttributeError)):
            session.session_id = "hacked"  # type: ignore[misc]


# ─────────────────────────────────────────────────────────────────────────────
# validate_session
# ─────────────────────────────────────────────────────────────────────────────


class TestValidateSession:
    def test_valid_session_returns_true(self) -> None:
        svc = PreviewSessionService(ttl_seconds=120)
        session = svc.create_session("127.0.0.1")
        assert svc.validate_session(session.session_id, "127.0.0.1") is True

    def test_unknown_session_id_returns_false(self) -> None:
        svc = PreviewSessionService()
        assert svc.validate_session("nonexistent-id-xyz", "127.0.0.1") is False

    def test_empty_session_id_returns_false(self) -> None:
        svc = PreviewSessionService()
        assert svc.validate_session("", "127.0.0.1") is False

    def test_wrong_client_host_returns_false(self) -> None:
        svc = PreviewSessionService(ttl_seconds=120)
        session = svc.create_session("127.0.0.1")
        assert svc.validate_session(session.session_id, "10.0.0.1") is False

    def test_expired_session_returns_false(self) -> None:
        svc = PreviewSessionService(ttl_seconds=1)
        session = svc.create_session("127.0.0.1")
        with patch("app.services.preview_session_service.time") as mock_time:
            mock_time.monotonic.return_value = session.expires_at + 1.0
            result = svc.validate_session(session.session_id, "127.0.0.1")
        assert result is False

    def test_revoked_session_returns_false(self) -> None:
        svc = PreviewSessionService(ttl_seconds=120)
        session = svc.create_session("127.0.0.1")
        svc.revoke_session(session.session_id)
        assert svc.validate_session(session.session_id, "127.0.0.1") is False

    def test_valid_after_expiry_boundary(self) -> None:
        """expires_at tam anında geçersiz sayılmalı (>= kontrol)."""
        svc = PreviewSessionService(ttl_seconds=120)
        session = svc.create_session("127.0.0.1")
        with patch("app.services.preview_session_service.time") as mock_time:
            # tam sınır: expires_at + 0.001 → geçersiz
            mock_time.monotonic.return_value = session.expires_at + 0.001
            result = svc.validate_session(session.session_id, "127.0.0.1")
        assert result is False


# ─────────────────────────────────────────────────────────────────────────────
# revoke_session
# ─────────────────────────────────────────────────────────────────────────────


class TestRevokeSession:
    def test_revoke_existing_session_returns_true(self) -> None:
        svc = PreviewSessionService(ttl_seconds=120)
        session = svc.create_session("127.0.0.1")
        assert svc.revoke_session(session.session_id) is True

    def test_revoke_nonexistent_returns_false(self) -> None:
        svc = PreviewSessionService()
        assert svc.revoke_session("no-such-session") is False

    def test_revoked_session_fails_validation(self) -> None:
        svc = PreviewSessionService(ttl_seconds=120)
        session = svc.create_session("127.0.0.1")
        svc.revoke_session(session.session_id)
        assert svc.validate_session(session.session_id, "127.0.0.1") is False

    def test_revoke_idempotent(self) -> None:
        """İki kez revoke etmek hata vermemeli."""
        svc = PreviewSessionService(ttl_seconds=120)
        session = svc.create_session("127.0.0.1")
        assert svc.revoke_session(session.session_id) is True
        assert svc.revoke_session(session.session_id) is True  # already revoked, still True


# ─────────────────────────────────────────────────────────────────────────────
# cleanup_expired
# ─────────────────────────────────────────────────────────────────────────────


class TestCleanupExpired:
    def test_cleanup_removes_expired_session(self) -> None:
        svc = PreviewSessionService(ttl_seconds=1)
        session = svc.create_session("127.0.0.1")
        with patch("app.services.preview_session_service.time") as mock_time:
            mock_time.monotonic.return_value = session.expires_at + 1.0
            removed = svc.cleanup_expired()
        assert removed == 1
        assert svc.session_count() == 0

    def test_cleanup_removes_revoked_session(self) -> None:
        svc = PreviewSessionService(ttl_seconds=120)
        session = svc.create_session("127.0.0.1")
        svc.revoke_session(session.session_id)
        removed = svc.cleanup_expired()
        assert removed == 1
        assert svc.session_count() == 0

    def test_cleanup_keeps_valid_session(self) -> None:
        svc = PreviewSessionService(ttl_seconds=120)
        svc.create_session("127.0.0.1")
        removed = svc.cleanup_expired()
        assert removed == 0
        assert svc.session_count() == 1

    def test_cleanup_returns_zero_on_empty(self) -> None:
        svc = PreviewSessionService()
        assert svc.cleanup_expired() == 0

    def test_cleanup_mixed(self) -> None:
        """Karışık: 2 geçerli, 1 süresi dolmuş, 1 revoked → 2 silinir."""
        svc = PreviewSessionService(ttl_seconds=120)
        _v1 = svc.create_session("127.0.0.1")
        _v2 = svc.create_session("127.0.0.1")
        expired = svc.create_session("127.0.0.1", ttl_seconds=1)
        revoked = svc.create_session("127.0.0.1")
        svc.revoke_session(revoked.session_id)

        with patch("app.services.preview_session_service.time") as mock_time:
            # sadece expired.expires_at'i geçecek kadar zaman ilerlet
            mock_time.monotonic.return_value = expired.expires_at + 1.0
            removed = svc.cleanup_expired()

        assert removed == 2  # expired + revoked
        assert svc.session_count() == 2  # v1, v2 kaldı


# ─────────────────────────────────────────────────────────────────────────────
# expires_in_seconds
# ─────────────────────────────────────────────────────────────────────────────


class TestExpiresInSeconds:
    def test_returns_positive_int(self) -> None:
        svc = PreviewSessionService(ttl_seconds=120)
        session = svc.create_session("127.0.0.1")
        remaining = svc.expires_in_seconds(session)
        assert isinstance(remaining, int)
        assert 0 < remaining <= 120

    def test_returns_zero_when_expired(self) -> None:
        svc = PreviewSessionService(ttl_seconds=1)
        session = svc.create_session("127.0.0.1")
        with patch("app.services.preview_session_service.time") as mock_time:
            mock_time.monotonic.return_value = session.expires_at + 10.0
            result = svc.expires_in_seconds(session)
        assert result == 0


# ─────────────────────────────────────────────────────────────────────────────
# session_count
# ─────────────────────────────────────────────────────────────────────────────


class TestSessionCount:
    def test_starts_at_zero(self) -> None:
        svc = PreviewSessionService()
        assert svc.session_count() == 0

    def test_increments_on_create(self) -> None:
        svc = PreviewSessionService()
        svc.create_session("127.0.0.1")
        svc.create_session("127.0.0.1")
        assert svc.session_count() == 2

    def test_revoked_included_until_cleanup(self) -> None:
        svc = PreviewSessionService(ttl_seconds=120)
        s = svc.create_session("127.0.0.1")
        svc.revoke_session(s.session_id)
        # revoked ama cleanup çağrılmadı
        assert svc.session_count() == 1
        svc.cleanup_expired()
        assert svc.session_count() == 0


# ─────────────────────────────────────────────────────────────────────────────
# refresh_session
# ─────────────────────────────────────────────────────────────────────────────


class TestRefreshSession:
    def test_refresh_valid_session_extends_ttl(self) -> None:
        svc = PreviewSessionService(ttl_seconds=60)
        session = svc.create_session("127.0.0.1")
        original_expires_at = session.expires_at

        # Time moves forward by 10s, then we refresh
        with patch("app.services.preview_session_service.time") as mock_time:
            mock_time.monotonic.return_value = session.created_at + 10.0
            updated = svc.refresh_session(session.session_id, "127.0.0.1")

            assert updated is not None
            assert updated.session_id == session.session_id
            # TTL should be extended to now + 60s
            assert updated.expires_at == session.created_at + 10.0 + 60.0
            assert updated.expires_at > original_expires_at

    def test_refresh_unknown_session_returns_none(self) -> None:
        svc = PreviewSessionService()
        assert svc.refresh_session("unknown-id", "127.0.0.1") is None

    def test_refresh_expired_session_returns_none(self) -> None:
        svc = PreviewSessionService(ttl_seconds=5)
        session = svc.create_session("127.0.0.1")

        with patch("app.services.preview_session_service.time") as mock_time:
            mock_time.monotonic.return_value = session.expires_at + 1.0
            assert svc.refresh_session(session.session_id, "127.0.0.1") is None

    def test_refresh_revoked_session_returns_none(self) -> None:
        svc = PreviewSessionService(ttl_seconds=60)
        session = svc.create_session("127.0.0.1")
        svc.revoke_session(session.session_id)
        assert svc.refresh_session(session.session_id, "127.0.0.1") is None

    def test_refresh_wrong_client_host_returns_none(self) -> None:
        svc = PreviewSessionService(ttl_seconds=60)
        session = svc.create_session("127.0.0.1")
        assert svc.refresh_session(session.session_id, "10.0.0.1") is None


# ─────────────────────────────────────────────────────────────────────────────
# remaining_seconds
# ─────────────────────────────────────────────────────────────────────────────


class TestRemainingSeconds:
    def test_remaining_returns_correct_seconds(self) -> None:
        svc = PreviewSessionService(ttl_seconds=60)
        session = svc.create_session("127.0.0.1")
        
        with patch("app.services.preview_session_service.time") as mock_time:
            mock_time.monotonic.return_value = session.created_at + 15.6
            assert svc.remaining_seconds(session.session_id) == 44

    def test_remaining_returns_zero_when_expired(self) -> None:
        svc = PreviewSessionService(ttl_seconds=10)
        session = svc.create_session("127.0.0.1")

        with patch("app.services.preview_session_service.time") as mock_time:
            mock_time.monotonic.return_value = session.expires_at + 1.0
            assert svc.remaining_seconds(session.session_id) == 0

    def test_remaining_returns_zero_when_revoked(self) -> None:
        svc = PreviewSessionService(ttl_seconds=60)
        session = svc.create_session("127.0.0.1")
        svc.revoke_session(session.session_id)
        assert svc.remaining_seconds(session.session_id) == 0

    def test_remaining_returns_zero_when_unknown(self) -> None:
        svc = PreviewSessionService()
        assert svc.remaining_seconds("unknown-id") == 0


# ─────────────────────────────────────────────────────────────────────────────
# revoke_all_for_client
# ─────────────────────────────────────────────────────────────────────────────


class TestRevokeAllForClient:
    def test_revoke_all_revokes_matching_client(self) -> None:
        svc = PreviewSessionService(ttl_seconds=60)
        s1 = svc.create_session("127.0.0.1")
        s2 = svc.create_session("127.0.0.1")
        s3 = svc.create_session("192.168.1.1")

        revoked_count = svc.revoke_all_for_client("127.0.0.1")
        assert revoked_count == 2
        assert svc.validate_session(s1.session_id, "127.0.0.1") is False
        assert svc.validate_session(s2.session_id, "127.0.0.1") is False
        assert svc.validate_session(s3.session_id, "192.168.1.1") is True

    def test_revoke_all_skips_already_revoked(self) -> None:
        svc = PreviewSessionService(ttl_seconds=60)
        s1 = svc.create_session("127.0.0.1")
        svc.revoke_session(s1.session_id)

        revoked_count = svc.revoke_all_for_client("127.0.0.1")
        assert revoked_count == 0


# ─────────────────────────────────────────────────────────────────────────────
# list_active_metadata
# ─────────────────────────────────────────────────────────────────────────────


class TestListActiveMetadata:
    def test_list_active_excludes_revoked_and_expired(self) -> None:
        svc = PreviewSessionService(ttl_seconds=60)
        s1 = svc.create_session("127.0.0.1")
        s2 = svc.create_session("127.0.0.1")
        s3 = svc.create_session("192.168.1.1")

        svc.revoke_session(s2.session_id)

        with patch("app.services.preview_session_service.time") as mock_time:
            mock_time.monotonic.return_value = s1.created_at + 10.0
            meta = svc.list_active_metadata()

        assert len(meta) == 2
        
        for item in meta:
            assert len(item["session_id_masked"]) == 9
            assert item["session_id_masked"].endswith("…")
            assert item["revoked"] is False
            assert "token" not in item
            assert item["client_host"] in {"local", "non-local"}

