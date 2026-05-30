"""
Evre 6: Dashboard static dosya testleri.

- /dashboard/ 200 döner
- index.html temel elementleri içerir
- app.js ve styles.css erişilebilir
- Yasak raw endpoint referansları yok (/camera/frame, /camera/snapshot, /camera/stream)
- Yasaklı response alanı beklentisi yok (frame, image, video, base64, snapshot, stream)
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture(scope="module")
def client():
    with TestClient(create_app()) as c:
        yield c


# ── Static file serving ───────────────────────────────────────────────────────


def test_dashboard_index_returns_200(client: TestClient) -> None:
    resp = client.get("/dashboard/")
    assert resp.status_code == 200


def test_dashboard_index_content_type_is_html(client: TestClient) -> None:
    resp = client.get("/dashboard/")
    assert "text/html" in resp.headers.get("content-type", "")


def test_dashboard_app_js_returns_200(client: TestClient) -> None:
    resp = client.get("/dashboard/app.js")
    assert resp.status_code == 200


def test_dashboard_styles_css_returns_200(client: TestClient) -> None:
    resp = client.get("/dashboard/styles.css")
    assert resp.status_code == 200


# ── HTML structure ────────────────────────────────────────────────────────────


def test_index_html_has_title(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert "<title>" in html
    assert "RaiseTrack" in html


def test_index_html_has_queue_element(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    # Canlı sıra listesi render edilen element
    assert 'id="queue-list"' in html


def test_index_html_has_zone_grid_element(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="zone-grid"' in html


def test_index_html_has_event_log_element(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="event-log"' in html


def test_index_html_has_mock_demo_button(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="btn-mock-demo"' in html


def test_index_html_has_reset_button(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="btn-reset"' in html


def test_index_html_has_refresh_button(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="btn-refresh"' in html


def test_index_html_references_app_js(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert "app.js" in html


def test_index_html_references_styles_css(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert "styles.css" in html


def test_index_html_has_health_status_element(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="health-badge"' in html or 'id="val-health"' in html


def test_index_html_has_privacy_indicator(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert "metadata" in html.lower() or "privacy" in html.lower()


def test_index_html_has_turkish_dashboard_headings(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    for text in [
        "Sistem Durumu",
        "Canlı Söz Sırası",
        "Bölge Haritası",
        "Canlı Demo Akışı",
        "Görüntü Önizleme Yetkisi",
        "Kalibrasyon Durumu",
        "İşlem Günlüğü",
    ]:
        assert text in html


def test_index_html_no_old_english_button_text(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    for text in [
        "Start Loop",
        "Stop Loop",
        "Tick Once",
        "Reset State",
        "Run Mock Demo",
        ">Assign<",
        ">Served<",
    ]:
        assert text not in html


def test_app_js_has_turkish_state_and_reason_mappers() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    for text in [
        "Söz İsteği Aktif",
        "Söz Hakkı Atandı",
        "Söz Hakkı Tamamlandı",
        "El algılanmadı",
        "Kamera çalışmıyor",
        "El algılama modeli bağlı değil",
    ]:
        assert text in js


def test_index_html_has_calibration_status_box(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="calibration-loaded"' in html
    assert 'id="calibration-point-count"' in html
    assert 'id="calibration-homography"' in html
    assert 'id="calibration-homography-ready"' in html
    assert 'id="calibration-pipeline-mapping"' in html
    assert 'id="calibration-last-mapping-method"' in html
    assert 'id="calibration-method"' in html
    assert 'id="calibration-error-mean"' in html
    assert 'id="calibration-error-max"' in html
    assert 'id="calibration-privacy"' in html


def test_calibration_status_box_is_metadata_only_text() -> None:
    html = open("app/dashboard/index.html", encoding="utf-8").read()
    start = html.find('<section class="calibration-status"')
    end = html.find("</section>", start)
    assert start != -1 and end != -1
    snippet = html[start:end].lower()
    assert "video" not in snippet
    assert "frame" not in snippet
    assert "base64" not in snippet


def test_calibration_homography_status_texts_present() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    for text in ["Kapalı", "Açık", "Evet", "Hayır", "Identity", "Scale", "Homography"]:
        assert text in js


def test_index_html_has_demo_status_section(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert "Demo Durumu" in html
    assert 'id="demo-ready"' in html
    assert 'id="demo-queue-count"' in html
    assert 'id="demo-calibration-loaded"' in html
    assert 'id="demo-homography-ready"' in html
    assert 'id="demo-preview-policy"' in html
    assert 'id="demo-security-check"' in html
    assert 'id="demo-raw-policy"' in html


def test_index_html_has_demo_report_section(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert "Demo Raporunu Oluştur" in html
    assert "Markdown Raporu Kopyala/Görüntüle" in html
    assert 'id="btn-demo-status-refresh"' in html
    assert 'id="btn-demo-report-generate"' in html
    assert 'id="btn-demo-report-markdown"' in html
    assert 'id="demo-report-preview"' in html


def test_demo_report_warning_is_metadata_only() -> None:
    html = open("app/dashboard/index.html", encoding="utf-8").read().lower()
    assert "anonim metadata" in html
    assert "görüntü" in html
    assert "kişi kimliği" in html


def test_index_html_has_release_candidate_footer_texts(client: TestClient) -> None:
    html = open("app/dashboard/index.html", encoding="utf-8").read()
    assert "RaiseTrack AI v1.0.0-rc2" in html
    assert "Metadata-only demo mode" in html
    assert "Yüz tanıma yok" in html
    assert "Kişi kimliği yok" in html


# ── Privacy / security: NO forbidden raw-media endpoint references ────────────

FORBIDDEN_ENDPOINTS = [
    "/camera/frame",
    "/camera/snapshot",
    "/camera/stream",
    "/loop/frame",
    "/loop/snapshot",
    "/loop/stream",
]


@pytest.mark.parametrize("endpoint", FORBIDDEN_ENDPOINTS)
def test_app_js_has_no_forbidden_endpoint(endpoint: str) -> None:
    js = open(
        "app/dashboard/app.js", encoding="utf-8"
    ).read()
    assert endpoint not in js, (
        f"app.js should NOT reference {endpoint!r} (raw media endpoint)"
    )


@pytest.mark.parametrize("endpoint", FORBIDDEN_ENDPOINTS)
def test_index_html_has_no_forbidden_endpoint(endpoint: str) -> None:
    html = open(
        "app/dashboard/index.html", encoding="utf-8"
    ).read()
    assert endpoint not in html, (
        f"index.html should NOT reference {endpoint!r}"
    )


# ── Privacy / security: NO forbidden response field rendering ─────────────────
#
# The dashboard must never attempt to render frame / image / video / base64
# response fields from the API.  We scan for patterns like:
#   resp.frame    data.image    payload.base64   entry.snapshot
#
# Note: plain prose like "// no video" or HTML text is acceptable –
# we only check for JS property accessor patterns.

_ACCESSOR_RE = re.compile(
    r"\b(?:resp|data|payload|entry|result|item|json|obj|snap|event|ev)"
    r"\s*(?:\.\[?|\?\.\[?)['\"]?"
    r"(?:frame|image|base64|snapshot|stream|video)\b",
    re.IGNORECASE,
)

_FORBIDDEN_API_FIELDS = ["frame", "base64", "snapshot"]


def test_app_js_has_no_raw_media_response_accessor() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    matches = _ACCESSOR_RE.findall(js)
    assert not matches, (
        f"app.js contains raw-media response accessor(s): {matches}"
    )


def test_app_js_has_no_fetch_of_forbidden_endpoints() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    for ep in FORBIDDEN_ENDPOINTS:
        assert ep not in js, f"app.js fetches forbidden endpoint {ep!r}"


# ── Allowed API endpoints present ─────────────────────────────────────────────

EXPECTED_ENDPOINTS = [
    "/health",
    "/zones",
    "/queue",
    "/events/summary",
    "/events/reset",
    "/events/mock-sequence",
    "/calibration/status",
    "/demo/status",
    "/demo/report",
    "/demo/report/markdown",
]


@pytest.mark.parametrize("endpoint", EXPECTED_ENDPOINTS)
def test_app_js_references_allowed_endpoint(endpoint: str) -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert endpoint in js, (
        f"app.js should reference {endpoint!r}"
    )


# ── Assign / served endpoint pattern ─────────────────────────────────────────


def test_app_js_references_assign_endpoint_pattern() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "/assign" in js, "app.js should reference the assign endpoint"


def test_app_js_references_served_endpoint_pattern() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "/served" in js, "app.js should reference the served endpoint"


# ── WebSocket ─────────────────────────────────────────────────────────────────


def test_app_js_references_websocket_path() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "/ws/events" in js, "app.js should connect to /ws/events"


def test_app_js_has_polling_fallback() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    # setInterval used for polling fallback
    assert "setInterval" in js, "app.js should have a polling fallback (setInterval)"


# ── Handshake Dashboard Integration (Evre 9B.1) ────────────────────────────────


def test_index_html_has_handshake_controls(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="preview-token-input"' in html, "index.html must have preview-token-input"
    assert 'id="preview-consent-checkbox"' in html, "index.html must have preview-consent-checkbox"
    assert 'id="btn-test-handshake"' in html, "index.html must have btn-test-handshake button"
    assert "Önizleme Yetkisini Test Et" in html, "index.html must display test button text"
    assert "Operatör Onayı" in html, "index.html must have 'Operatör Onayı' label"
    assert "Bu test görüntü göstermez. Sadece önizleme yetki kapısını kontrol eder." in html, "index.html must contain warning message"


def test_app_js_has_tr_preview_reason_mapper() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    expected_mappings = [
        "Önizleme varsayılan olarak kapalı",
        "Token gerekli",
        "Token hatalı",
        "Operatör onayı eksik",
        "Operatör onayı geçersiz",
        "Sadece yerel erişime izin verilir",
        "Önizleme yetkisi hazır",
        "Bilinmeyen durum",
    ]
    for mapping in expected_mappings:
        assert mapping in js, f"app.js must contain Turkish translation mapping for: {mapping}"


def test_app_js_does_not_log_token() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    # Ensure there is no logging statement leaking the raw token variable
    import re
    # Match any log call (logOk, logWarn, logSystem, logError, logEvent, logEntry) passing token directly
    matches = re.findall(r"\blog(?:Ok|Warn|Error|System|Event|Entry)\s*\(\s*[^)]*\btoken\b", js)
    assert not matches, f"app.js might be logging the token value: {matches}"


# ── Evre 9D: Preview Viewer session controls ─────────────────────────────────


def test_index_html_has_session_controls(client: TestClient) -> None:
    """btn-create-session, btn-start-preview, btn-stop-preview HTML'de olmalı."""
    html = client.get("/dashboard/").text
    assert 'id="btn-create-session"' in html, "index.html must have btn-create-session"
    assert 'id="btn-start-preview"' in html, "index.html must have btn-start-preview"
    assert 'id="btn-stop-preview"' in html, "index.html must have btn-stop-preview"


def test_index_html_has_preview_viewer_container(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="preview-viewer-container"' in html


def test_index_html_has_preview_live_img(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="preview-live-img"' in html


def test_index_html_has_preview_overlay_canvas(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'class="preview-stage"' in html
    assert 'id="preview-overlay-canvas"' in html
    assert "Canlı Önizleme Üst Katmanı" in html
    assert "El Kutusu" in html
    assert "Merkez Noktası" in html
    assert "Zone Alanı" in html


def test_index_html_has_overlay_status_panel(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    for element_id in [
        "overlay-status",
        "overlay-detection-status",
        "overlay-confidence",
        "overlay-mapping",
        "overlay-zone",
    ]:
        assert f'id="{element_id}"' in html
    assert "Overlay Verisi Yok" in html


def test_index_html_has_live_alignment_panel(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert "Canlı Hizalama Paneli" in html
    for element_id in [
        "alignment-preview-size",
        "alignment-source-size",
        "alignment-zone-space",
        "alignment-calibration-target",
        "alignment-mapping-method",
        "alignment-coordinate-mismatch",
        "alignment-original-center",
        "alignment-mapped-center",
        "alignment-zone-hit",
        "alignment-zone-id",
        "alignment-confidence",
        "alignment-debug-metadata",
    ]:
        assert f'id="{element_id}"' in html
    assert "Coordinate mismatch" in html


def test_index_html_has_overlay_toggle_controls(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    expected = [
        ("overlay-toggle-hand-box", "El kutusu göster"),
        ("overlay-toggle-center-point", "Merkez noktası göster"),
        ("overlay-toggle-zones", "Zone alanlarını göster"),
        ("overlay-toggle-zone-label", "Zone label göster"),
        ("overlay-toggle-mapping-line", "Mapping çizgisini göster"),
        ("overlay-toggle-debug-metadata", "Debug metadatasını göster"),
    ]
    for element_id, label in expected:
        assert f'id="{element_id}"' in html
        assert label in html


def test_index_html_has_alignment_metadata_copy_button(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="btn-copy-alignment-metadata"' in html
    assert "Hizalama metadatasını kopyala" in html


def test_index_html_has_session_status_element(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="preview-session-status"' in html


def test_index_html_preview_viewer_has_warning() -> None:
    """Önizleme alanında kayıt uyarısı olmalı."""
    html = open("app/dashboard/index.html", encoding="utf-8").read()
    assert "Kayıt alınmaz" in html or "kayıt alınmaz" in html.lower(), (
        "index.html must contain 'Kayıt alınmaz' warning in preview viewer"
    )


def test_index_html_has_session_button_text(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert "Önizleme Oturumu Oluştur" in html, (
        "index.html must display 'Önizleme Oturumu Oluştur' button text"
    )


def test_index_html_has_start_stop_button_text(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert "Önizlemeyi Başlat" in html, "index.html must display 'Önizlemeyi Başlat'"
    assert "Önizlemeyi Durdur" in html, "index.html must display 'Önizlemeyi Durdur'"


def test_index_html_no_video_tag(client: TestClient) -> None:
    """Dashboard <video> tag kullanmamalı — sadece <img> ile MJPEG gösterilir."""
    html = client.get("/dashboard/").text
    assert "<video" not in html.lower(), (
        "Dashboard must not use <video> tag — MJPEG is rendered via <img>"
    )


# ── Evre 9D: Token URL güvenliği ─────────────────────────────────────────────


def test_app_js_token_not_in_url_query() -> None:
    """Token asla URL query param olarak kullanılmamalı."""
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "?token=" not in js, "app.js must not use ?token= in URLs"
    assert "&token=" not in js, "app.js must not use &token= in URLs"


def test_app_js_uses_header_for_token() -> None:
    """Token X-RaiseTrack-Preview-Token header üzerinden gönderilmeli."""
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "X-RaiseTrack-Preview-Token" in js, (
        "app.js must send token via X-RaiseTrack-Preview-Token header"
    )


def test_app_js_session_id_in_stream_url() -> None:
    """MJPEG URL'i session_id query param kullanmalı, token değil."""
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "session_id" in js, "app.js must use session_id in MJPEG URL"
    assert "/media-preview/mjpeg" in js, "app.js must reference /media-preview/mjpeg"


def test_app_js_has_create_session_handler() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "handleCreateSession" in js or "btn-create-session" in js


def test_app_js_has_start_preview_handler() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "handleStartPreview" in js or "btn-start-preview" in js


def test_app_js_has_stop_preview_handler() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "handleStopPreview" in js or "btn-stop-preview" in js


def test_app_js_preview_session_id_variable() -> None:
    """_previewSessionId memory state var olmalı."""
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "_previewSessionId" in js, "app.js must have _previewSessionId state variable"


def test_app_js_img_src_cleared_on_stop() -> None:
    """Önizleme durdurulunca img.src temizlenmeli."""
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    # handleStopPreview içinde previewLiveImg.src = "" veya src = '' olmalı
    assert 'previewLiveImg.src = ""' in js or "previewLiveImg.src = ''" in js, (
        "handleStopPreview must clear previewLiveImg.src"
    )


def test_app_js_has_preview_overlay_helpers() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    for helper in [
        "drawPreviewOverlay",
        "clearPreviewOverlay",
        "drawHandBox",
        "drawCenterPoint",
        "drawZonePolygon",
        "drawMappingLine",
        "drawLabel",
        "scaleOverlayCoordinates",
    ]:
        assert f"function {helper}" in js


def test_app_js_has_guided_alignment_helpers() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    for helper in [
        "drawZonePolygon",
        "drawMappingLine",
        "copyAlignmentMetadata",
        "_alignmentMetadataFromState",
        "renderAlignmentPanel",
    ]:
        assert f"function {helper}" in js
    for text in ["Zone dışında", "Eşleşti", "Homografi aktif"]:
        assert text in js


def _function_body(js: str, name: str) -> str:
    start = js.find(f"function {name}")
    assert start != -1, f"{name} function missing"
    next_start = js.find("\nfunction ", start + 1)
    if next_start == -1:
        return js[start:]
    return js[start:next_start]


def test_alignment_metadata_copy_uses_safe_whitelist() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    metadata_body = _function_body(js, "_alignmentMetadataFromState")
    copy_body = _function_body(js, "copyAlignmentMetadata")

    for field in [
        "original_x",
        "original_y",
        "mapped_x",
        "mapped_y",
        "zone_id",
        "mapping_method",
        "homography_ready",
        "coordinate_space_mismatch",
        "confidence",
    ]:
        assert field in metadata_body

    for forbidden in [
        "frame",
        "image",
        "video",
        "base64",
        "token",
        "session_id",
        "client_host",
        "ip_address",
    ]:
        assert forbidden not in metadata_body.lower()
        assert forbidden not in copy_body.lower()
    assert "clipboard.writeText" in copy_body


def test_app_js_preview_overlay_security_guards() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "toDataURL" not in js
    assert "getImageData" not in js
    assert "createObjectURL" not in js
    assert "download" not in js.lower()
    assert ".download" not in js
    assert "screenshot" not in js.lower()
    assert "?token=" not in js
    assert "&token=" not in js


def test_app_js_overlay_uses_loop_status_source() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "_latestOverlayFromLoopStatus" in js
    assert "last_results" in js
    assert "item?.overlay" in js
    assert "Overlay Aktif" in js
    assert "Overlay Verisi Yok" in js
    assert "El algılandı" in js
    assert "El tanımlı bölge dışında" in js


# ── Evre 9E: Preview Session Lifecycle static checks ──────────────────────────


def test_index_html_has_refresh_session_button(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="btn-refresh-session"' in html


def test_index_html_has_revoke_session_button(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="btn-revoke-session"' in html


def test_index_html_has_ttl_badge(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="preview-ttl-badge"' in html


def test_app_js_has_refresh_session_handler() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "handleRefreshSession" in js or "btn-refresh-session" in js


def test_app_js_has_revoke_session_handler() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "handleRevokeSession" in js or "btn-revoke-session" in js


def test_app_js_has_countdown_timer() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "startPreviewCountdown" in js or "setInterval" in js


# ── Evre 13D: Overlay Demo Stabilization & UX Polish static checks ──────────────────────────


def test_index_html_has_demo_stabilization_controls(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    # 1. New buttons / checkboxes are there
    assert 'id="btn-clear-overlay"' in html
    assert 'id="overlay-pin-data"' in html
    assert 'id="overlay-force-warn"' in html
    assert 'id="overlay-debug-mode"' in html
    assert 'id="overlay-queue"' in html
    
    # 2. Rich Turkish statuses
    assert "Overlay:" in html
    assert "El:" in html
    assert "Zone:" in html
    assert "Mapping:" in html
    assert "Güven:" in html
    assert "Queue:" in html
    assert "Önizleme kapalı" in html
    assert "Algılanmadı" in html
    assert "Zone dışında" in html


def test_app_js_has_stabilization_functions_and_aliases() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    # Function names present
    assert "function drawPreviewOverlay" in js
    assert "function resizeOverlayCanvas" in js
    assert "function drawOverlayLabel" in js
    assert "function drawLabel" in js
    assert "isOverlayCleared" in js
    assert "lastOverlayTimestamp" in js
    assert "lastQueueStatusText" in js
    assert "lastLoggedReason" in js
    
    # Check that "Veri eski" text or warning is present
    assert "Veri eski" in js
    
    # Check that coordinate bounds and scale are robust
    assert "scaleOverlayCoordinates" in js


def test_dashboard_strict_privacy_enforcement(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    
    # toDataURL and getImageData are forbidden
    assert "toDataURL" not in js
    assert "getImageData" not in js
    
    # download, screenshot, video, base64 render forbidden
    assert "screenshot" not in js.lower()
    assert "download" not in js.lower()
    assert "<video" not in html.lower()
    
    # token URL query parameter forbidden
    assert "?token=" not in js
    assert "&token=" not in js
    
    # raw endpoint references forbidden
    for ep in [
        "/camera/frame",
        "/camera/snapshot",
        "/camera/stream",
        "/loop/frame",
        "/loop/snapshot",
        "/loop/stream",
    ]:
        assert ep not in js
        assert ep not in html


def test_index_html_has_dashboard_auth_elements(client: TestClient) -> None:
    """Verify that dashboard auth panel and its critical metrics and inputs exist."""
    html = client.get("/dashboard/").text
    
    assert "Dashboard Erişim Durumu" in html
    assert 'id="dashboard-auth-panel"' in html
    assert 'id="db-auth-enabled"' in html
    assert 'id="db-auth-local-only"' in html
    assert 'id="db-auth-token-required"' in html
    assert 'id="db-auth-status"' in html
    assert 'id="db-auth-allowed"' in html
    assert 'id="dashboard-token-input"' in html
    assert 'id="btn-verify-dashboard"' in html
    assert 'id="badge-dashboard-auth"' in html


def test_app_js_has_dashboard_auth_functions() -> None:
    """Verify that app.js implements token authentication state management and routing hooks."""
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    
    assert "updateDashboardAuthStatus" in js
    assert "handleVerifyDashboard" in js
    assert "isDashboardAuthenticated" in js
    assert "_dashboardAuthToken" in js
    assert "X-RaiseTrack-Dashboard-Token" in js


def test_app_js_has_role_header_and_operator_defaults() -> None:
    """Verify that app.js references and sets up X-RaiseTrack-Dashboard-Role header with operator role."""
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    
    assert "X-RaiseTrack-Dashboard-Role" in js
    assert "operator" in js


def test_index_html_has_theme_toggle_button(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="btn-toggle-theme"' in html
    assert "Açık Tema" in html or "Koyu Tema" in html


def test_app_js_has_theme_functions() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "initTheme" in js
    assert "toggleTheme" in js
    assert "applyTheme" in js
    assert "getStoredTheme" in js
    assert "getCurrentTheme" in js
    assert "document.documentElement.setAttribute" in js
    assert "raisetrack-theme" in js


def test_styles_css_has_light_theme_and_custom_properties() -> None:
    css = open("app/dashboard/styles.css", encoding="utf-8").read()
    assert "--bg:" in css
    assert "--surface:" in css
    assert "--border:" in css
    assert ':root[data-theme="dark"]' in css
    assert "var(--bg)" in css
    assert "var(--surface)" in css


def test_styles_css_has_responsive_breakpoints() -> None:
    css = open("app/dashboard/styles.css", encoding="utf-8").read()
    assert "@media" in css
    assert "max-width" in css


def test_styles_css_anti_ai_look_cleanup() -> None:
    """Evre 16D: Stylesheet should be free of flashy AI-generated, glassmorphic, or neon styling."""
    css = open("app/dashboard/styles.css", encoding="utf-8").read()
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    html = open("app/dashboard/index.html", encoding="utf-8").read()

    # 1. No backdrop-filter blur or glassmorphism
    assert "backdrop-filter" not in css
    assert "blur(" not in css

    # 2. No neon or glow keywords in classes or comments
    assert "neon" not in css.lower()
    assert "glow" not in css.lower()
    assert "neon" not in html.lower()
    assert "glow" not in html.lower()

    # 3. Very limited linear-gradient (0 or 1 at most for non-flashy highlights)
    assert css.count("linear-gradient") <= 1

    # 4. Emojis removed from theme toggle texts in JS and HTML
    assert "🌞 Açık Tema" not in js
    assert "🌙 Koyu Tema" not in js
    assert "🌞 Açık Tema" not in html
    assert "🌙 Koyu Tema" not in html
    assert "Açık Tema" in js
    assert "Koyu Tema" in js

    # 5. Clean, flat shadows
    assert "box-shadow: 0 0" not in css
    assert "box-shadow: 0 2px 16px 0 #00000040;" not in css


def test_index_html_has_camera_performance_elements(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="camera-width"' in html
    assert 'id="camera-height"' in html
    assert 'id="camera-fps"' in html
    assert 'id="preview-fps"' in html
    assert 'id="fluidity-mode"' in html
    assert 'id="btn-camera-configure"' in html
    assert 'id="camera-performance-panel"' in html
    assert 'id="perf-source"' in html
    assert 'id="perf-backend"' in html
    assert 'id="perf-req-res"' in html
    assert 'id="perf-act-res"' in html
    assert 'id="perf-req-fps"' in html
    assert 'id="perf-act-fps"' in html
    assert 'id="perf-preview-fps"' in html
    assert 'id="perf-loop-interval"' in html
    assert 'id="perf-fluidity-mode"' in html
    assert 'id="perf-continuity"' in html


def test_app_js_has_camera_performance_handlers() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "btnCameraConfigure" in js
    assert "handleCameraConfigure" in js
    assert "renderCameraPerformance" in js


def test_index_html_has_detection_mode_elements(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'class="detection-mode-card"' in html
    assert 'id="det-active-mode"' in html
    assert 'id="det-recommended-mode"' in html
    assert 'id="det-privacy-mode"' in html
    assert 'id="det-mode-reason"' in html
    assert 'id="det-mode-warnings-list"' in html
    assert "Algılama Modu" in html
    assert "Geniş Salon Önerisi" in html
    assert "yüz tanıma, kişi kimliği takibi veya re-identification yapılmaz" in html


def test_app_js_has_detection_mode_rendering() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "renderDetectionModes" in js
    assert "detActiveMode" in js
    assert "detRecommendedMode" in js
    assert "detPrivacyMode" in js
    assert "detModeReason" in js


def test_index_html_has_field_pilot_elements(client: TestClient) -> None:
    html = client.get("/dashboard/").text
    assert 'id="field-pilot-panel"' in html
    assert "Saha Pilot Kararı" in html
    assert 'id="badge-field-pilot-decision"' in html
    assert 'id="fp-decision-level"' in html
    assert 'id="fp-overall-score"' in html
    assert 'id="fp-venue-type"' in html
    assert 'id="fp-preview-fps"' in html
    assert 'id="fp-test-points"' in html
    assert 'id="fp-privacy-confirmed"' in html
    assert 'id="fp-no-recording-confirmed"' in html
    assert 'id="fp-no-identity-tracking-confirmed"' in html
    assert 'id="fp-next-action"' in html
    assert 'id="btn-refresh-field-pilot"' in html
    assert 'id="btn-show-field-pilot-summary"' in html
    assert 'id="field-pilot-summary-preview"' in html


def test_app_js_has_field_pilot_handlers() -> None:
    js = open("app/dashboard/app.js", encoding="utf-8").read()
    assert "btnRefreshFieldPilot" in js
    assert "btnShowFieldPilotSummary" in js
    assert "fieldPilotSummaryPreview" in js
    assert "renderFieldPilotStatus" in js
    assert "fetchFieldPilotSummary" in js


def test_styles_css_has_stabilized_layout_properties() -> None:
    """Evre 16E: Dashboard Layout Stabilization & Clean Operator Screen CSS checks."""
    css = open("app/dashboard/styles.css", encoding="utf-8").read()
    html = open("app/dashboard/index.html", encoding="utf-8").read()

    # 1. body overflow-x: hidden exists to prevent horizontal scrolling
    assert "overflow-x: hidden" in css or "overflow-x:hidden" in css

    # 2. main-layout and split column layout exist
    assert "main-layout" in html
    assert "layout-left" in html
    assert "layout-right" in html
    assert "layout-bottom" in html

    # 3. aspect-ratio: 16 / 9 exists for the preview stage
    assert "aspect-ratio: 16 / 9" in css or "aspect-ratio:16/9" in css

    # 4. Scroll boundaries exist for queue-list and event-log
    assert "max-height: 350px" in css or "max-height:350px" in css
    assert "max-height: 260px" in css or "max-height:260px" in css
    assert "overflow-y: auto" in css or "overflow-y:auto" in css


