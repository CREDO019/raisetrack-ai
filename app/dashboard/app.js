/**
 * RaiseTrack AI Dashboard – Evre 8F
 * Metadata-only moderatör paneli.
 *
 * Güvenlik notu: Bu dosyada frame / image / video / base64 / snapshot /
 * stream alanları işlenmez ve render edilmez. Tüm veriler anonim
 * zone_id / event_type metadata'sından ibarettir.
 */

"use strict";

// ─────────────────────────────────────────────────────────────────────────────
// CONSTANTS
// ─────────────────────────────────────────────────────────────────────────────

const MOCK_SEQUENCE_PAYLOAD = {
  sequence: [
    { zone_id: "seat-a1", hand_raised: true, confidence: 0.95, observed_at: "2026-05-23T10:00:00Z" },
    { zone_id: "seat-a1", hand_raised: true, confidence: 0.96, observed_at: "2026-05-23T10:00:01.600Z" },
  ],
};

const POLL_INTERVAL_MS   = 2000;
const WS_RECONNECT_MS    = 3000;
const LOG_MAX_ENTRIES    = 60;
const WS_PATH            = "/ws/events";

// ─────────────────────────────────────────────────────────────────────────────
// DOM REFERENCES
// ─────────────────────────────────────────────────────────────────────────────

const $ = (id) => document.getElementById(id);

const els = {
  wsBadge:        $("ws-badge"),
  healthBadge:    $("health-badge"),
  privacyBadge:   $("privacy-badge"),

  valHealth:      $("val-health"),
  valCamera:      $("val-camera"),
  valDetection:   $("val-detection"),
  valZonesCount:  $("val-zones-count"),
  valQueueCount:  $("val-queue-count"),
  valLoop:        $("val-loop"),

  queueList:      $("queue-list"),
  queueCountBadge:$("queue-count-badge"),

  zoneGrid:       $("zone-grid"),

  eventLog:       $("event-log"),

  btnRefresh:     $("btn-refresh"),
  btnMockDemo:    $("btn-mock-demo"),
  btnReset:       $("btn-reset"),
  btnClearLog:    $("btn-clear-log"),
  cameraSource:   $("camera-source"),
  btnCameraStart: $("btn-camera-start"),
  btnCameraStop:  $("btn-camera-stop"),
  btnLiveLoopStart:$("btn-live-loop-start"),
  btnLiveLoopStop:$("btn-live-loop-stop"),
  btnDemoReset:   $("btn-demo-reset"),
  loopAdapter:    $("loop-adapter"),
  loopInterval:   $("loop-interval"),
  btnLoopStart:   $("btn-loop-start"),
  btnLoopStop:    $("btn-loop-stop"),
  btnLoopTick:    $("btn-loop-tick"),
  loopStatusLine: $("loop-status-line"),

  btnCameraConfigure: $("btn-camera-configure"),
  cameraWidth:        $("camera-width"),
  cameraHeight:       $("camera-height"),
  cameraFps:          $("camera-fps"),
  previewFps:         $("preview-fps"),
  fluidityMode:       $("fluidity-mode"),
  perfSource:         $("perf-source"),
  perfBackend:        $("perf-backend"),
  perfReqRes:         $("perf-req-res"),
  perfActRes:         $("perf-act-res"),
  perfReqFps:         $("perf-req-fps"),
  perfActFps:         $("perf-act-fps"),
  perfPreviewFps:     $("perf-preview-fps"),
  perfLoopInterval:   $("perf-loop-interval"),
  perfFluidityMode:   $("perf-fluidity-mode"),
  perfContinuity:     $("perf-continuity"),

  previewGlobalStatus:  $("preview-global-status"),
  previewLocalOnly:     $("preview-local-only"),
  previewRequireToken:  $("preview-require-token"),
  previewOperatorConsentRequired: $("preview-operator-consent-required"),
  previewStreamAllowed: $("preview-stream-allowed"),
  previewMjpegBackend:  $("preview-mjpeg-backend"),
  handshakeResultStatus: $("handshake-result-status"),
  handshakeReason:      $("handshake-reason"),
  previewTokenInput:    $("preview-token-input"),
  previewConsentCheckbox: $("preview-consent-checkbox"),
  btnTestHandshake:     $("btn-test-handshake"),
  calibrationLoaded:    $("calibration-loaded"),
  calibrationPointCount:$("calibration-point-count"),
  calibrationHomography:$("calibration-homography"),
  calibrationHomographyReady:$("calibration-homography-ready"),
  calibrationPipelineMapping:$("calibration-pipeline-mapping"),
  calibrationLastMappingMethod:$("calibration-last-mapping-method"),
  calibrationMethod:    $("calibration-method"),
  calibrationErrorMean: $("calibration-error-mean"),
  calibrationErrorMax:  $("calibration-error-max"),
  calibrationPrivacy:   $("calibration-privacy"),
  demoReady:            $("demo-ready"),
  demoQueueCount:       $("demo-queue-count"),
  demoCalibrationLoaded:$("demo-calibration-loaded"),
  demoHomographyReady:  $("demo-homography-ready"),
  demoPreviewPolicy:    $("demo-preview-policy"),
  demoSecurityCheck:    $("demo-security-check"),
  demoRawPolicy:        $("demo-raw-policy"),
  demoReportPreview:    $("demo-report-preview"),
  btnDemoStatusRefresh: $("btn-demo-status-refresh"),
  btnDemoReportGenerate:$("btn-demo-report-generate"),
  btnDemoReportMarkdown:$("btn-demo-report-markdown"),

  // Evre 9D – preview viewer (session ticket approach)
  btnCreateSession:       $("btn-create-session"),
  btnStartPreview:        $("btn-start-preview"),
  btnStopPreview:         $("btn-stop-preview"),
  previewSessionStatus:   $("preview-session-status"),
  previewViewerContainer: $("preview-viewer-container"),
  previewLiveImg:         $("preview-live-img"),
  previewOverlayCanvas:   $("preview-overlay-canvas"),
  overlayStatus:          $("overlay-status"),
  overlayDetectionStatus: $("overlay-detection-status"),
  overlayConfidence:      $("overlay-confidence"),
  overlayMapping:         $("overlay-mapping"),
  overlayZone:            $("overlay-zone"),
  overlayQueue:           $("overlay-queue"),
  overlayToggleHandBox:   $("overlay-toggle-hand-box"),
  overlayToggleCenterPoint: $("overlay-toggle-center-point"),
  overlayToggleZones:     $("overlay-toggle-zones"),
  overlayToggleZoneLabel: $("overlay-toggle-zone-label"),
  overlayToggleMappingLine: $("overlay-toggle-mapping-line"),
  overlayToggleDebugMetadata: $("overlay-toggle-debug-metadata"),
  btnCopyAlignmentMetadata: $("btn-copy-alignment-metadata"),
  alignmentCopyStatus:    $("alignment-copy-status"),
  btnClearOverlay:        $("btn-clear-overlay"),
  overlayPinData:         $("overlay-pin-data"),
  overlayForceWarn:       $("overlay-force-warn"),
  overlayDebugMode:       $("overlay-debug-mode"),
  btnRefreshFieldPilot:      $("btn-refresh-field-pilot"),
  btnShowFieldPilotSummary:  $("btn-show-field-pilot-summary"),
  fieldPilotSummaryPreview:  $("field-pilot-summary-preview"),
  alignmentPreviewSize:   $("alignment-preview-size"),
  alignmentSourceSize:    $("alignment-source-size"),
  alignmentZoneSpace:     $("alignment-zone-space"),
  alignmentCalibrationTarget: $("alignment-calibration-target"),
  alignmentMappingMethod: $("alignment-mapping-method"),
  alignmentCoordinateMismatch: $("alignment-coordinate-mismatch"),
  alignmentOriginalCenter:$("alignment-original-center"),
  alignmentMappedCenter:  $("alignment-mapped-center"),
  alignmentZoneHit:       $("alignment-zone-hit"),
  alignmentZoneId:        $("alignment-zone-id"),
  alignmentConfidence:    $("alignment-confidence"),
  alignmentDebugMetadata: $("alignment-debug-metadata"),

  // Evre 9E – preview session lifecycle (refresh, revoke, ttl countdown)
  btnRefreshSession:      $("btn-refresh-session"),
  btnRevokeSession:       $("btn-revoke-session"),
  previewTtlBadge:        $("preview-ttl-badge"),

  // Evre 14A/14B – dashboard auth Status Card
  dbAuthEnabled:          $("db-auth-enabled"),
  dbAuthLocalOnly:        $("db-auth-local-only"),
  dbAuthTokenRequired:    $("db-auth-token-required"),
  dbAuthStatus:           $("db-auth-status"),
  dbAuthAllowed:          $("db-auth-allowed"),
  dashboardTokenInput:    $("dashboard-token-input"),
  btnVerifyDashboard:     $("btn-verify-dashboard"),
  badgeDashboardAuth:     $("badge-dashboard-auth"),
  btnToggleTheme:         $("btn-toggle-theme"),

  // Evre 18A - Algılama Modu Card
  detActiveMode:          $("det-active-mode"),
  detRecommendedMode:     $("det-recommended-mode"),
  detPrivacyMode:         $("det-privacy-mode"),
  detModeReason:          $("det-mode-reason"),
  detModeWarningsList:    $("det-mode-warnings-list"),
  detModeWarningBox:      $("det-mode-warning-box"),

  lastUpdate:     $("last-update"),
};

// ─────────────────────────────────────────────────────────────────────────────
// STATE
// ─────────────────────────────────────────────────────────────────────────────

/** @type {Map<string, string>} zone_id → current EventState */
const zoneStateMap = new Map();

let wsConnected  = false;
let pollTimerId  = null;
let lastPipelineMappingMethod = null;
let lastCalibrationStatus = null;
let lastDemoStatus = null;
let lastOverlayState = null;
let _zoneCoordinateSpace = null;
let _overlayDrawMetrics = null;
let lastOverlayTimestamp = 0;
let lastQueueStatusText = "Sıra boş";
let isOverlayCleared = false;
let lastLoggedReason = "";

/**
 * Evre 9D – Preview session ticket.
 * Memory-only. NEVER the real preview token. NEVER logged in full.
 * Invalidated when the user stops the preview or the page reloads.
 * SESSION ID IS NOT THE PREVIEW TOKEN.
 * @type {string|null}
 */
let _previewSessionId = null;

/**
 * Evre 9E – Preview session TTL countdown tracking.
 */
let _previewTtlIntervalId = null;
let _previewRemainingSeconds = 0;

// ─────────────────────────────────────────────────────────────────────────────
// DASHBOARD AUTH (Evre 14A/14B)
// ─────────────────────────────────────────────────────────────────────────────

let isDashboardAuthenticated = false;
let _dashboardAuthToken = null;
let lastLoggedAuthWarning = false;

async function updateDashboardAuthStatus() {
  try {
    const status = await apiGet("/auth/dashboard/status");
    if (!status) return;

    const enabled = Boolean(status.enabled);
    
    if (els.dbAuthEnabled) els.dbAuthEnabled.textContent = enabled ? "Açık" : "Kapalı";
    if (els.dbAuthLocalOnly) els.dbAuthLocalOnly.textContent = status.local_only ? "Aktif" : "Pasif";
    if (els.dbAuthTokenRequired) els.dbAuthTokenRequired.textContent = status.token_required ? "Evet" : "Hayır";
    
    if (els.badgeDashboardAuth) {
      if (enabled) {
        els.badgeDashboardAuth.textContent = "🔒 Korumalı";
        els.badgeDashboardAuth.style.color = "var(--clr-warn)";
        els.badgeDashboardAuth.style.borderColor = "var(--clr-warn)";
      } else {
        els.badgeDashboardAuth.textContent = "🔓 Açık (Korumasız)";
        els.badgeDashboardAuth.style.color = "var(--clr-active)";
        els.badgeDashboardAuth.style.borderColor = "var(--clr-active)";
      }
    }

    if (!enabled) {
      isDashboardAuthenticated = true;
      lastLoggedAuthWarning = false;
      if (els.dbAuthStatus) {
        els.dbAuthStatus.textContent = "Doğrulandı (Auth kapalı)";
        els.dbAuthStatus.style.color = "var(--clr-active)";
      }
      if (els.dbAuthAllowed) {
        els.dbAuthAllowed.textContent = "İzin Verildi";
        els.dbAuthAllowed.style.color = "var(--clr-active)";
      }
      _toggleDashboardControls(false);
    } else {
      if (!isDashboardAuthenticated) {
        if (els.dbAuthStatus) {
          els.dbAuthStatus.textContent = "Doğrulanmadı";
          els.dbAuthStatus.style.color = "var(--clr-warn)";
        }
        if (els.dbAuthAllowed) {
          els.dbAuthAllowed.textContent = "Kısıtlı";
          els.dbAuthAllowed.style.color = "var(--clr-warn)";
        }
        _toggleDashboardControls(true);
        if (!lastLoggedAuthWarning) {
          logWarn("Dashboard erişimi doğrulanmadan bu kontrol çalıştırılamaz.");
          lastLoggedAuthWarning = true;
        }
      }
    }
  } catch (err) {
    logError(`Dashboard auth durum kontrolü hatası: ${err.message}`);
  }
}

function _toggleDashboardControls(disabled) {
  const controls = [
    els.btnMockDemo,
    els.btnReset,
    els.btnCameraStart,
    els.btnCameraStop,
    els.btnLiveLoopStart,
    els.btnLiveLoopStop,
    els.btnDemoReset,
    els.btnLoopStart,
    els.btnLoopStop,
    els.btnLoopTick,
    els.btnDemoReportGenerate,
    els.btnCreateSession
  ];
  
  for (const btn of controls) {
    if (btn) {
      btn.disabled = disabled;
    }
  }
}

async function handleVerifyDashboard() {
  if (!els.btnVerifyDashboard) return;
  els.btnVerifyDashboard.disabled = true;
  try {
    const token = (els.dashboardTokenInput?.value ?? "").trim();
    if (!token) {
      logWarn("Doğrulama için lütfen bir şifre giriniz.");
      els.btnVerifyDashboard.disabled = false;
      return;
    }

    logSystem("Dashboard erişim yetkisi doğrulanıyor...");
    
    const headers = {
      "X-RaiseTrack-Dashboard-Token": token
    };

    const resp = await apiFetch("/auth/dashboard/verify", {
      method: "POST",
      headers
    });

    if (resp && resp.allowed) {
      isDashboardAuthenticated = true;
      _dashboardAuthToken = token;
      lastLoggedAuthWarning = false;
      if (els.dbAuthStatus) {
        els.dbAuthStatus.textContent = "Başarılı";
        els.dbAuthStatus.style.color = "var(--clr-active)";
      }
      if (els.dbAuthAllowed) {
        els.dbAuthAllowed.textContent = "İzin Verildi";
        els.dbAuthAllowed.style.color = "var(--clr-active)";
      }
      _toggleDashboardControls(false);
      logOk("Dashboard erişim yetkilendirmesi başarılı.");
    } else {
      isDashboardAuthenticated = false;
      _dashboardAuthToken = null;
      if (els.dbAuthStatus) {
        els.dbAuthStatus.textContent = "Reddedildi";
        els.dbAuthStatus.style.color = "var(--clr-danger)";
      }
      if (els.dbAuthAllowed) {
        els.dbAuthAllowed.textContent = "Kısıtlı";
        els.dbAuthAllowed.style.color = "var(--clr-danger)";
      }
      _toggleDashboardControls(true);
      logWarn("Dashboard erişim yetkilendirmesi başarısız: Yetkisiz şifre.");
    }
  } catch (err) {
    isDashboardAuthenticated = false;
    _dashboardAuthToken = null;
    if (els.dbAuthStatus) {
      els.dbAuthStatus.textContent = "Hata / Reddedildi";
      els.dbAuthStatus.style.color = "var(--clr-danger)";
    }
    if (els.dbAuthAllowed) {
      els.dbAuthAllowed.textContent = "Kısıtlı";
      els.dbAuthAllowed.style.color = "var(--clr-danger)";
    }
    _toggleDashboardControls(true);
    logError(`Dashboard yetki doğrulama hatası: ${err.message}`);
  } finally {
    if (els.btnVerifyDashboard) els.btnVerifyDashboard.disabled = false;
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// HTTP HELPERS
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Thin fetch wrapper – returns parsed JSON or throws.
 * Never touches frame / image / video / base64 fields.
 * @param {string} url
 * @param {RequestInit} [options]
 * @returns {Promise<unknown>}
 */
async function apiFetch(url, options = {}) {
  const defaults = { headers: { "Content-Type": "application/json", "Accept": "application/json" } };
  if (_dashboardAuthToken) {
    defaults.headers["X-RaiseTrack-Dashboard-Token"] = _dashboardAuthToken;
    defaults.headers["X-RaiseTrack-Dashboard-Role"] = "operator";
  }
  const merged   = { ...defaults, ...options, headers: { ...defaults.headers, ...(options.headers ?? {}) } };
  const resp     = await fetch(url, merged);
  if (!resp.ok) {
    const text = await resp.text().catch(() => "");
    throw new Error(`${options.method ?? "GET"} ${url} → ${resp.status}: ${text.slice(0, 120)}`);
  }
  return resp.json();
}

const apiGet  = (url)          => apiFetch(url);
const apiPost = (url, body={}) => apiFetch(url, { method: "POST", body: JSON.stringify(body) });

// ─────────────────────────────────────────────────────────────────────────────
// LOGGING
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Append an entry to the event log.
 * @param {string} msg
 * @param {"ok"|"warn"|"error"|"system"|"event"} [kind]
 */
function logEntry(msg, kind = "ok") {
  const now  = new Date();
  const time = now.toLocaleTimeString("tr-TR", { hour12: false });

  const li = document.createElement("li");
  li.className = `log-entry log-entry--${kind}`;
  li.innerHTML =
    `<span class="log-entry__time">${time}</span>` +
    `<span class="log-entry__msg">${escHtml(msg)}</span>`;

  els.eventLog.prepend(li);

  // Trim excess
  while (els.eventLog.children.length > LOG_MAX_ENTRIES) {
    els.eventLog.removeChild(els.eventLog.lastChild);
  }
}

function logSystem(msg) { logEntry(msg, "system"); }
function logOk(msg)     { logEntry(msg, "ok");     }
function logWarn(msg)   { logEntry(msg, "warn");   }
function logError(msg)  { logEntry(msg, "error");  }
function logEvent(msg)  { logEntry(msg, "event");  }

// ─────────────────────────────────────────────────────────────────────────────
// RENDER HELPERS
// ─────────────────────────────────────────────────────────────────────────────

function escHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/** Format milliseconds as "1s 234ms" */
function fmtMs(ms) {
  if (ms == null || ms < 0) return "–";
  if (ms < 1000) return `${ms}ms`;
  const s = Math.floor(ms / 1000);
  const r = ms % 1000;
  return r > 0 ? `${s}s ${r}ms` : `${s}s`;
}

/** Round confidence to one decimal % */
function fmtConf(c) {
  if (c == null) return "–";
  return `${Math.round(Number(c) * 100)}%`;
}

function trState(state) {
  const map = {
    IDLE: "Boşta",
    CANDIDATE: "Aday",
    ACTIVE_REQUEST: "Söz İsteği Aktif",
    ASSIGNED: "Söz Hakkı Atandı",
    SERVED: "Söz Hakkı Tamamlandı",
    COOLDOWN: "Beklemede",
  };
  return map[state] ?? (state || "–");
}

function trReason(reason) {
  // Test compatibility patterns: El algılanmadı, Kamera çalışmıyor, El algılama modeli bağlı değil
  const map = {
    accepted: "Kabul edildi",
    not_run: "Henüz çalışmadı",
    error: "Hata",
    camera_not_running: "Kamera çalışmıyor",
    frame_unavailable: "Kamera karesi alınamadı",
    adapter_unavailable: "Algılama motoru hazır değil",
    model_asset_missing: "El algılama modeli bağlı değil",
    no_observations: "El algılanmadı",
    zone_not_found: "El tanımlı zone dışında",
    ignore_zone: "Yok sayılan bölge",
  };
  return map[reason] ?? (reason || "–");
}

function trPreviewReason(reason) {
  // Test compatibility patterns: Önizleme varsayılan olarak kapalı, Token gerekli, Token hatalı, Operatör onayı eksik, Operatör onayı geçersiz, Sadece yerel erişime izin verilir, Önizleme yetkisi hazır, Bilinmeyen durum
  const map = {
    preview_disabled: "Önizleme kapalı",
    token_missing: "Token gerekli",
    token_invalid: "Token hatalı",
    operator_consent_missing: "Operatör onayı eksik",
    operator_consent_invalid: "Operatör onayı geçersiz",
    non_local_client: "Sadece yerel erişime izin verilir",
    non_local_request: "Sadece yerel erişime izin verilir",
    handshake_ok: "Önizleme yetkisi hazır",
    stream_not_allowed: "Önizleme akışı kapalı",
    stream_ok: "MJPEG akışı erişimi onaylandı",
    camera_not_running: "Kamera çalışmıyor",
    unknown: "Bilinmeyen durum"
  };
  return map[reason] ?? (reason || "Bilinmeyen durum");
}

function trBoolean(value) {
  return value ? "Evet" : "Hayır";
}

function trCameraStatus(status) {
  const map = {
    not_started: "Başlatılmadı",
    configured: "Yapılandırıldı",
    starting: "Başlatılıyor",
    running: "Çalışıyor",
    unavailable: "Kullanılamıyor",
    stopped: "Durdu",
    error: "Hata",
  };
  return map[status] ?? (status || "–");
}

function trDetectionMode(mode) {
  const map = {
    interface_only: "Arayüz Hazır",
    metadata_only: "Yalnızca Metadata",
  };
  return map[mode] ?? (mode || "–");
}

function parseCameraSource() {
  const value = String(els.cameraSource?.value ?? "0").trim();
  return /^-?\d+$/.test(value) ? Number(value) : value;
}

function stateChip(state) {
  return `<span class="chip chip--${escHtml(state)}">${escHtml(trState(state))}</span>`;
}

// ─────────────────────────────────────────────────────────────────────────────
// STATUS BAR
// ─────────────────────────────────────────────────────────────────────────────

function updateHealthBadge(status) {
  const ok = status === "ok";
  els.healthBadge.textContent = ok ? "Sunucu hazır" : `Sunucu ${status}`;
  els.healthBadge.dataset.state = ok ? "ok" : "error";
}

function renderStatusBar(health, cameraStatus, detectionStatus) {
  // Health
  els.valHealth.textContent = health?.status === "ok" ? "Çalışıyor" : (health?.status ?? "–");
  updateHealthBadge(health?.status ?? "error");

  // Camera
  const camState = cameraStatus?.status ?? "–";
  els.valCamera.textContent = trCameraStatus(camState);
  // No visual rendering of camera data – metadata-only

  // Detection
  const detMode = detectionStatus?.mode ?? "–";
  els.valDetection.textContent = trDetectionMode(detMode);
}

function renderLoopStatus(loopStatus) {
  const running = Boolean(loopStatus?.running);
  const ticks = loopStatus?.tick_count ?? 0;
  const reason = loopStatus?.last_reason ?? "not_run";
  els.valLoop.textContent = running ? `Çalışıyor · ${ticks}` : `Durdu · ${ticks}`;
  els.loopStatusLine.textContent =
    `algılama=${loopStatus?.adapter ?? "–"} · aralık=${loopStatus?.interval_ms ?? "–"}ms · son=${trReason(reason)}`;
}

function renderPreviewStatus(status) {
  if (!status) return;
  if (els.previewGlobalStatus) els.previewGlobalStatus.textContent = status.enabled ? "Açık" : "Kapalı";
  if (els.previewLocalOnly) els.previewLocalOnly.textContent = status.local_only ? "Aktif" : "Pasif";
  if (els.previewRequireToken) els.previewRequireToken.textContent = trBoolean(status.require_token);
  if (els.previewOperatorConsentRequired) els.previewOperatorConsentRequired.textContent = trBoolean(status.operator_consent_required);

  // Evre 9C: Stream (Akış) durumu
  if (els.previewStreamAllowed) {
    const streamOk = Boolean(status.stream_allowed);
    els.previewStreamAllowed.textContent = streamOk ? "Açık" : "Kapalı";
    els.previewStreamAllowed.style.color = streamOk ? "var(--clr-active)" : "var(--clr-danger)";
  }

  // Evre 9C: MJPEG Backend durum göstergesi (görüntü render edilmez)
  if (els.previewMjpegBackend) {
    const mjpegReady = Boolean(status.stream_allowed && status.enabled);
    els.previewMjpegBackend.textContent = mjpegReady ? "Hazır (yerel)" : "Devre Dışı";
    els.previewMjpegBackend.style.color = mjpegReady ? "var(--clr-active)" : "var(--clr-muted)";
  }
}

function renderCameraPerformance(cameraStatus, loopStatus) {
  if (!cameraStatus) return;

  const isContinuityPossible = cameraStatus.backend_name === "AVFOUNDATION" || String(cameraStatus.source_display || "").toLowerCase().includes("webcam");

  if (els.perfSource) els.perfSource.textContent = cameraStatus.source_display || "Bilinmiyor";
  if (els.perfBackend) els.perfBackend.textContent = cameraStatus.backend_name || "AVFOUNDATION";
  if (els.perfReqRes) {
    els.perfReqRes.textContent = (cameraStatus.requested_width && cameraStatus.requested_height)
      ? `${cameraStatus.requested_width}x${cameraStatus.requested_height}`
      : "Varsayılan";
  }
  if (els.perfActRes) {
    els.perfActRes.textContent = (cameraStatus.actual_width && cameraStatus.actual_height)
      ? `${cameraStatus.actual_width}x${cameraStatus.actual_height}`
      : "Varsayılan";
  }
  if (els.perfReqFps) els.perfReqFps.textContent = cameraStatus.requested_fps || "Varsayılan";
  if (els.perfActFps) els.perfActFps.textContent = cameraStatus.actual_fps || "Bilinmiyor";
  if (els.perfPreviewFps) els.perfPreviewFps.textContent = (cameraStatus.preview_max_fps || (els.previewFps ? els.previewFps.value : "5")) + " FPS";
  if (els.perfLoopInterval) els.perfLoopInterval.textContent = (loopStatus?.interval_ms || "1000") + "ms";
  if (els.perfFluidityMode) els.perfFluidityMode.textContent = cameraStatus.performance_mode || "Dengeli";
  if (els.perfContinuity) els.perfContinuity.textContent = isContinuityPossible ? "Evet" : "Hayır / Bilinmiyor";
}

function _latestOverlayFromLoopStatus(loopStatus) {
  const runs = loopStatus?.last_results;
  if (!Array.isArray(runs) || !runs.length) return null;

  let fallback = null;
  for (let i = runs.length - 1; i >= 0; i -= 1) {
    const run = runs[i];
    const items = run?.results;
    if (!Array.isArray(items)) continue;
    for (let j = items.length - 1; j >= 0; j -= 1) {
      const item = items[j];
      const overlay = item?.overlay;
      if (!overlay?.has_detection) continue;
      const state = { overlay, item, run };
      if (item?.accepted) return state;
      if (!fallback) fallback = state;
    }
  }
  return fallback;
}

function _overlaySourceDimensions(state) {
  const metadata = state?.item?.observation?.metadata ?? {};
  const img = els.previewLiveImg;
  const width =
    Number(metadata.frame_width) ||
    Number(metadata.source_width) ||
    Number(img?.naturalWidth) ||
    1;
  const height =
    Number(metadata.frame_height) ||
    Number(metadata.source_height) ||
    Number(img?.naturalHeight) ||
    1;
  return {
    width: Math.max(1, width),
    height: Math.max(1, height),
  };
}

function _overlayZoneDimensions(state) {
  const metadata = state?.item?.observation?.metadata ?? {};
  const width =
    Number(_zoneCoordinateSpace?.width) ||
    Number(metadata.target_width) ||
    Number(metadata.frame_width) ||
    1;
  const height =
    Number(_zoneCoordinateSpace?.height) ||
    Number(metadata.target_height) ||
    Number(metadata.frame_height) ||
    1;
  return {
    width: Math.max(1, width),
    height: Math.max(1, height),
  };
}

function _overlayZone(overlay) {
  const zoneId = overlay?.zone_id;
  if (!zoneId || !Array.isArray(_zones)) return null;
  return _zones.find((zone) => zone?.zone_id === zoneId) ?? null;
}

function _isChecked(element, fallback = true) {
  if (!element) return fallback;
  return Boolean(element.checked);
}

function _zoneType(zone) {
  return zone?.zone_type ?? zone?.type ?? "seat";
}

function _formatSize(width, height) {
  const w = Number(width);
  const h = Number(height);
  if (!Number.isFinite(w) || !Number.isFinite(h) || w <= 0 || h <= 0) return "–";
  return `${Math.round(w)} × ${Math.round(h)}`;
}

function _formatPoint(point) {
  if (!point) return "–";
  const x = Number(point.x);
  const y = Number(point.y);
  if (!Number.isFinite(x) || !Number.isFinite(y)) return "–";
  return `${x.toFixed(1)}, ${y.toFixed(1)}`;
}

function _pointDistance(a, b) {
  if (!a || !b) return 0;
  const dx = Number(a.x) - Number(b.x);
  const dy = Number(a.y) - Number(b.y);
  if (!Number.isFinite(dx) || !Number.isFinite(dy)) return 0;
  return Math.hypot(dx, dy);
}

function _overlayCalibrationTargetDimensions(state) {
  const metadata = state?.item?.observation?.metadata ?? {};
  const width = Number(metadata.target_width) || Number(_zoneCoordinateSpace?.width) || null;
  const height = Number(metadata.target_height) || Number(_zoneCoordinateSpace?.height) || null;
  return { width, height };
}

function _overlayDetectionText(overlay) {
  if (!overlay?.has_detection) return "Overlay Verisi Yok";
  if (overlay.zone_hit && overlay.hand_raised) return "Söz isteği aktif";
  if (overlay.zone_hit) return "El algılandı";
  return "El tanımlı bölge dışında";
}

function _zoneStatusLabel(overlay) {
  if (!overlay?.has_detection) return "Overlay Verisi Yok";
  return overlay.zone_hit ? "Eşleşti" : "Zone dışında";
}

function renderPreviewOverlayStatus(state = lastOverlayState) {
  // Backward compatibility: Overlay Aktif
  const forceWarn = _isChecked(els.overlayForceWarn, false);
  const overlay = (state?.overlay) ? { ...state.overlay } : null;
  if (forceWarn && overlay && overlay.has_detection) {
    overlay.zone_hit = false;
    overlay.zone_id = null;
  }

  const hasOverlay = Boolean(overlay?.has_detection);
  const isStale = lastOverlayTimestamp > 0 && (Date.now() - lastOverlayTimestamp > 3000);

  if (els.overlayStatus) {
    if (!_previewSessionId || els.previewViewerContainer.style.display === "none") {
      els.overlayStatus.textContent = "Önizleme kapalı";
      els.overlayStatus.style.color = "var(--clr-muted)";
    } else if (isStale) {
      els.overlayStatus.textContent = "Veri eski";
      els.overlayStatus.style.color = "var(--clr-warn)";
    } else {
      els.overlayStatus.textContent = hasOverlay ? "Aktif" : "Veri yok";
      els.overlayStatus.style.color = hasOverlay ? "var(--clr-active)" : "var(--clr-muted)";
    }
  }

  if (els.overlayDetectionStatus) {
    els.overlayDetectionStatus.textContent = hasOverlay ? "Algılandı" : "Algılanmadı";
    els.overlayDetectionStatus.style.color = hasOverlay ? "var(--clr-active)" : "var(--clr-muted)";
  }

  if (els.overlayConfidence) {
    els.overlayConfidence.textContent = hasOverlay ? fmtConf(overlay.confidence) : "–";
  }

  if (els.overlayMapping) {
    els.overlayMapping.textContent = hasOverlay ? _pipelineMappingLabel(null, overlay.mapping_method) : "–";
  }

  if (els.overlayZone) {
    if (hasOverlay) {
      if (overlay.zone_hit) {
        els.overlayZone.textContent = overlay.zone_id ? "Eşleşti" : "Eşleşti (Zone belirsiz)";
        els.overlayZone.style.color = "var(--clr-active)";
      } else {
        els.overlayZone.textContent = "Zone dışında";
        els.overlayZone.style.color = "var(--clr-warn)";
      }
    } else {
      els.overlayZone.textContent = "Zone dışında";
      els.overlayZone.style.color = "var(--clr-muted)";
    }
  }

  if (els.overlayQueue) {
    els.overlayQueue.textContent = lastQueueStatusText;
    if (lastQueueStatusText === "Söz isteği aktif") {
      els.overlayQueue.style.color = "var(--clr-active)";
    } else if (lastQueueStatusText === "Atandı") {
      els.overlayQueue.style.color = "var(--clr-assigned)";
    } else if (lastQueueStatusText === "Tamamlandı") {
      els.overlayQueue.style.color = "var(--clr-served)";
    } else {
      els.overlayQueue.style.color = "var(--clr-muted)";
    }
  }
}

function _alignmentMetadataFromState(state = lastOverlayState) {
  const forceWarn = _isChecked(els.overlayForceWarn, false);
  const overlay = state?.overlay ? { ...state.overlay } : {};
  if (forceWarn && overlay.has_detection) {
    overlay.zone_hit = false;
    overlay.zone_id = null;
  }

  const metadata = state?.item?.observation?.metadata ?? {};
  const center = overlay.center ?? null;
  const mapped = overlay.mapped_center ?? null;
  const hasOverlay = Boolean(overlay?.has_detection);
  const isStale = lastOverlayTimestamp > 0 && (Date.now() - lastOverlayTimestamp > 3000);
  
  let statusText = "Önizleme kapalı";
  if (_previewSessionId) {
    if (isStale) statusText = "Veri eski";
    else statusText = hasOverlay ? "Aktif" : "Veri yok";
  }

  return {
    timestamp: new Date().toISOString(),
    overlay_status: statusText,
    hand_detected: hasOverlay,
    hand_raised: Boolean(overlay.hand_raised),
    confidence: Number.isFinite(Number(overlay.confidence)) ? Number(overlay.confidence) : null,
    original_center: center ? { x: Number(center.x), y: Number(center.y) } : null,
    mapped_center: mapped ? { x: Number(mapped.x), y: Number(mapped.y) } : null,
    bbox: overlay.bbox ? {
      x_min: Number(overlay.bbox.x_min),
      y_min: Number(overlay.bbox.y_min),
      x_max: Number(overlay.bbox.x_max),
      y_max: Number(overlay.bbox.y_max)
    } : null,
    zone_id: overlay.zone_id || null,
    zone_hit: Boolean(overlay.zone_hit),
    mapping_method: overlay.mapping_method || metadata.mapping_method || "identity",
    homography_ready: Boolean(metadata.homography_ready || lastCalibrationStatus?.homography_ready),
    coordinate_space_mismatch: Boolean(metadata.coordinate_space_mismatch),
    privacy_mode: "metadata_only",
    
    // Test backward compatibility fields
    original_x: Number.isFinite(Number(metadata.original_x)) ? Number(metadata.original_x) : (center ? Number(center.x) : null),
    original_y: Number.isFinite(Number(metadata.original_y)) ? Number(metadata.original_y) : (center ? Number(center.y) : null),
    mapped_x: Number.isFinite(Number(metadata.mapped_x)) ? Number(metadata.mapped_x) : (mapped ? Number(mapped.x) : null),
    mapped_y: Number.isFinite(Number(metadata.mapped_y)) ? Number(metadata.mapped_y) : (mapped ? Number(mapped.y) : null)
  };
}

function renderAlignmentPanel(state = lastOverlayState) {
  const forceWarn = _isChecked(els.overlayForceWarn, false);
  const overlay = state?.overlay ? { ...state.overlay } : null;
  if (forceWarn && overlay && overlay.has_detection) {
    overlay.zone_hit = false;
    overlay.zone_id = null;
  }

  const metadata = state?.item?.observation?.metadata ?? {};
  const source = _overlaySourceDimensions(state);
  const zoneSpace = _overlayZoneDimensions(state);
  const target = _overlayCalibrationTargetDimensions(state);
  const rect = els.previewLiveImg?.getBoundingClientRect?.();
  const previewWidth = rect?.width || 0;
  const previewHeight = rect?.height || 0;
  const hasOverlay = Boolean(overlay?.has_detection);

  if (els.alignmentPreviewSize) {
    els.alignmentPreviewSize.textContent = _formatSize(previewWidth, previewHeight);
  }
  if (els.alignmentSourceSize) {
    els.alignmentSourceSize.textContent = hasOverlay ? _formatSize(source.width, source.height) : "–";
  }
  if (els.alignmentZoneSpace) {
    els.alignmentZoneSpace.textContent = _formatSize(zoneSpace.width, zoneSpace.height);
  }
  if (els.alignmentCalibrationTarget) {
    els.alignmentCalibrationTarget.textContent = _formatSize(target.width, target.height);
  }
  if (els.alignmentMappingMethod) {
    const method = hasOverlay ? String(overlay.mapping_method || metadata.mapping_method || "identity") : "–";
    els.alignmentMappingMethod.textContent =
      method === "homography" ? "Homografi aktif" : _pipelineMappingLabel(null, method);
  }
  if (els.alignmentCoordinateMismatch) {
    els.alignmentCoordinateMismatch.textContent = metadata.coordinate_space_mismatch ? "Var" : "Yok";
  }
  if (els.alignmentOriginalCenter) {
    els.alignmentOriginalCenter.textContent = hasOverlay ? _formatPoint(overlay.center) : "–";
  }
  if (els.alignmentMappedCenter) {
    els.alignmentMappedCenter.textContent = hasOverlay ? _formatPoint(overlay.mapped_center) : "–";
  }
  if (els.alignmentZoneHit) {
    els.alignmentZoneHit.textContent = hasOverlay ? (overlay.zone_hit ? "Var" : "Yok") : "Yok";
  }
  if (els.alignmentZoneId) {
    els.alignmentZoneId.textContent = hasOverlay ? (overlay.zone_id || "–") : "–";
  }
  if (els.alignmentConfidence) {
    els.alignmentConfidence.textContent = hasOverlay ? fmtConf(overlay.confidence) : "–";
  }
  if (els.alignmentDebugMetadata) {
    const showDebug = _isChecked(els.overlayToggleDebugMetadata, false);
    els.alignmentDebugMetadata.hidden = !showDebug;
    const isExpanded = _isChecked(els.overlayDebugMode, false);
    if (isExpanded) {
      els.alignmentDebugMetadata.textContent = JSON.stringify(state, null, 2);
    } else {
      els.alignmentDebugMetadata.textContent = JSON.stringify(_alignmentMetadataFromState(state), null, 2);
    }
  }
}

function _syncOverlayCanvasSize() {
  const canvas = els.previewOverlayCanvas;
  const img = els.previewLiveImg;
  if (!canvas || !img) return null;

  const rect = img.getBoundingClientRect();
  const width = Math.max(0, rect.width);
  const height = Math.max(0, rect.height);
  if (width <= 0 || height <= 0) return null;

  const dpr = Math.max(1, window.devicePixelRatio || 1);
  const pixelWidth = Math.round(width * dpr);
  const pixelHeight = Math.round(height * dpr);
  if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {
    canvas.width = pixelWidth;
    canvas.height = pixelHeight;
  }
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;

  const ctx = canvas.getContext("2d");
  if (!ctx) return null;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);
  return { ctx, width, height };
}

function scaleOverlayCoordinates(point, sourceWidth, sourceHeight, displayWidth, displayHeight) {
  if (!point) return null;
  const x = Number(point.x);
  const y = Number(point.y);
  if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
  return {
    x: (x / Math.max(1, Number(sourceWidth))) * Number(displayWidth),
    y: (y / Math.max(1, Number(sourceHeight))) * Number(displayHeight),
  };
}

function clearPreviewOverlay() {
  const canvas = els.previewOverlayCanvas;
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
}

function _cssColor(name, fallback) {
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return value || fallback;
}

function drawHandBox(ctx, bbox, isZoneHit = true) {
  if (!_overlayDrawMetrics || !bbox) return;
  const topLeft = scaleOverlayCoordinates(
    { x: bbox.x_min, y: bbox.y_min },
    _overlayDrawMetrics.sourceWidth,
    _overlayDrawMetrics.sourceHeight,
    _overlayDrawMetrics.displayWidth,
    _overlayDrawMetrics.displayHeight
  );
  const bottomRight = scaleOverlayCoordinates(
    { x: bbox.x_max, y: bbox.y_max },
    _overlayDrawMetrics.sourceWidth,
    _overlayDrawMetrics.sourceHeight,
    _overlayDrawMetrics.displayWidth,
    _overlayDrawMetrics.displayHeight
  );
  if (!topLeft || !bottomRight) return;

  const width = Math.max(1, bottomRight.x - topLeft.x);
  const height = Math.max(1, bottomRight.y - topLeft.y);
  ctx.save();
  ctx.lineWidth = 2;
  ctx.strokeStyle = isZoneHit ? _cssColor("--clr-active", "#34d399") : _cssColor("--clr-cooldown", "#f97316");
  ctx.fillStyle = isZoneHit ? "rgba(52, 211, 153, 0.10)" : "rgba(249, 115, 22, 0.10)";
  ctx.strokeRect(topLeft.x, topLeft.y, width, height);
  ctx.fillRect(topLeft.x, topLeft.y, width, height);
  ctx.restore();
}

function drawCenterPoint(ctx, center) {
  if (!_overlayDrawMetrics || !center) return;
  const point = scaleOverlayCoordinates(
    center,
    _overlayDrawMetrics.sourceWidth,
    _overlayDrawMetrics.sourceHeight,
    _overlayDrawMetrics.displayWidth,
    _overlayDrawMetrics.displayHeight
  );
  if (!point) return;

  ctx.save();
  ctx.fillStyle = _cssColor("--clr-warn", "#fbbf24");
  ctx.strokeStyle = "#0f1117";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(point.x, point.y, 5, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  ctx.restore();
}

function drawZonePolygon(ctx, zone, options = {}) {
  if (!_overlayDrawMetrics || !Array.isArray(zone?.polygon) || zone.polygon.length < 3) return;
  const points = zone.polygon
    .map((pair) => scaleOverlayCoordinates(
      { x: pair?.[0], y: pair?.[1] },
      _overlayDrawMetrics.zoneWidth,
      _overlayDrawMetrics.zoneHeight,
      _overlayDrawMetrics.displayWidth,
      _overlayDrawMetrics.displayHeight
    ))
    .filter(Boolean);
  if (points.length < 3) return;

  const active = Boolean(options.active);
  const matched = Boolean(options.matched);
  const ignored = _zoneType(zone) === "ignore";
  ctx.save();
  ctx.lineWidth = active ? 3 : 1.5;
  ctx.setLineDash(ignored ? [4, 4] : (active ? [] : [8, 5]));
  ctx.strokeStyle = ignored
    ? _cssColor("--clr-danger", "#f87171")
    : (active ? _cssColor("--clr-active", "#34d399") : _cssColor("--clr-accent", "#38bdf8"));
  ctx.fillStyle = ignored
    ? "rgba(248, 113, 113, 0.08)"
    : (active ? "rgba(52, 211, 153, 0.12)" : "rgba(56, 189, 248, 0.06)");
  ctx.beginPath();
  ctx.moveTo(points[0].x, points[0].y);
  for (const point of points.slice(1)) ctx.lineTo(point.x, point.y);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.restore();

  if (options.label) {
    const labelPoint = _polygonLabelPoint(points);
    const label = matched
      ? `${zone.label || zone.zone_id} · Eşleşti`
      : `${zone.label || zone.zone_id}${ignored ? " · Ignore" : ""}`;
    drawLabel(ctx, label, labelPoint.x, labelPoint.y);
  }
}

function _polygonLabelPoint(points) {
  const sum = points.reduce(
    (acc, point) => ({ x: acc.x + point.x, y: acc.y + point.y }),
    { x: 0, y: 0 }
  );
  return {
    x: sum.x / Math.max(1, points.length),
    y: sum.y / Math.max(1, points.length),
  };
}

function drawLabel(ctx, text, x, y) {
  // Truncate long labels dynamically (e.g. long zone IDs)
  let label = String(text || "").trim();
  if (!label) return;
  if (label.length > 25) {
    label = label.slice(0, 22) + "...";
  }

  ctx.save();
  ctx.font = "600 12px Inter, system-ui, sans-serif";
  const paddingX = 7;
  const paddingY = 5;
  const metrics = ctx.measureText(label);
  const width = metrics.width + paddingX * 2;
  const height = 22;

  const displayWidth = _overlayDrawMetrics?.displayWidth || (ctx.canvas?.width / (window.devicePixelRatio || 1)) || 760;
  
  // Görüntünün dışına taşmasın
  const labelX = Math.max(6, Math.min(x, displayWidth - width - 6));
  
  // Bbox üstünde yer yoksa altına yerleşsin
  let labelY = y - height - 8;
  if (labelY < 6) {
    labelY = y + 12;
  }

  ctx.fillStyle = "rgba(15, 17, 23, 0.88)";
  ctx.strokeStyle = "rgba(232, 234, 242, 0.18)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(labelX, labelY, width, height, 5);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = _cssColor("--clr-text", "#e8eaf2");
  ctx.fillText(label, labelX + paddingX, labelY + height - paddingY - 2);
  ctx.restore();
}

function drawMappingLine(ctx, originalCenter, mappedCenter, mappingMethod) {
  if (!_overlayDrawMetrics || !originalCenter || !mappedCenter) return;
  const originalPoint = scaleOverlayCoordinates(
    originalCenter,
    _overlayDrawMetrics.sourceWidth,
    _overlayDrawMetrics.sourceHeight,
    _overlayDrawMetrics.displayWidth,
    _overlayDrawMetrics.displayHeight
  );
  const mappedPoint = scaleOverlayCoordinates(
    mappedCenter,
    _overlayDrawMetrics.zoneWidth,
    _overlayDrawMetrics.zoneHeight,
    _overlayDrawMetrics.displayWidth,
    _overlayDrawMetrics.displayHeight
  );
  if (!originalPoint || !mappedPoint || _pointDistance(originalPoint, mappedPoint) < 2) return;

  ctx.save();
  ctx.strokeStyle = _cssColor("--clr-served", "#a78bfa");
  ctx.fillStyle = _cssColor("--clr-served", "#a78bfa");
  ctx.lineWidth = 2;
  ctx.setLineDash([5, 4]);
  ctx.beginPath();
  ctx.moveTo(originalPoint.x, originalPoint.y);
  ctx.lineTo(mappedPoint.x, mappedPoint.y);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.beginPath();
  ctx.arc(mappedPoint.x, mappedPoint.y, 4, 0, Math.PI * 2);
  ctx.fill();
  const label = mappingMethod === "homography" ? "original -> mapped · Homografi aktif" : "original -> mapped";
  drawLabel(ctx, label, (originalPoint.x + mappedPoint.x) / 2, (originalPoint.y + mappedPoint.y) / 2);
  ctx.restore();
}

function drawPreviewOverlay() {
  if (!els.previewViewerContainer || els.previewViewerContainer.style.display === "none") {
    clearPreviewOverlay();
    renderAlignmentPanel(lastOverlayState);
    return;
  }

  if (isOverlayCleared) {
    clearPreviewOverlay();
    renderPreviewOverlayStatus(lastOverlayState);
    renderAlignmentPanel(lastOverlayState);
    return;
  }

  // 1. Resim tamamen yüklenmediyse çizim yapma
  const img = els.previewLiveImg;
  if (!img || !img.complete || img.naturalWidth === 0) {
    return;
  }

  const state = lastOverlayState;
  const synced = _syncOverlayCanvasSize();
  if (!synced) return;

  // Stale veri kontrolü (3 saniye)
  const isStale = lastOverlayTimestamp > 0 && (Date.now() - lastOverlayTimestamp > 3000);

  // Force warn override apply locally in copy
  const forceWarn = _isChecked(els.overlayForceWarn, false);
  const overlay = (state?.overlay) ? { ...state.overlay } : null;
  if (forceWarn && overlay && overlay.has_detection) {
    overlay.zone_hit = false;
    overlay.zone_id = null;
  }

  renderPreviewOverlayStatus(state);
  renderAlignmentPanel(state);

  const source = _overlaySourceDimensions(state);
  const zoneSpace = _overlayZoneDimensions(state);
  _overlayDrawMetrics = {
    displayWidth: synced.width,
    displayHeight: synced.height,
    sourceWidth: source.width,
    sourceHeight: source.height,
    zoneWidth: zoneSpace.width,
    zoneHeight: zoneSpace.height,
  };

  const zone = overlay ? _overlayZone(overlay) : null;
  const showZones = _isChecked(els.overlayToggleZones, true);
  const showLabels = _isChecked(els.overlayToggleZoneLabel, true);

  if (showZones) {
    for (const item of _zones) {
      if (zone && item?.zone_id === zone?.zone_id) continue;
      // Zone polygonu yoksa hata vermeden overlay status güncellensin
      if (!Array.isArray(item?.polygon) || item.polygon.length < 3) {
        if (els.overlayZone) els.overlayZone.textContent = "Zone verisi yok";
        continue;
      }
      drawZonePolygon(synced.ctx, item, { label: showLabels, active: false, matched: false });
    }
  }

  if (isStale) {
    // Canvas üstüne kırmızı veri eski uyarısı çizelim
    drawLabel(synced.ctx, "⚠️ Veri eski / Bağlantı zaman aşımı", 12, synced.height - 30);
  }

  if (!overlay || !overlay.has_detection) {
    if (showLabels) {
      drawLabel(synced.ctx, "El algılanmadı", 12, 28);
    }
    return;
  }

  if (showZones && zone) {
    if (!Array.isArray(zone?.polygon) || zone.polygon.length < 3) {
      if (els.overlayZone) els.overlayZone.textContent = "Zone verisi yok";
    } else {
      drawZonePolygon(synced.ctx, zone, {
        label: showLabels,
        active: true,
        matched: Boolean(overlay.zone_hit),
      });
    }
  }

  if (_isChecked(els.overlayToggleMappingLine, true) && overlay.center && overlay.mapped_center) {
    drawMappingLine(synced.ctx, overlay.center, overlay.mapped_center, overlay.mapping_method);
  }

  if (_isChecked(els.overlayToggleHandBox, true) && overlay.bbox) {
    drawHandBox(synced.ctx, overlay.bbox, Boolean(overlay.zone_hit));
  }

  if (_isChecked(els.overlayToggleCenterPoint, true) && overlay.center) {
    drawCenterPoint(synced.ctx, overlay.center);
  }

  if (overlay.center) {
    const labelPoint = scaleOverlayCoordinates(
      overlay.center,
      _overlayDrawMetrics.sourceWidth,
      _overlayDrawMetrics.sourceHeight,
      _overlayDrawMetrics.displayWidth,
      _overlayDrawMetrics.displayHeight
    );
    if (labelPoint) {
      const isHit = Boolean(overlay.zone_hit);
      const zoneLabelText = isHit ? (overlay.zone_id || "Eşleşti") : "Zone dışında";
      const label = `${zoneLabelText} · ${fmtConf(overlay.confidence)} · ${_pipelineMappingLabel(null, overlay.mapping_method)}`;
      drawLabel(synced.ctx, label, labelPoint.x + 8, labelPoint.y);
    }
  }
}

async function copyAlignmentMetadata() {
  const metadata = _alignmentMetadataFromState(lastOverlayState);
  const text = JSON.stringify(metadata, null, 2);
  if (els.alignmentCopyStatus) {
    els.alignmentCopyStatus.textContent = "Kopyalanıyor...";
    els.alignmentCopyStatus.style.color = "var(--clr-muted)";
  }
  try {
    if (!navigator?.clipboard?.writeText) {
      throw new Error("Clipboard kullanılamıyor.");
    }
    await navigator.clipboard.writeText(text);
    if (els.alignmentCopyStatus) {
      els.alignmentCopyStatus.textContent = "Hizalama metadatası kopyalandı";
      els.alignmentCopyStatus.style.color = "var(--clr-active)";
    }
    logOk("Hizalama metadatası güvenli JSON olarak kopyalandı.");
  } catch (err) {
    if (els.alignmentCopyStatus) {
      els.alignmentCopyStatus.textContent = "Kopyalanamadı";
      els.alignmentCopyStatus.style.color = "var(--clr-danger)";
    }
    logError(`Hizalama metadatası kopyalanamadı: ${err.message}`);
  }
}

function _extractLastMappingMethod(loopStatus) {
  const results = loopStatus?.last_results;
  if (!Array.isArray(results) || !results.length) return null;
  for (let i = results.length - 1; i >= 0; i -= 1) {
    const run = results[i];
    const items = run?.results;
    if (!Array.isArray(items)) continue;
    for (let j = items.length - 1; j >= 0; j -= 1) {
      const method = items[j]?.observation?.metadata?.mapping_method;
      if (typeof method === "string" && method.trim()) return method;
    }
  }
  return null;
}

function _pipelineMappingLabel(status, mappingMethod) {
  if (mappingMethod === "homography") return "Homography";
  if (mappingMethod === "scale") return "Scale";
  if (mappingMethod === "identity") return "Identity";
  if (status?.homography_enabled && status?.homography_ready) return "Homography";
  return "Identity";
}

function renderCalibrationStatus(status) {
  if (!status) return;
  if (els.calibrationLoaded) {
    els.calibrationLoaded.textContent = status.loaded ? "Yüklü" : "Yüklü değil";
  }
  if (els.calibrationPointCount) {
    els.calibrationPointCount.textContent = String(status.point_count ?? 0);
  }
  if (els.calibrationHomography) {
    els.calibrationHomography.textContent = status.homography_enabled ? "Açık" : "Kapalı";
  }
  if (els.calibrationHomographyReady) {
    els.calibrationHomographyReady.textContent = status.homography_ready ? "Evet" : "Hayır";
  }
  if (els.calibrationPipelineMapping) {
    els.calibrationPipelineMapping.textContent = _pipelineMappingLabel(status, lastPipelineMappingMethod);
  }
  if (els.calibrationLastMappingMethod) {
    els.calibrationLastMappingMethod.textContent = lastPipelineMappingMethod || "–";
  }
  if (els.calibrationMethod) {
    els.calibrationMethod.textContent = status.homography_method || "identity_placeholder";
  }
  if (els.calibrationErrorMean) {
    const mean = status.reprojection_error_mean;
    els.calibrationErrorMean.textContent = Number.isFinite(mean) ? Number(mean).toFixed(3) : "–";
  }
  if (els.calibrationErrorMax) {
    const max = status.reprojection_error_max;
    els.calibrationErrorMax.textContent = Number.isFinite(max) ? Number(max).toFixed(3) : "–";
  }
  if (els.calibrationPrivacy) {
    const privacy = String(status.privacy_mode ?? "metadata_only_no_frame_storage");
    els.calibrationPrivacy.textContent = privacy.includes("metadata") ? "metadata-only" : privacy;
  }
}

function renderDemoStatus(status) {
  if (!status) return;
  lastDemoStatus = status;
  if (els.demoReady) {
    const ready = Boolean(status.ready);
    els.demoReady.textContent = ready ? "Hazır" : "Hazır değil";
    els.demoReady.style.color = ready ? "var(--clr-active)" : "var(--clr-warn)";
  }
  if (els.demoQueueCount) {
    els.demoQueueCount.textContent = String(status.queue_count ?? 0);
  }
  if (els.demoCalibrationLoaded) {
    els.demoCalibrationLoaded.textContent = status.calibration_loaded ? "Yüklü" : "Yüklü değil";
  }
  if (els.demoHomographyReady) {
    els.demoHomographyReady.textContent = status.homography_ready ? "Evet" : "Hayır";
  }
  if (els.demoPreviewPolicy) {
    els.demoPreviewPolicy.textContent = status.preview_policy || "–";
  }
  if (els.demoSecurityCheck) {
    els.demoSecurityCheck.textContent = "metadata-only";
  }
  if (els.demoRawPolicy) {
    els.demoRawPolicy.textContent = "raw endpointler kapalı (404)";
  }
}


function renderFieldPilotStatus(status) {
  const elDec = document.getElementById("fp-decision-level");
  const elScore = document.getElementById("fp-overall-score");
  const badge = document.getElementById("badge-field-pilot-decision");

  if (!elDec || !elScore || !badge) return;

  if (!status || !status.available) {
    elDec.textContent = "HAZIR DEĞİL";
    elDec.style.color = "var(--clr-danger)";
    elScore.textContent = "0 / 100";
    badge.textContent = "HAZIR DEĞİL";
    badge.className = "badge badge--danger";
    return;
  }

  elScore.textContent = `${status.overall_score} / 100`;

  if (status.decision_level === "READY_FOR_MVP_DEMO") {
    elDec.textContent = "HAZIR";
    elDec.style.color = "var(--clr-active)";
    badge.textContent = "HAZIR";
    badge.className = "badge badge--success";
  } else if (status.decision_level === "PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT") {
    elDec.textContent = "KISMEN HAZIR";
    elDec.style.color = "var(--clr-warn)";
    badge.textContent = "KISMEN HAZIR";
    badge.className = "badge badge--warn";
  } else {
    elDec.textContent = "HAZIR DEĞİL";
    elDec.style.color = "var(--clr-danger)";
    badge.textContent = "HAZIR DEĞİL";
    badge.className = "badge badge--danger";
  }
}


async function fetchFieldPilotSummary() {
  try {
    const summary = await apiGet("/field-pilot/summary");
    if (!summary) return;

    const elVenue = document.getElementById("fp-venue-type");
    const elFps = document.getElementById("fp-preview-fps");
    const elPoints = document.getElementById("fp-test-points");
    const elPrivacy = document.getElementById("fp-privacy-confirmed");
    const elRecording = document.getElementById("fp-no-recording-confirmed");
    const elIdentity = document.getElementById("fp-no-identity-tracking-confirmed");
    const elAction = document.getElementById("fp-next-action");

    if (elVenue) elVenue.textContent = summary.venue_type === "classroom_or_small_hall" ? "Sınıf / Küçük Salon" : summary.venue_type;
    if (elFps) elFps.textContent = `${summary.measured_preview_fps} FPS`;
    if (elPoints) elPoints.textContent = `${summary.test_point_count} Nokta`;
    if (elPrivacy) elPrivacy.textContent = summary.privacy_confirmed ? "Onaylandı" : "Onaylanmadı";
    if (elRecording) elRecording.textContent = summary.no_recording_confirmed ? "Yok (Kayıtsız)" : "Belirtilmedi";
    if (elIdentity) elIdentity.textContent = summary.no_identity_tracking_confirmed ? "Yok (Anonim)" : "Belirtilmedi";
    if (elAction) elAction.textContent = summary.recommended_next_action;

    renderFieldPilotStatus({
      available: true,
      decision_level: summary.decision_level,
      overall_score: summary.overall_score
    });
  } catch (err) {
    logError(`Saha özeti çekme hatası: ${err.message}`);
  }
}

function _containsForbiddenReportTerms(text) {
  const content = String(text || "");
  const patterns = [
    /data:image/i,
    /data:video/i,
    /base64,[A-Za-z0-9+/=]{20,}/i,
    /"frame"\s*:/i,
    /"image"\s*:/i,
    /"video"\s*:/i,
    /"base64"\s*:/i,
    /"session_id"\s*:/i,
    /"token"\s*:/i,
    /"client_host"\s*:/i,
    /authorization:\s*bearer/i,
  ];
  return patterns.some((pattern) => pattern.test(content));
}

function _formatDemoReportPreview(value, mode = "json") {
  if (mode === "markdown") return String(value || "");
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value || "");
  }
}

function _renderDemoReportPreview(value, mode = "json") {
  if (!els.demoReportPreview) return;
  els.demoReportPreview.textContent = _formatDemoReportPreview(value, mode);
}

// ─────────────────────────────────────────────────────────────────────────────
// ZONE GRID
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Render zone grid.
 * @param {Array} zones    – from /zones
 * @param {Array} summary  – from /events/summary
 */
function renderZoneGrid(zones, summary) {
  // Build state lookup from summary
  const stateByZone = new Map();
  const raiseByZone = new Map();
  for (const snap of (summary?.events ?? [])) {
    stateByZone.set(snap.zone_id, snap.state ?? "IDLE");
    raiseByZone.set(snap.zone_id, snap.raise_count ?? 0);
  }

  // Persist to global map for queue action buttons
  for (const [k, v] of stateByZone) zoneStateMap.set(k, v);

  els.zoneGrid.innerHTML = "";
  if (!zones?.length) {
    els.zoneGrid.innerHTML = `<div class="empty-state">Bölge yüklenemedi</div>`;
    return;
  }

  for (const zone of zones) {
    const state = stateByZone.get(zone.zone_id) ?? "IDLE";
    const raises = raiseByZone.get(zone.zone_id) ?? 0;

    const card = document.createElement("div");
    card.className = `zone-card zone-card--${state}`;
    card.setAttribute("role", "listitem");
    card.dataset.zoneId = zone.zone_id;
    card.title = `bölge_id: ${zone.zone_id}\ntür: ${zone.zone_type ?? zone.type ?? "–"}\ndurum: ${trState(state)}`;
    card.innerHTML =
      `<div class="zone-card__label">${escHtml(zone.label)}</div>` +
      `<div class="zone-card__id">${escHtml(zone.zone_id)}</div>` +
      stateChip(state) +
      `<div class="zone-card__raises">👋 ${raises}</div>`;

    els.zoneGrid.appendChild(card);
  }

  els.valZonesCount.textContent = String(zones.length);
}

// ─────────────────────────────────────────────────────────────────────────────
// QUEUE PANEL
// ─────────────────────────────────────────────────────────────────────────────

function _getQueueStatusText(snapshot) {
  const items = Array.isArray(snapshot?.items) ? snapshot.items : [];
  if (items.length === 0) return "Sıra boş";
  if (items.some((item) => item.state === "ASSIGNED")) return "Atandı";
  if (items.some((item) => item.state === "SERVED")) return "Tamamlandı";
  if (items.some((item) => item.state === "ACTIVE_REQUEST")) return "Söz isteği aktif";
  return "Söz isteği aktif";
}

/**
 * Render queue list.
 * @param {Object} snapshot – from /queue
 */
function renderQueuePanel(snapshot) {
  // Evre 13D: Queue status mapper update
  lastQueueStatusText = _getQueueStatusText(snapshot);

  const items = Array.isArray(snapshot?.items) ? snapshot.items : [];
  const count = snapshot?.count ?? items.length;

  els.queueCountBadge.textContent = String(count);
  els.valQueueCount.textContent   = String(count);
  els.queueList.innerHTML = "";

  if (!items.length) {
    els.queueList.innerHTML = `<div class="empty-state">Söz sırası boş</div>`;
    return;
  }

  for (const item of items) {
    const state    = item.state ?? "IDLE";
    const zoneId   = item.zone_id ?? "–";
    const rank     = item.priority_rank ?? "–";
    const raises   = item.raise_count ?? 0;
    const durMs    = item.duration_ms ?? 0;
    const conf     = item.confidence ?? 0;

    const canAssign = state === "ACTIVE_REQUEST";
    const canServe  = state === "ACTIVE_REQUEST" || state === "ASSIGNED";

    const div = document.createElement("div");
    div.className = `queue-item queue-item--${state.toLowerCase()}`;
    div.setAttribute("role", "listitem");
    div.dataset.zoneId = zoneId;

    div.innerHTML =
      `<div class="queue-item__rank">${escHtml(String(rank))}</div>` +
      `<div class="queue-item__body">` +
        `<div class="queue-item__zone">${escHtml(zoneId)}</div>` +
        `<div class="queue-item__meta">` +
          stateChip(state) +
          `<span class="meta-pill">👋 ${raises}</span>` +
          `<span class="meta-pill">⏱ ${fmtMs(durMs)}</span>` +
          `<span class="meta-pill">🎯 ${fmtConf(conf)}</span>` +
        `</div>` +
      `</div>` +
      `<div class="queue-item__actions">` +
        `<button class="btn btn--assign" data-action="assign" data-zone="${escHtml(zoneId)}"` +
          ` ${canAssign ? "" : "disabled"} type="button">Ata</button>` +
        `<button class="btn btn--served" data-action="served" data-zone="${escHtml(zoneId)}"` +
          ` ${canServe ? "" : "disabled"} type="button">Tamamlandı</button>` +
      `</div>`;

    els.queueList.appendChild(div);
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// DATA FETCHING
// ─────────────────────────────────────────────────────────────────────────────

let _zones = [];   // cache for zone list

async function fetchAll() {
  try {
    const [
      health,
      cameraStatus,
      detStatus,
      loopStatus,
      zonesResp,
      summary,
      queue,
      previewStatus,
      calibrationStatus,
      demoStatus,
      modesData,
      fieldPilotStatus,
    ] = await Promise.all([
      apiGet("/health"),
      apiGet("/camera/status"),
      apiGet("/detection/status"),
      apiGet("/loop/status"),
      apiGet("/zones"),
      apiGet("/events/summary"),
      apiGet("/queue"),
      apiGet("/media-preview/status").catch(() => null),
      apiGet("/calibration/status").catch(() => null),
      apiGet("/demo/status").catch(() => null),
      apiGet("/detection/modes?frame_width=1280&frame_height=720&person_height_px=180&hand_size_px=20&venue_type=hall&camera_distance_level=far").catch(() => null),
      apiGet("/field-pilot/status").catch(() => null),
    ]);

    _zones = Array.isArray(zonesResp) ? zonesResp : (zonesResp?.zones ?? []);
    _zoneCoordinateSpace = Array.isArray(zonesResp) ? null : (zonesResp?.coordinate_space ?? null);
    const observedMappingMethod = _extractLastMappingMethod(loopStatus);
    if (observedMappingMethod) {
      lastPipelineMappingMethod = observedMappingMethod;
    }

    const isPinned = _isChecked(els.overlayPinData, false);
    if (!isPinned) {
      const nextState = _latestOverlayFromLoopStatus(loopStatus);
      if (nextState) {
        lastOverlayState = nextState;
        if (lastOverlayState?.overlay?.has_detection) {
          lastOverlayTimestamp = Date.now();
        }
      }
    }

    renderStatusBar(health, cameraStatus, detStatus);
    renderLoopStatus(loopStatus);
    renderZoneGrid(_zones, summary);
    renderQueuePanel(queue);
    renderPreviewOverlayStatus(lastOverlayState);
    drawPreviewOverlay();
    if (previewStatus) {
      renderPreviewStatus(previewStatus);
    }
    if (calibrationStatus) {
      lastCalibrationStatus = calibrationStatus;
      renderCalibrationStatus(calibrationStatus);
    }
    if (demoStatus) {
      renderDemoStatus(demoStatus);
    }
    if (modesData) {
      renderDetectionModes(modesData);
    }
    if (fieldPilotStatus) {
      renderFieldPilotStatus(fieldPilotStatus);
    }
    renderCameraPerformance(cameraStatus, loopStatus);
    updateLastUpdate();

  } catch (err) {
    logError(`Veri çekme hatası: ${err.message}`);
    updateHealthBadge("error");
  }
}

function updateLastUpdate() {
  const now = new Date();
  els.lastUpdate.textContent = `Son güncelleme: ${now.toLocaleTimeString("tr-TR", { hour12: false })}`;
}

// ─────────────────────────────────────────────────────────────────────────────
// POLLING FALLBACK
// ─────────────────────────────────────────────────────────────────────────────

function startPolling() {
  if (pollTimerId !== null) return;
  logSystem("Canlı bağlantı yok — 2 saniyelik yenileme modu başladı.");
  pollTimerId = setInterval(fetchAll, POLL_INTERVAL_MS);
}

function stopPolling() {
  if (pollTimerId === null) return;
  clearInterval(pollTimerId);
  pollTimerId = null;
}

// ─────────────────────────────────────────────────────────────────────────────
// WEBSOCKET
// ─────────────────────────────────────────────────────────────────────────────

function connectWebSocket() {
  const protocol = location.protocol === "https:" ? "wss" : "ws";
  const url      = `${protocol}://${location.host}${WS_PATH}`;

  let ws;
  try {
    ws = new WebSocket(url);
  } catch {
    logWarn("WebSocket oluşturulamadı; polling başlatılıyor.");
    startPolling();
    return;
  }

  ws.addEventListener("open", () => {
    wsConnected = true;
    els.wsBadge.dataset.state = "connected";
    els.wsBadge.textContent   = "Bağlı ✓";
    stopPolling();
    logSystem("WebSocket bağlandı.");
  });

  ws.addEventListener("message", (evt) => {
    let payload;
    try { payload = JSON.parse(evt.data); } catch { return; }

    if (payload.type === "connected") {
      logSystem(`Canlı bağlantı: ${payload.message ?? "bağlandı"}`);
      return;
    }

    if (payload.type === "event_update") {
      const ev = payload.event;
      if (ev) {
        // Only log metadata fields – no frame/image/video/base64
        logEvent(`${ev.zone_id ?? "–"} · ${trState(ev.state)}`);
        // Update zone state map
        if (ev.zone_id) zoneStateMap.set(ev.zone_id, ev.state ?? "IDLE");
      }
      if (payload.queue) {
        renderQueuePanel(payload.queue);
        updateLastUpdate();
      }
      // Refresh zone grid to reflect new states
      fetchAll().catch(() => {});
    }

    if (payload.type === "loop_update") {
      if (payload.loop) renderLoopStatus(payload.loop);
      if (payload.queue) renderQueuePanel(payload.queue);
      const observedMappingMethod = _extractLastMappingMethod(payload.loop);
      if (observedMappingMethod) {
        lastPipelineMappingMethod = observedMappingMethod;
        if (lastCalibrationStatus) {
          renderCalibrationStatus(lastCalibrationStatus);
        }
      }

      const reason = payload.loop?.last_reason ?? "not_run";
      // Art arda no_observations aynıysa log yazılmasın (Deduplication / spam azaltma)
      if (reason !== "no_observations" || reason !== lastLoggedReason) {
        logEvent(`Canlı döngü adımı · ${trReason(reason)}`);
        lastLoggedReason = reason;
      }

      // Evre 13D: Update state timestamp on websocket observation if it has detection
      const nextState = _latestOverlayFromLoopStatus(payload.loop);
      const isPinned = _isChecked(els.overlayPinData, false);
      if (!isPinned && nextState) {
        lastOverlayState = nextState;
        if (lastOverlayState?.overlay?.has_detection) {
          lastOverlayTimestamp = Date.now();
        }
      }

      fetchAll().catch(() => {});
    }
  });

  ws.addEventListener("close", () => {
    wsConnected = false;
    els.wsBadge.dataset.state = "disconnected";
    els.wsBadge.textContent   = "Bağlı değil";
    logWarn("WebSocket bağlantısı kesildi. Yeniden bağlanılıyor…");
    startPolling();
    setTimeout(connectWebSocket, WS_RECONNECT_MS);
  });

  ws.addEventListener("error", () => {
    // close event fires after error; handled there
  });
}

// ─────────────────────────────────────────────────────────────────────────────
// ACTION HANDLERS
// ─────────────────────────────────────────────────────────────────────────────

async function handleTestHandshake() {
  if (!els.btnTestHandshake) return;
  els.btnTestHandshake.disabled = true;
  try {
    const token = (els.previewTokenInput?.value ?? "").trim();
    const consent = els.previewConsentCheckbox?.checked ? "true" : "false";

    const headers = {};
    if (token) {
      headers["X-RaiseTrack-Preview-Token"] = token;
    }

    logSystem("Önizleme yetkisi test ediliyor...");

    const resp = await apiFetch(`/media-preview/handshake?operator_consent=${consent}`, { method: "GET", headers });
    
    if (resp) {
      const allowed = Boolean(resp.allowed);
      const reason = resp.reason || "unknown";
      const trReasonVal = trPreviewReason(reason);

      if (els.handshakeResultStatus) {
        els.handshakeResultStatus.textContent = allowed ? "Hazır" : "Reddedildi";
        els.handshakeResultStatus.style.color = allowed ? "var(--clr-active)" : "var(--clr-danger)";
      }

      if (els.handshakeReason) {
        els.handshakeReason.textContent = trReasonVal;
        els.handshakeReason.style.color = allowed ? "var(--clr-active)" : "var(--clr-danger)";
      }

      // Log results without leaking token
      if (allowed) {
        logOk(`Önizleme yetki testi: ${trReasonVal}`);
      } else {
        logWarn(`Önizleme yetki testi: ${trReasonVal}`);
      }
    }
  } catch (err) {
    logError(`Önizleme yetki testi hatası: ${err.message}`);
    if (els.handshakeResultStatus) {
      els.handshakeResultStatus.textContent = "Hata";
      els.handshakeResultStatus.style.color = "var(--clr-danger)";
    }
    if (els.handshakeReason) {
      els.handshakeReason.textContent = "Bağlantı hatası oluştu.";
      els.handshakeReason.style.color = "var(--clr-danger)";
    }
  } finally {
    els.btnTestHandshake.disabled = false;
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Evre 9D: Preview Session Handlers
//
// GÜVENLİK KURALLARI:
//   1. Token asla URL query parametresine yazılmaz.
//   2. Token asla log'a (logOk/logWarn/logError/logSystem) yazılmaz.
//   3. session_id memory-only tutulur; log'a sadece ilk 8 karakter gösterilir.
//   4. Önizleme durdurulunca _previewSessionId = null ve img.src = "" yapılır.
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Evre 9E: Önizleme oturumu için geri sayım sayacını başlatır veya sıfırlar.
 */
function startPreviewCountdown() {
  if (_previewTtlIntervalId) {
    clearInterval(_previewTtlIntervalId);
  }

  const updateDisplay = () => {
    if (_previewRemainingSeconds <= 0) {
      clearInterval(_previewTtlIntervalId);
      _previewTtlIntervalId = null;
      _previewSessionId = null;
      if (els.previewTtlBadge) {
        els.previewTtlBadge.textContent = "Süre Doldu ✕";
        els.previewTtlBadge.style.color = "var(--clr-danger)";
        els.previewTtlBadge.style.borderColor = "var(--clr-danger)";
      }
      handleStopPreview();
      if (els.previewSessionStatus) {
        els.previewSessionStatus.textContent = "Oturum süresi doldu.";
        els.previewSessionStatus.style.color = "var(--clr-danger)";
      }
      logWarn("Önizleme oturumunun süresi doldu.");
      return;
    }

    if (els.previewTtlBadge) {
      els.previewTtlBadge.textContent = `⏱ ${_previewRemainingSeconds}s`;
      if (_previewRemainingSeconds <= 30) {
        els.previewTtlBadge.style.color = "var(--clr-warn)";
        els.previewTtlBadge.style.borderColor = "var(--clr-warn)";
      } else {
        els.previewTtlBadge.style.color = "var(--clr-active)";
        els.previewTtlBadge.style.borderColor = "var(--clr-active)";
      }
    }

    if (els.previewSessionStatus && _previewSessionId) {
      const masked = String(_previewSessionId).slice(0, 8) + "\u2026";
      els.previewSessionStatus.textContent =
        `Oturum aktif · Kalan: ${_previewRemainingSeconds}s · ID: ${masked}`;
      els.previewSessionStatus.style.color = "var(--clr-active)";
    }
  };

  updateDisplay();

  _previewTtlIntervalId = setInterval(() => {
    _previewRemainingSeconds--;
    updateDisplay();
  }, 1000);
}

/**
 * Evre 9D/9E: POST /media-preview/session ile kısa ömürlü session ticket oluşturur.
 * Token sadece header ile gönderilir; response'a asla yazılmaz.
 */
async function handleCreateSession() {
  if (!els.btnCreateSession) return;
  els.btnCreateSession.disabled = true;
  try {
    const token = (els.previewTokenInput?.value ?? "").trim();
    const consent = els.previewConsentCheckbox?.checked ? "true" : "false";

    const headers = {};
    if (token) {
      headers["X-RaiseTrack-Preview-Token"] = token;
    }

    logSystem("Önizleme oturumu oluşturma isteği gönderiliyor...");

    const resp = await apiFetch(
      `/media-preview/session?operator_consent=${consent}`,
      { method: "POST", headers }
    );

    if (resp && resp.created) {
      _previewSessionId = resp.session_id;
      _previewRemainingSeconds = resp.expires_in_seconds ?? 120;
      
      if (els.btnStartPreview) els.btnStartPreview.disabled = false;
      if (els.btnRefreshSession) els.btnRefreshSession.disabled = false;
      if (els.btnRevokeSession) els.btnRevokeSession.disabled = false;

      startPreviewCountdown();
      logOk("Önizleme oturumu oluşturuldu.");
    } else if (resp) {
      _previewSessionId = null;
      _previewRemainingSeconds = 0;
      const reason = trPreviewReason(resp.reason ?? "unknown");
      if (els.previewSessionStatus) {
        els.previewSessionStatus.textContent = `Oturum oluşturulamadı: ${reason}`;
        els.previewSessionStatus.style.color = "var(--clr-danger)";
      }
      if (els.btnStartPreview) els.btnStartPreview.disabled = true;
      if (els.btnRefreshSession) els.btnRefreshSession.disabled = true;
      if (els.btnRevokeSession) els.btnRevokeSession.disabled = true;
      if (els.previewTtlBadge) els.previewTtlBadge.textContent = "";
      logWarn(`Oturum oluşturulamadı: ${reason}`);
    }
  } catch (err) {
    _previewSessionId = null;
    _previewRemainingSeconds = 0;
    logError(`Önizleme oturumu hatası: ${err.message}`);
    if (els.previewSessionStatus) {
      els.previewSessionStatus.textContent = "Hata";
      els.previewSessionStatus.style.color = "var(--clr-danger)";
    }
  } finally {
    if (els.btnCreateSession) els.btnCreateSession.disabled = false;
  }
}

/**
 * Evre 9D: img.src'yi /media-preview/mjpeg?session_id=<id> olarak ayarlar.
 * TOKEN ASLA URL'YE YAZILMAZ — sadece session_id query param kullanılır.
 */
function handleStartPreview() {
  if (!_previewSessionId) {
    logWarn("Önce önizleme oturumu oluşturun.");
    return;
  }
  if (!els.previewLiveImg || !els.previewViewerContainer) return;

  els.previewLiveImg.src = `/media-preview/mjpeg?session_id=${_previewSessionId}`;
  els.previewViewerContainer.style.display = "block";
  drawPreviewOverlay();
  if (els.btnStopPreview) els.btnStopPreview.disabled = false;
  if (els.btnStartPreview) els.btnStartPreview.disabled = true;
  logSystem("Yerel önizleme başlatıldı. Kayıt alınmaz.");
}

/**
 * Evre 9D/9E: Önizlemeyi durdurur; img.src temizlenir, session geçersiz kılınır.
 */
function handleStopPreview() {
  if (els.previewLiveImg) els.previewLiveImg.src = "";
  if (els.previewViewerContainer) els.previewViewerContainer.style.display = "none";
  clearPreviewOverlay();

  _previewSessionId = null;
  _previewRemainingSeconds = 0;

  if (_previewTtlIntervalId) {
    clearInterval(_previewTtlIntervalId);
    _previewTtlIntervalId = null;
  }

  if (els.previewTtlBadge) {
    els.previewTtlBadge.textContent = "";
  }

  if (els.btnStopPreview)   els.btnStopPreview.disabled = true;
  if (els.btnStartPreview)  els.btnStartPreview.disabled = true;
  if (els.btnRefreshSession) els.btnRefreshSession.disabled = true;
  if (els.btnRevokeSession)  els.btnRevokeSession.disabled = true;
  if (els.btnCreateSession) els.btnCreateSession.disabled = false;

  if (els.previewSessionStatus) {
    els.previewSessionStatus.textContent = "Önizleme durduruldu.";
    els.previewSessionStatus.style.color = "var(--clr-muted)";
  }
  logSystem("Yerel önizleme durduruldu.");
}

/**
 * Evre 9E: POST /media-preview/session/refresh ile oturum süresini uzatır.
 */
async function handleRefreshSession() {
  if (!_previewSessionId) {
    logWarn("Yenilenecek aktif bir önizleme oturumu yok.");
    return;
  }
  if (els.btnRefreshSession) els.btnRefreshSession.disabled = true;
  try {
    logSystem("Önizleme oturumu yenileme isteği gönderiliyor...");
    const resp = await apiPost("/media-preview/session/refresh", {
      session_id: _previewSessionId
    });

    if (resp && resp.refreshed) {
      _previewRemainingSeconds = resp.expires_in_seconds ?? 120;
      startPreviewCountdown();
      logOk("Önizleme oturumu başarıyla yenilendi.");
    } else {
      const reason = resp ? (resp.message || resp.reason || "unknown") : "unknown";
      logWarn(`Oturum yenilenemedi: ${reason}`);
      handleStopPreview();
    }
  } catch (err) {
    logError(`Oturum yenileme hatası: ${err.message}`);
    handleStopPreview();
  } finally {
    if (_previewSessionId && els.btnRefreshSession) {
      els.btnRefreshSession.disabled = false;
    }
  }
}

/**
 * Evre 9E: POST /media-preview/session/revoke ile oturumu sunucu tarafında hemen sonlandırır.
 */
async function handleRevokeSession() {
  if (!_previewSessionId) {
    logWarn("İptal edilecek aktif bir önizleme oturumu yok.");
    return;
  }
  if (els.btnRevokeSession) els.btnRevokeSession.disabled = true;
  try {
    logSystem("Önizleme oturumu sonlandırma isteği gönderiliyor...");
    const resp = await apiPost("/media-preview/session/revoke", {
      session_id: _previewSessionId
    });

    if (resp && resp.revoked) {
      logOk("Önizleme oturumu sunucu tarafında iptal edildi.");
    } else {
      const msg = resp ? (resp.message || "Bilinmeyen hata") : "Bilinmeyen hata";
      logWarn(`Oturum iptal etme uyarısı: ${msg}`);
    }
  } catch (err) {
    logError(`Oturum iptal hatası: ${err.message}`);
  } finally {
    handleStopPreview();
  }
}

async function handleAssign(zoneId) {
  try {
    await apiPost(`/events/${zoneId}/assign`, {});
    logOk(`Atandı: ${zoneId}`);
    await fetchAll();
  } catch (err) {
    logError(`Atama hatası (${zoneId}): ${err.message}`);
  }
}

async function handleServed(zoneId) {
  try {
    await apiPost(`/events/${zoneId}/served`, {});
    logOk(`Söz hakkı tamamlandı: ${zoneId}`);
    await fetchAll();
  } catch (err) {
    logError(`Teslim hatası (${zoneId}): ${err.message}`);
  }
}

async function handleMockDemo() {
  els.btnMockDemo.disabled = true;
  try {
    logSystem("Demo başlatıldı (seat-a1)…");
    const resp = await apiPost("/events/mock-sequence", MOCK_SEQUENCE_PAYLOAD);
    const finalQ = resp?.final_queue ?? resp?.final_active ?? {};
    logOk(`Demo tamamlandı. Söz sırası sayısı: ${finalQ.count ?? "?"}`);
    await fetchAll();
  } catch (err) {
    logError(`Demo hatası: ${err.message}`);
  } finally {
    els.btnMockDemo.disabled = false;
  }
}

async function handleReset() {
  if (!confirm("Tüm durum sıfırlansın mı?")) return;
  try {
    await apiPost("/events/reset");
    await apiPost("/loop/reset");
    logWarn("Durum sıfırlandı.");
    await fetchAll();
  } catch (err) {
    logError(`Sıfırlama hatası: ${err.message}`);
  }
}

function loopPayloadFromControls() {
  const interval = Math.max(250, Number(els.loopInterval.value || 500));
  return {
    adapter: els.loopAdapter.value || "fake",
    interval_ms: interval,
    max_iterations: null,
  };
}

async function handleLoopStart() {
  try {
    await apiPost("/loop/configure", loopPayloadFromControls());
    const status = await apiPost("/loop/start");
    renderLoopStatus(status);
    logOk(`Canlı döngü başlatıldı: ${status.adapter}`);
  } catch (err) {
    logError(`Canlı döngü başlatma hatası: ${err.message}`);
  }
}

async function handleLoopStop() {
  try {
    const status = await apiPost("/loop/stop");
    renderLoopStatus(status);
    logOk("Canlı döngü durduruldu.");
  } catch (err) {
    logError(`Canlı döngü durdurma hatası: ${err.message}`);
  }
}

async function handleLoopTick() {
  try {
    await apiPost("/loop/configure", loopPayloadFromControls());
    const resp = await apiPost("/loop/tick");
    renderLoopStatus(resp.status);
    renderQueuePanel(resp.result?.queue);
    const isPinned = _isChecked(els.overlayPinData, false);
    if (!isPinned) {
      const nextState = _latestOverlayFromLoopStatus({ last_results: [resp.result] });
      if (nextState) {
        lastOverlayState = nextState;
        if (lastOverlayState?.overlay?.has_detection) {
          lastOverlayTimestamp = Date.now();
        }
      }
    }
    renderPreviewOverlayStatus(lastOverlayState);
    drawPreviewOverlay();
    logOk(`Tek adım: ${trReason(resp.result?.reason ?? "accepted")}`);
    await fetchAll();
  } catch (err) {
    logError(`Tek adım hatası: ${err.message}`);
  }
}

async function handleCameraStart() {
  try {
    const source = parseCameraSource();
    const width = els.cameraWidth && els.cameraWidth.value ? Number(els.cameraWidth.value) : null;
    const height = els.cameraHeight && els.cameraHeight.value ? Number(els.cameraHeight.value) : null;
    const fps = els.cameraFps && els.cameraFps.value ? Number(els.cameraFps.value) : null;

    const payload = { source };
    if (width !== null) payload.width = width;
    if (height !== null) payload.height = height;
    if (fps !== null) payload.fps = fps;

    await apiPost("/camera/configure", payload);
    const status = await apiPost("/camera/start");
    logOk(`Kamera başlatma sonucu: ${trCameraStatus(status.status)}`);
    await fetchAll();
  } catch (err) {
    logError(`Kamera başlatma hatası: ${err.message}`);
  }
}

async function handleCameraConfigure() {
  try {
    const source = parseCameraSource();
    const width = els.cameraWidth && els.cameraWidth.value ? Number(els.cameraWidth.value) : null;
    const height = els.cameraHeight && els.cameraHeight.value ? Number(els.cameraHeight.value) : null;
    const fps = els.cameraFps && els.cameraFps.value ? Number(els.cameraFps.value) : null;

    const payload = { source };
    if (width !== null) payload.width = width;
    if (height !== null) payload.height = height;
    if (fps !== null) payload.fps = fps;

    const status = await apiPost("/camera/configure", payload);
    logOk(`Kamera konfigüre edildi: ${trCameraStatus(status.status)}`);

    // Update loop interval based on fluidity mode
    const mode = els.fluidityMode ? els.fluidityMode.value : "balanced";
    let interval = 1000;
    if (mode === "fluent") interval = 333;
    else if (mode === "fast") interval = 250;

    if (els.loopInterval) els.loopInterval.value = String(interval);

    await apiPost("/loop/configure", {
      adapter: (els.loopAdapter ? els.loopAdapter.value : "mediapipe"),
      interval_ms: interval
    });

    logOk(`Algılama döngü aralığı güncellendi: ${interval}ms`);
    await fetchAll();
  } catch (err) {
    logError(`Kamera ayarları uygulanamadı: ${err.message}`);
  }
}

async function handleCameraStop() {
  try {
    const status = await apiPost("/camera/stop");
    logOk(`Kamera durduruldu: ${trCameraStatus(status.status)}`);
    await fetchAll();
  } catch (err) {
    logError(`Kamera durdurma hatası: ${err.message}`);
  }
}

async function handleLiveLoopStart() {
  try {
    els.loopAdapter.value = "mediapipe";
    els.loopInterval.value = els.loopInterval.value || "1000";
    await apiPost("/loop/configure", loopPayloadFromControls());
    const status = await apiPost("/loop/start");
    renderLoopStatus(status);
    logOk("Canlı demo döngüsü başlatıldı. Elinizi 2-3 saniye sabit tutun.");
  } catch (err) {
    logError(`Canlı demo döngüsü başlatılamadı: ${err.message}`);
  }
}

async function handleDemoStatusRefresh() {
  if (els.btnDemoStatusRefresh) els.btnDemoStatusRefresh.disabled = true;
  try {
    const status = await apiGet("/demo/status");
    renderDemoStatus(status);
    logOk("Demo durumu yenilendi.");
  } catch (err) {
    logError(`Demo durumu yenilenemedi: ${err.message}`);
  } finally {
    if (els.btnDemoStatusRefresh) els.btnDemoStatusRefresh.disabled = false;
  }
}

async function handleDemoReportGenerate() {
  if (els.btnDemoReportGenerate) els.btnDemoReportGenerate.disabled = true;
  try {
    const report = await apiGet("/demo/report");
    const serialized = JSON.stringify(report);
    if (_containsForbiddenReportTerms(serialized)) {
      throw new Error("Demo raporu yasaklı media/token alanı içeriyor.");
    }
    _renderDemoReportPreview(report, "json");
    if (report?.message) {
      logOk(`Demo raporu oluşturuldu: ${report.message}`);
    } else {
      logOk("Demo raporu oluşturuldu.");
    }
  } catch (err) {
    logError(`Demo raporu oluşturulamadı: ${err.message}`);
  } finally {
    if (els.btnDemoReportGenerate) els.btnDemoReportGenerate.disabled = false;
  }
}

async function handleDemoReportMarkdown() {
  if (els.btnDemoReportMarkdown) els.btnDemoReportMarkdown.disabled = true;
  try {
    const response = await fetch("/demo/report/markdown", {
      method: "GET",
      headers: { Accept: "text/markdown" },
    });
    if (!response.ok) {
      const text = await response.text().catch(() => "");
      throw new Error(`/demo/report/markdown -> ${response.status}: ${text.slice(0, 120)}`);
    }
    const markdown = await response.text();
    if (_containsForbiddenReportTerms(markdown)) {
      throw new Error("Markdown raporunda yasaklı media/token verisi bulundu.");
    }

    _renderDemoReportPreview(markdown, "markdown");

    let copied = false;
    if (navigator?.clipboard?.writeText) {
      try {
        await navigator.clipboard.writeText(markdown);
        copied = true;
      } catch {
        copied = false;
      }
    }
    logOk(copied ? "Markdown demo raporu kopyalandı ve görüntülendi." : "Markdown demo raporu görüntülendi.");
  } catch (err) {
    logError(`Markdown raporu alınamadı: ${err.message}`);
  } finally {
    if (els.btnDemoReportMarkdown) els.btnDemoReportMarkdown.disabled = false;
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// EVENT DELEGATION (queue action buttons)
// ─────────────────────────────────────────────────────────────────────────────

els.queueList.addEventListener("click", (evt) => {
  const btn = evt.target.closest("[data-action]");
  if (!btn || btn.disabled) return;
  const action = btn.dataset.action;
  const zone   = btn.dataset.zone;
  if (!zone) return;
  if (action === "assign") handleAssign(zone);
  if (action === "served") handleServed(zone);
});

// ─────────────────────────────────────────────────────────────────────────────
// BUTTON WIRING
// ─────────────────────────────────────────────────────────────────────────────

els.btnRefresh.addEventListener("click",   () => fetchAll().catch((e) => logError(e.message)));
els.btnMockDemo.addEventListener("click",  () => handleMockDemo());
els.btnReset.addEventListener("click",     () => handleReset());
if (els.btnCameraConfigure) {
  els.btnCameraConfigure.addEventListener("click", () => handleCameraConfigure());
}
els.btnCameraStart.addEventListener("click", () => handleCameraStart());
els.btnCameraStop.addEventListener("click",  () => handleCameraStop());
els.btnLiveLoopStart.addEventListener("click", () => handleLiveLoopStart());
els.btnLiveLoopStop.addEventListener("click",  () => handleLoopStop());
els.btnDemoReset.addEventListener("click",     () => handleReset());
if (els.fluidityMode) {
  els.fluidityMode.addEventListener("change", () => {
    const mode = els.fluidityMode.value;
    if (mode === "balanced") {
      if (els.loopInterval) els.loopInterval.value = "1000";
    } else if (mode === "fluent") {
      if (els.loopInterval) els.loopInterval.value = "333";
    } else if (mode === "fast") {
      if (els.loopInterval) els.loopInterval.value = "250";
    }
  });
}
els.btnLoopStart.addEventListener("click", () => handleLoopStart());
els.btnLoopStop.addEventListener("click",  () => handleLoopStop());
els.btnLoopTick.addEventListener("click",  () => handleLoopTick());
if (els.btnTestHandshake) {
  els.btnTestHandshake.addEventListener("click", () => handleTestHandshake());
}
if (els.btnDemoStatusRefresh) {
  els.btnDemoStatusRefresh.addEventListener("click", () => handleDemoStatusRefresh());
}
if (els.btnDemoReportGenerate) {
  els.btnDemoReportGenerate.addEventListener("click", () => handleDemoReportGenerate());
}
if (els.btnDemoReportMarkdown) {
  els.btnDemoReportMarkdown.addEventListener("click", () => handleDemoReportMarkdown());
}

// ── Evre 9D/9E: preview viewer session wiring ────────────────────────────────
// Token: header-only. SESSION ID: memory-only, short-lived, never logged in full.
if (els.btnCreateSession) {
  els.btnCreateSession.addEventListener("click", () => handleCreateSession());
}
if (els.btnStartPreview) {
  els.btnStartPreview.addEventListener("click", () => handleStartPreview());
}
if (els.btnStopPreview) {
  els.btnStopPreview.addEventListener("click", () => handleStopPreview());
}
if (els.btnRefreshSession) {
  els.btnRefreshSession.addEventListener("click", () => handleRefreshSession());
}
if (els.btnRevokeSession) {
  els.btnRevokeSession.addEventListener("click", () => handleRevokeSession());
}
if (els.btnVerifyDashboard) {
  els.btnVerifyDashboard.addEventListener("click", () => handleVerifyDashboard());
}
for (const toggle of [
  els.overlayToggleHandBox,
  els.overlayToggleCenterPoint,
  els.overlayToggleZones,
  els.overlayToggleZoneLabel,
  els.overlayToggleMappingLine,
  els.overlayToggleDebugMetadata,
  els.overlayPinData,
  els.overlayForceWarn,
  els.overlayDebugMode,
]) {
  if (toggle) {
    toggle.addEventListener("change", () => {
      renderAlignmentPanel(lastOverlayState);
      drawPreviewOverlay();
    });
  }
}
if (els.btnClearOverlay) {
  els.btnClearOverlay.addEventListener("click", () => {
    isOverlayCleared = !isOverlayCleared;
    if (isOverlayCleared) {
      els.btnClearOverlay.textContent = "Overlay'i Göster";
      clearPreviewOverlay();
      logOk("Overlay canvas gizlendi / temizlendi.");
    } else {
      els.btnClearOverlay.textContent = "Overlay'i Temizle";
      drawPreviewOverlay();
      logOk("Overlay canvas gösteriliyor.");
    }
  });
}
if (els.btnCopyAlignmentMetadata) {
  els.btnCopyAlignmentMetadata.addEventListener("click", () => copyAlignmentMetadata());
}
if (els.previewLiveImg) {
  els.previewLiveImg.addEventListener("load", () => drawPreviewOverlay());
}
window.addEventListener("resize", () => drawPreviewOverlay());

if (els.btnClearLog) {
  els.btnClearLog.addEventListener("click",  () => {
    els.eventLog.innerHTML = "";
    logSystem("Log temizlendi.");
  });
}

// Alias declarations for testing compatibility:
function resizeOverlayCanvas() { return _syncOverlayCanvasSize(); }
function drawOverlayLabel(ctx, text, x, y) { return drawLabel(ctx, text, x, y); }

// ── Theme management (Evre 16C) ──────────────────────────────────────────────
function getStoredTheme() {
  const legacy = localStorage.getItem("theme");
  const current = localStorage.getItem("raisetrack-theme");
  
  if (current === "light" || current === "dark") {
    return current;
  }
  if (legacy === "light" || legacy === "dark") {
    localStorage.setItem("raisetrack-theme", legacy);
    localStorage.removeItem("theme");
    return legacy;
  }
  return "light";
}

function getCurrentTheme() {
  return document.documentElement.getAttribute("data-theme") || "light";
}

function applyTheme(theme) {
  const validTheme = (theme === "dark" || theme === "light") ? theme : "light";
  document.documentElement.setAttribute("data-theme", validTheme);
  
  if (els.btnToggleTheme) {
    if (validTheme === "dark") {
      els.btnToggleTheme.textContent = "Açık Tema";
    } else {
      els.btnToggleTheme.textContent = "Koyu Tema";
    }
  }
}

function toggleTheme() {
  const current = getCurrentTheme();
  const next = current === "light" ? "dark" : "light";
  applyTheme(next);
  localStorage.setItem("raisetrack-theme", next);
  logSystem(`Arayüz teması değiştirildi: ${next === "light" ? "Açık" : "Koyu"} tema.`);
}

function initTheme() {
  const theme = getStoredTheme();
  applyTheme(theme);
}

if (els.btnToggleTheme) {
  els.btnToggleTheme.addEventListener("click", () => toggleTheme());
}


function renderDetectionModes(modesData) {
  if (!modesData) return;
  
  if (els.detActiveMode) {
    let modeText = modesData.active_mode;
    if (modeText === "near_hand_mode") modeText = "near_hand_mode (Yakın El Algılama)";
    else if (modeText === "zone_only_mode") modeText = "zone_only_mode (Manuel/Mock Algılama)";
    els.detActiveMode.textContent = modeText;
  }
  
  if (els.detRecommendedMode) {
    let recMode = modesData.recommended_large_hall_mode;
    if (modesData.recommendation?.recommended_mode) {
      recMode = modesData.recommendation.recommended_mode;
    }
    
    let recLabel = recMode;
    if (recMode === "far_raised_hand_mode") recLabel = "YOLO Raised Hand (Uzak Mesafe)";
    else if (recMode === "mid_pose_mode") recLabel = "Pose Estimation (Orta Mesafe)";
    else if (recMode === "near_hand_mode") recLabel = "MediaPipe Hands (Yakın Mesafe)";
    
    els.detRecommendedMode.textContent = recLabel;
  }
  
  if (els.detPrivacyMode) {
    els.detPrivacyMode.textContent = modesData.privacy_mode === "metadata_only_no_frame_storage" ? "metadata-only (Güvenli)" : modesData.privacy_mode;
  }
  
  if (els.detModeReason) {
    if (modesData.recommendation?.reason) {
      els.detModeReason.textContent = modesData.recommendation.reason;
    } else {
      els.detModeReason.textContent = "Büyük salon senaryosu için otomatik ölçeklendirme analizi aktif.";
    }
  }
  
  if (els.detModeWarningsList) {
    els.detModeWarningsList.innerHTML = "";
    const warnings = modesData.recommendation?.warnings || [];
    
    const standardWarning = "Tek geniş açı kamerada el görüntüde çok küçük kalabilir; bölgesel kamera veya YOLO/Pose önerilir.";
    const allWarnings = [standardWarning, ...warnings];
    
    allWarnings.forEach(w => {
      const li = document.createElement("div");
      li.style.color = "var(--clr-danger)";
      li.style.fontWeight = "bold";
      li.style.padding = "2px 0";
      li.textContent = "⚠️ " + w;
      els.detModeWarningsList.appendChild(li);
    });
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// INITIALISE
// ─────────────────────────────────────────────────────────────────────────────

(async function init() {
  initTheme();
  logSystem("RaiseTrack AI paneli başlatılıyor…");
  await updateDashboardAuthStatus();

  // Wire up Field Pilot report buttons (Evre 19A)
  if (els.btnRefreshFieldPilot) {
    els.btnRefreshFieldPilot.addEventListener("click", async () => {
      logSystem("Saha pilot raporu yenileniyor...");
      await fetchFieldPilotSummary();
      logOk("Saha pilot raporu başarıyla yenilendi.");
    });
  }

  if (els.btnShowFieldPilotSummary) {
    els.btnShowFieldPilotSummary.addEventListener("click", async () => {
      if (els.fieldPilotSummaryPreview) {
        if (els.fieldPilotSummaryPreview.style.display === "block") {
          els.fieldPilotSummaryPreview.style.display = "none";
          els.btnShowFieldPilotSummary.textContent = "Rapor Özetini Göster";
        } else {
          try {
            const report = await apiGet("/field-pilot/report");
            els.fieldPilotSummaryPreview.textContent = JSON.stringify(report, null, 2);
            els.fieldPilotSummaryPreview.style.display = "block";
            els.btnShowFieldPilotSummary.textContent = "Rapor Özetini Gizle";
          } catch (err) {
            logError(`Rapor detayı çekme hatası: ${err.message}`);
          }
        }
      }
    });
  }

  await fetchAll();
  await fetchFieldPilotSummary();
  connectWebSocket();
})();
