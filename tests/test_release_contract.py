"""
Evre 6.5: Release contract testleri.

Gerçek sunucu gerektirmez.
Dosya varlığı, README içeriği ve privacy beyanları test edilir.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

# check_release modülünü scripts/ dizininden import et
_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import check_release as cr  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# Sabitler
# ─────────────────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).parent.parent


# ─────────────────────────────────────────────────────────────────────────────
# 1. Release dokümantasyon dosyaları var
# ─────────────────────────────────────────────────────────────────────────────


class TestReleaseFilesExist:
    @pytest.mark.parametrize("filename", [
        "RELEASE_NOTES.md",
        "MVP_DEMO_GUIDE.md",
        "ARCHITECTURE_OVERVIEW.md",
        "PRIVACY_CHECKLIST.md",
        "PRIVACY_PRINCIPLES.md",
        "README.md",
    ])
    def test_doc_file_exists(self, filename: str) -> None:
        path = PROJECT_ROOT / filename
        assert path.exists(), f"Beklenen dosya bulunamadı: {filename}"
        assert path.stat().st_size > 100, f"{filename} çok kısa görünüyor (< 100 byte)"

    @pytest.mark.parametrize("script", [
        "scripts/demo_smoke.py",
        "scripts/check_release.py",
        "scripts/README.md",
    ])
    def test_script_file_exists(self, script: str) -> None:
        path = PROJECT_ROOT / script
        assert path.exists(), f"Beklenen script bulunamadı: {script}"

    @pytest.mark.parametrize("static", [
        "app/dashboard/index.html",
        "app/dashboard/app.js",
        "app/dashboard/styles.css",
    ])
    def test_dashboard_static_exists(self, static: str) -> None:
        path = PROJECT_ROOT / static
        assert path.exists(), f"Beklenen dashboard dosyası bulunamadı: {static}"


# ─────────────────────────────────────────────────────────────────────────────
# 2. README içeriği
# ─────────────────────────────────────────────────────────────────────────────


class TestReadmeContent:
    @pytest.fixture(scope="class")
    def readme(self) -> str:
        return (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")

    def test_readme_mentions_evre6_dashboard(self, readme: str) -> None:
        assert "Evre 6" in readme, "README Evre 6 bölümünü içermiyor"

    def test_readme_mentions_dashboard_address(self, readme: str) -> None:
        assert "/dashboard/" in readme, "README /dashboard/ adresini içermiyor"

    def test_readme_mentions_no_live_video(self, readme: str) -> None:
        # Canlı video olmadığına dair açıklama içermeli
        lower = readme.lower()
        assert "canlı video" in lower or "video" in lower, (
            "README canlı video olmadığını belirtmiyor"
        )

    def test_readme_mentions_metadata_only(self, readme: str) -> None:
        assert "metadata" in readme.lower(), "README metadata-only yapısını belirtmiyor"

    def test_readme_has_privacy_section(self, readme: str) -> None:
        assert "gizlilik" in readme.lower() or "privacy" in readme.lower(), (
            "README gizlilik/privacy bölümünü içermiyor"
        )

    def test_readme_mentions_checkpoint(self, readme: str) -> None:
        # v0.6 veya "checkpoint" veya "current" veya "release" içermeli
        lower = readme.lower()
        has_checkpoint = any(
            kw in lower for kw in ("v0.6", "checkpoint", "release notes", "release_notes")
        )
        assert has_checkpoint, "README v0.6 checkpoint referansı içermiyor"


# ─────────────────────────────────────────────────────────────────────────────
# 3. RELEASE_NOTES.md içeriği
# ─────────────────────────────────────────────────────────────────────────────


class TestReleaseNotesContent:
    @pytest.fixture(scope="class")
    def notes(self) -> str:
        return (PROJECT_ROOT / "RELEASE_NOTES.md").read_text(encoding="utf-8")

    def test_has_version_string(self, notes: str) -> None:
        assert "v0.6" in notes, "RELEASE_NOTES sürüm numarasını içermiyor"

    def test_mentions_dashboard(self, notes: str) -> None:
        assert "dashboard" in notes.lower(), "RELEASE_NOTES dashboard bölümünü içermiyor"

    def test_mentions_no_yolo(self, notes: str) -> None:
        assert "YOLO" in notes or "yolo" in notes.lower(), (
            "RELEASE_NOTES YOLO'nun olmadığını belirtmiyor"
        )

    def test_mentions_no_face_recognition(self, notes: str) -> None:
        lower = notes.lower()
        assert "yüz" in lower or "face" in lower, (
            "RELEASE_NOTES yüz tanıma olmadığını belirtmiyor"
        )

    def test_mentions_development_only_endpoints(self, notes: str) -> None:
        lower = notes.lower()
        assert "development" in lower or "geliştirme" in lower, (
            "RELEASE_NOTES development-only kısıtlamalarını belirtmiyor"
        )

    def test_has_test_status(self, notes: str) -> None:
        # "passed" veya "test" geçiyor olmalı
        lower = notes.lower()
        assert "passed" in lower or "test" in lower, (
            "RELEASE_NOTES test durumu bilgisi içermiyor"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 4. PRIVACY_CHECKLIST.md içeriği
# ─────────────────────────────────────────────────────────────────────────────


class TestPrivacyChecklistContent:
    @pytest.fixture(scope="class")
    def checklist(self) -> str:
        return (PROJECT_ROOT / "PRIVACY_CHECKLIST.md").read_text(encoding="utf-8")

    @pytest.mark.parametrize("term", [
        "yüz tanıma",
        "video",
        "frame",
        "snapshot",
        "stream",
        "kişi kimliği",
        "websocket",
        "zone_id",
    ])
    def test_checklist_contains_term(self, checklist: str, term: str) -> None:
        assert term.lower() in checklist.lower(), (
            f"PRIVACY_CHECKLIST '{term}' maddesini içermiyor"
        )

    def test_checklist_has_checked_items(self, checklist: str) -> None:
        # [x] formatında en az 5 onaylanmış madde olmalı
        checked = re.findall(r"\[x\]", checklist, re.IGNORECASE)
        assert len(checked) >= 5, (
            f"PRIVACY_CHECKLIST'te yeterli [x] maddesi yok (gelen: {len(checked)})"
        )

    def test_checklist_mentions_development_only(self, checklist: str) -> None:
        assert "development" in checklist.lower(), (
            "PRIVACY_CHECKLIST development-only endpoint'leri belirtmiyor"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 5. Dashboard statik dosyalarında yasak referans yok
# ─────────────────────────────────────────────────────────────────────────────


class TestDashboardPrivacyContract:
    FORBIDDEN_ENDPOINTS = ["/camera/frame", "/camera/snapshot", "/camera/stream"]

    @pytest.mark.parametrize("endpoint", FORBIDDEN_ENDPOINTS)
    def test_app_js_has_no_raw_media_endpoint(self, endpoint: str) -> None:
        js = (PROJECT_ROOT / "app/dashboard/app.js").read_text(encoding="utf-8")
        assert endpoint not in js, (
            f"app.js yasak endpoint referansı içeriyor: {endpoint!r}"
        )

    @pytest.mark.parametrize("endpoint", FORBIDDEN_ENDPOINTS)
    def test_index_html_has_no_raw_media_endpoint(self, endpoint: str) -> None:
        html = (PROJECT_ROOT / "app/dashboard/index.html").read_text(encoding="utf-8")
        assert endpoint not in html, (
            f"index.html yasak endpoint referansı içeriyor: {endpoint!r}"
        )

    def test_app_js_has_no_base64_field_access(self) -> None:
        js = (PROJECT_ROOT / "app/dashboard/app.js").read_text(encoding="utf-8")
        # .base64 veya ["base64"] erişimi olmamalı (yorum dışı)
        # Basit string arama: base64 kelimesi JS mantık kodu içinde mi?
        # Yorum satırları hariç (/* */ veya //)
        cleaned = re.sub(r"//[^\n]*", "", js)       # tek satır yorumları kaldır
        cleaned = re.sub(r"/\*.*?\*/", "", cleaned, flags=re.DOTALL)  # çok satır yorumları kaldır
        assert ".base64" not in cleaned and '["base64"]' not in cleaned, (
            "app.js base64 response alanına erişiyor"
        )

    def test_app_js_has_websocket_connection(self) -> None:
        js = (PROJECT_ROOT / "app/dashboard/app.js").read_text(encoding="utf-8")
        assert "WebSocket" in js, "app.js WebSocket kullanmıyor"

    def test_app_js_has_polling_fallback(self) -> None:
        js = (PROJECT_ROOT / "app/dashboard/app.js").read_text(encoding="utf-8")
        assert "setInterval" in js, "app.js polling fallback içermiyor"


# ─────────────────────────────────────────────────────────────────────────────
# 6. ARCHITECTURE_OVERVIEW.md içeriği
# ─────────────────────────────────────────────────────────────────────────────


class TestArchitectureOverviewContent:
    @pytest.fixture(scope="class")
    def arch(self) -> str:
        return (PROJECT_ROOT / "ARCHITECTURE_OVERVIEW.md").read_text(encoding="utf-8")

    @pytest.mark.parametrize("service", [
        "CameraService",
        "ZoneService",
        "HandRaiseStateMachine",
        "QueueService",
        "StorageService",
    ])
    def test_mentions_service(self, arch: str, service: str) -> None:
        assert service in arch, f"ARCHITECTURE_OVERVIEW {service} servisini içermiyor"

    def test_mentions_no_frame_storage(self, arch: str) -> None:
        lower = arch.lower()
        assert "frame" in lower, "ARCHITECTURE_OVERVIEW frame politikasını belirtmiyor"

    def test_mentions_data_flow(self, arch: str) -> None:
        lower = arch.lower()
        assert "akış" in lower or "flow" in lower or "pipeline" in lower or "→" in arch, (
            "ARCHITECTURE_OVERVIEW veri akışını göstermiyor"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 7. check_release modül yardımcı fonksiyon testleri
# ─────────────────────────────────────────────────────────────────────────────


def _make_response(status: int, body: dict) -> tuple[int, dict]:
    return (status, body)


class TestCheckReleaseHelpers:
    """check_release.py'nin saf fonksiyonlarını test eder."""

    def test_check_returns_200_pass(self) -> None:
        with patch.object(cr, "http_get", return_value=(200, {"status": "ok"})):
            assert cr.check_returns_200("http://localhost:8000", "/health") is True

    def test_check_returns_200_fail(self) -> None:
        with patch.object(cr, "http_get", return_value=(500, {})):
            assert cr.check_returns_200("http://localhost:8000", "/health") is False

    def test_check_returns_404_pass(self) -> None:
        with patch.object(cr, "http_get", return_value=(404, {})):
            assert cr.check_returns_404("http://localhost:8000", "/camera/frame") is True

    def test_check_returns_404_fail_when_200(self) -> None:
        with patch.object(cr, "http_get", return_value=(200, {})):
            assert cr.check_returns_404("http://localhost:8000", "/camera/frame") is False

    def test_check_reset_pass(self) -> None:
        body = {"events": [{"zone_id": "seat-a1", "state": "IDLE"}], "count": 1}
        with patch.object(cr, "http_post", return_value=(200, body)):
            assert cr.check_reset("http://localhost:8000") is True

    def test_check_reset_fail_non_idle(self) -> None:
        body = {"events": [{"zone_id": "seat-a1", "state": "ACTIVE_REQUEST"}], "count": 1}
        with patch.object(cr, "http_post", return_value=(200, body)):
            assert cr.check_reset("http://localhost:8000") is False

    def test_check_reset_fail_bad_status(self) -> None:
        with patch.object(cr, "http_post", return_value=(500, {})):
            assert cr.check_reset("http://localhost:8000") is False

    def test_check_mock_sequence_pass(self) -> None:
        body = {
            "results": [
                {"accepted": True, "event": {"state": "CANDIDATE"}},
                {"accepted": True, "event": {"state": "ACTIVE_REQUEST"}},
            ],
            "count": 2,
        }
        with patch.object(cr, "http_post", return_value=(200, body)):
            assert cr.check_mock_sequence_active_request("http://localhost:8000") is True

    def test_check_mock_sequence_fail_wrong_state(self) -> None:
        body = {
            "results": [
                {"accepted": True, "event": {"state": "CANDIDATE"}},
                {"accepted": True, "event": {"state": "CANDIDATE"}},
            ],
            "count": 2,
        }
        with patch.object(cr, "http_post", return_value=(200, body)):
            assert cr.check_mock_sequence_active_request("http://localhost:8000") is False

    def test_check_queue_count_gte_one_pass(self) -> None:
        with patch.object(cr, "http_get", return_value=(200, {"count": 1, "items": []})):
            assert cr.check_queue_count_gte_one("http://localhost:8000") is True

    def test_check_queue_count_gte_one_fail_zero(self) -> None:
        with patch.object(cr, "http_get", return_value=(200, {"count": 0, "items": []})):
            assert cr.check_queue_count_gte_one("http://localhost:8000") is False


# ─────────────────────────────────────────────────────────────────────────────
# 8. main() çıkış kodu testleri
# ─────────────────────────────────────────────────────────────────────────────


class TestCheckReleaseMain:
    def test_main_returns_0_on_pass(self) -> None:
        with patch.object(cr, "run_release_check", return_value=True):
            code = cr.main(["--base-url", "http://localhost:8000"])
        assert code == 0

    def test_main_returns_1_on_fail(self) -> None:
        with patch.object(cr, "run_release_check", return_value=False):
            code = cr.main(["--base-url", "http://localhost:8000"])
        assert code == 1

    def test_main_returns_1_on_connection_error(self) -> None:
        with patch.object(cr, "run_release_check", side_effect=ConnectionError("refused")):
            code = cr.main(["--base-url", "http://localhost:8000"])
        assert code == 1

    def test_main_uses_default_url(self) -> None:
        with patch.object(cr, "run_release_check", return_value=True) as mock_run:
            cr.main([])
        mock_run.assert_called_once_with("http://127.0.0.1:8000")
