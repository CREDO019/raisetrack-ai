"""Metadata-only endpoints for the disabled-by-default preview gate.

Evre 9B: Adds /media-preview/handshake — a local-only, token-protected,
operator-consent-required check that returns ONLY metadata.

Evre 9C: Adds /media-preview/mjpeg — a local-only MJPEG prototype stream.
All access gates must pass; failures return 403 metadata-only JSON.
No recording, no snapshot, no base64, no facial recognition.

Evre 9D: Adds POST /media-preview/session — creates a short-lived session
ticket so the dashboard can stream MJPEG without embedding the real preview
token in any URL.  /media-preview/mjpeg now also accepts ?session_id=<id>.

Evre 9E: Adds session lifecycle endpoints:
  POST /media-preview/session/refresh  — extend session TTL
  POST /media-preview/session/revoke   — cancel a session
  GET  /media-preview/session/status   — query remaining TTL
  GET  /media-preview/audit/recent     — last N audit events (metadata-only)

IMPORTANT: No endpoint in this file produces frame/image/video/base64
unless ALL five access gates pass (preview + local + token + consent +
allow_stream).  Even then, only a live MJPEG stream in memory is served.
TOKEN VALUE IS NEVER WRITTEN TO ANY RESPONSE OR URL.

IMPORTANT: No endpoint in this file produces frame/image/video/base64
unless ALL five access gates pass (preview + local + token + consent +
allow_stream).  Even then, only a live MJPEG stream in memory is served.
TOKEN VALUE IS NEVER WRITTEN TO ANY RESPONSE OR URL.
"""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, Header, Query, Request, Depends
from fastapi.responses import JSONResponse
from starlette.responses import StreamingResponse
from app.services.dashboard_auth_service import require_dashboard_control_access

from app.models.schemas import (
    MediaPreviewAuditEventResponse,
    MediaPreviewAuditRecentResponse,
    MediaPreviewHandshakeResponse,
    MediaPreviewSessionRefreshRequest,
    MediaPreviewSessionRefreshResponse,
    MediaPreviewSessionRevokeRequest,
    MediaPreviewSessionRevokeResponse,
    MediaPreviewSessionStatusResponse,
    MediaPreviewStatusResponse,
)


router = APIRouter(tags=["media-preview"])

# ─────────────────────────────────────────────────────────────────────────────
# Header / query / stream constants
# ─────────────────────────────────────────────────────────────────────────────

_TOKEN_HEADER = "X-RaiseTrack-Preview-Token"

# MJPEG stream parameters (conservative for prototype)
_MJPEG_BOUNDARY = "raisetrack_mjpeg_boundary"
_MJPEG_MAX_FPS = 5       # ≤5 FPS — calibration use only
_JPEG_QUALITY = 50       # compressed, no high-res retention needed

# ─────────────────────────────────────────────────────────────────────────────
# MJPEG frame generator (memory-only, no disk writes)
# ─────────────────────────────────────────────────────────────────────────────


async def _mjpeg_frame_generator(camera_service):
    """Yield MJPEG multipart frames from the camera service.

    SECURITY CONSTRAINTS:
    - Frames are never written to disk, database, or log.
    - No base64 encoding — raw JPEG bytes in memory only.
    - No facial recognition, no identity, no recording.
    - Generator exits immediately if camera stops.
    """
    try:
        import cv2  # noqa: PLC0415
    except ImportError:
        return  # cv2 unavailable — empty stream

    from app.config import get_settings
    settings = get_settings()
    fps = settings.preview_max_fps
    quality = settings.preview_jpeg_quality
    interval = 1.0 / fps
    boundary_line = f"--{_MJPEG_BOUNDARY}\r\n".encode()

    try:
        while True:
            if not camera_service.is_running():
                break
            frame = camera_service.read_frame()
            if frame is None:
                # Controlled skip: sleep a bit and try again
                await asyncio.sleep(0.03)
                continue

            ok, buf = cv2.imencode(
                ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality]
            )
            if not ok:
                await asyncio.sleep(0.03)
                continue

            data = buf.tobytes()  # memory-only; never written to disk
            yield boundary_line
            yield b"Content-Type: image/jpeg\r\n\r\n"
            yield data
            yield b"\r\n"
            await asyncio.sleep(interval)
    except Exception:
        # Silent exit on any camera error — never expose tracebacks in stream
        return


# ─────────────────────────────────────────────────────────────────────────────
# /media-preview/status  — metadata-only policy status
# ─────────────────────────────────────────────────────────────────────────────


@router.get("/media-preview/status", response_model=MediaPreviewStatusResponse)
async def media_preview_status(request: Request) -> MediaPreviewStatusResponse:
    """Return current media preview policy metadata.

    Always returns metadata-only.  Default: enabled=false.
    """
    return MediaPreviewStatusResponse(**request.app.state.media_policy.status())


# ─────────────────────────────────────────────────────────────────────────────
# /media-preview/handshake  — Evre 9B: metadata-only access handshake
# ─────────────────────────────────────────────────────────────────────────────


@router.get("/media-preview/handshake", response_model=MediaPreviewHandshakeResponse)
async def media_preview_handshake(
    request: Request,
    x_raisetrack_preview_token: str | None = Header(
        default=None,
        alias=_TOKEN_HEADER,
        description="Preview access token (required when token gate is active).",
    ),
    operator_consent: str | None = Query(
        default=None,
        description=(
            "Operator consent flag. Must be 'true' when consent gate is active. "
            "By providing this parameter the operator confirms they have read "
            "PREVIEW_OPERATOR_CONSENT.md."
        ),
    ),
) -> MediaPreviewHandshakeResponse:
    """Evaluate preview access gates; return metadata-only decision.

    This endpoint NEVER returns frame, image, video, or base64 data.
    A successful handshake (allowed=true) does NOT open any media endpoint.

    Gates (evaluated in order):
      1. Preview must be enabled (RAISETRACK_MEDIA_PREVIEW_ENABLED=true).
      2. Client must be local (127.0.0.1 / ::1) if local_only is set.
      3. Correct token must be supplied via X-RaiseTrack-Preview-Token header.
      4. operator_consent query parameter must be 'true'.
    """
    client_host: str | None = None
    if request.client:
        client_host = request.client.host

    policy = request.app.state.media_policy
    result = policy.evaluate_handshake(
        client_host=client_host,
        token=x_raisetrack_preview_token,
        operator_consent=operator_consent,
    )

    return MediaPreviewHandshakeResponse(
        allowed=result.allowed,
        reason=result.reason,
        message=result.message,
        enabled=result.preview_enabled,
        local_only=result.local_only,
        token_required=result.token_required,
        operator_consent_required=result.operator_consent_required,
        local_client=result.local_client,
        token_present=result.token_present,
        operator_consent=result.operator_consent,
        preview_mode=result.preview_mode if result.allowed else None,
        privacy_mode="metadata_only_no_frame_storage",
    )


# ─────────────────────────────────────────────────────────────────────────────
# /media-preview/session  — Evre 9D: create short-lived session ticket
# ─────────────────────────────────────────────────────────────────────────────


@router.post(
    "/media-preview/session",
    summary="Evre 9D – Create short-lived preview session ticket",
    dependencies=[Depends(require_dashboard_control_access)],
    response_description=(
        "Session ticket metadata (session_id, TTL) on success, "
        "or 403 metadata-only JSON on any gate failure."
    ),
)
async def media_preview_create_session(
    request: Request,
    x_raisetrack_preview_token: str | None = Header(
        default=None,
        alias=_TOKEN_HEADER,
        description="Preview access token (required). Never returned in response.",
    ),
    operator_consent: str | None = Query(
        default=None,
        description="Operator consent ('true'). Required when consent gate is active.",
    ),
):
    """Create a short-lived, cryptographically random session ticket.

    TOKEN is authenticated via X-RaiseTrack-Preview-Token header ONLY.
    TOKEN IS NEVER INCLUDED IN THE RESPONSE.

    On success, returns a ``session_id`` that can be used as a query
    parameter for GET /media-preview/mjpeg?session_id=<id>.
    This approach avoids embedding the real preview token in any URL.

    Session TTL: 120 seconds.  Memory-only.  No disk writes.

    All five access gates must pass:
      1. Preview enabled  (RAISETRACK_MEDIA_PREVIEW_ENABLED=true).
      2. Local client     (127.0.0.1 / ::1) when local_only is set.
      3. Valid token      (X-RaiseTrack-Preview-Token header).
      4. Operator consent (operator_consent='true' query param).
      5. Stream enabled   (RAISETRACK_MEDIA_PREVIEW_ALLOW_STREAM=true).

    HARD CONSTRAINTS (Evre 9D):
    - No facial recognition, no identity tracking, no person re-ID.
    - No recording, no snapshot endpoint, no base64 output.
    - No YOLO / ByteTrack — metadata pipeline only.
    - Token value never logged or included in any response.
    """
    client_host: str | None = None
    if request.client:
        client_host = request.client.host

    policy = request.app.state.media_policy
    result = policy.evaluate_stream_access(
        client_host=client_host,
        token=x_raisetrack_preview_token,
        operator_consent=operator_consent,
    )

    audit_svc = getattr(request.app.state, "preview_audit_service", None)

    if not result.allowed:
        if audit_svc is not None:
            audit_svc.record_event(
                request_type="session_create",
                decision="deny",
                reason=result.reason,
                client_host=client_host,
                token_present=x_raisetrack_preview_token is not None,
                operator_consent=operator_consent == "true",
                preview_enabled=policy.is_preview_enabled(),
                stream_allowed=policy.can_use_stream(),
            )
        # TOKEN VALUE IS NEVER INCLUDED IN THIS RESPONSE
        return JSONResponse(
            status_code=403,
            content={
                "created": False,
                "reason": result.reason,
                "message": result.message,
                "privacy_mode": "metadata_only_no_frame_storage",
            },
        )

    session_svc = request.app.state.preview_session_service
    session = session_svc.create_session(client_host=client_host or "127.0.0.1")
    expires_in = session_svc.expires_in_seconds(session)

    if audit_svc is not None:
        audit_svc.record_event(
            request_type="session_create",
            decision="allow",
            reason=result.reason,
            client_host=client_host,
            token_present=x_raisetrack_preview_token is not None,
            operator_consent=operator_consent == "true",
            preview_enabled=policy.is_preview_enabled(),
            stream_allowed=policy.can_use_stream(),
            session_id=session.session_id,
        )

    # TOKEN VALUE IS NEVER INCLUDED IN THIS RESPONSE
    return JSONResponse(
        status_code=200,
        content={
            "created": True,
            "session_id": session.session_id,
            "expires_in_seconds": expires_in,
            "privacy_mode": "metadata_only_no_frame_storage",
            "message": "Önizleme oturumu oluşturuldu.",
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# /media-preview/mjpeg  — Evre 9C/9D: local-only MJPEG prototype stream
# ─────────────────────────────────────────────────────────────────────────────


@router.get(
    "/media-preview/mjpeg",
    summary="Evre 9C/9D – Local-only MJPEG prototype stream",
    response_description=(
        "MJPEG stream (multipart/x-mixed-replace) on success, "
        "or 403/503 metadata-only JSON on any gate failure."
    ),
)
async def media_preview_mjpeg(
    request: Request,
    x_raisetrack_preview_token: str | None = Header(
        default=None,
        alias=_TOKEN_HEADER,
        description="Preview access token (Path A: header token for CLI/tests).",
    ),
    operator_consent: str | None = Query(
        default=None,
        description="Operator consent ('true'). Required for Path A (header token).",
    ),
    session_id: str | None = Query(
        default=None,
        description=(
            "Short-lived session ticket (Path B: dashboard img.src). "
            "Created via POST /media-preview/session. Not the real preview token."
        ),
    ),
):
    """MJPEG stream prototype — Evre 9C / 9D.

    Two authentication paths:
      PATH A (header token) — CLI / test access:
        All five gates checked directly (preview, local, token, consent, stream).

      PATH B (session ticket) — Dashboard img.src:
        session_id query param validated against PreviewSessionService.
        The session was already created by POST /media-preview/session,
        which verified all five gates and issued the short-lived ticket.
        TOKEN IS NEVER IN THE URL.

    On ANY gate/session failure → 403 metadata-only JSON.
    Camera not running → 503 metadata-only JSON.
    Authenticated + camera running → MJPEG stream (memory-only, no disk).

    HARD CONSTRAINTS (Evre 9C/9D):
    - No facial recognition, no identity tracking, no person re-ID.
    - No recording, no snapshot endpoint, no base64 output.
    - No YOLO / ByteTrack — metadata pipeline only.
    - Token value never logged or included in any response.
    - Production preview disabled; local-only by default.
    """
    client_host: str | None = None
    if request.client:
        client_host = request.client.host

    audit_svc = getattr(request.app.state, "preview_audit_service", None)

    if session_id is not None:
        # ── Path B: session ticket (dashboard img.src) ────────────────────────
        session_svc = request.app.state.preview_session_service
        is_valid = session_svc.validate_session(session_id, client_host or "")
        
        if audit_svc is not None:
            audit_svc.record_event(
                request_type="mjpeg_access",
                decision="allow" if is_valid else "deny",
                reason="session_ok" if is_valid else "session_invalid",
                client_host=client_host,
                session_id=session_id,
            )

        if not is_valid:
            return JSONResponse(
                status_code=403,
                content={
                    "allowed": False,
                    "reason": "session_invalid",
                    "message": "Önizleme oturumu geçersiz veya süresi dolmuş.",
                    "privacy_mode": "metadata_only_no_frame_storage",
                },
            )
    else:
        # ── Path A: header token (CLI / tests) ────────────────────────────────
        policy = request.app.state.media_policy
        result = policy.evaluate_stream_access(
            client_host=client_host,
            token=x_raisetrack_preview_token,
            operator_consent=operator_consent,
        )

        if audit_svc is not None:
            audit_svc.record_event(
                request_type="mjpeg_access",
                decision="allow" if result.allowed else "deny",
                reason=result.reason,
                client_host=client_host,
                token_present=x_raisetrack_preview_token is not None,
                operator_consent=operator_consent == "true",
                preview_enabled=policy.is_preview_enabled(),
                stream_allowed=policy.can_use_stream(),
            )

        if not result.allowed:
            return JSONResponse(
                status_code=403,
                content={
                    "allowed": False,
                    "reason": result.reason,
                    "message": result.message,
                    "stream_allowed_config": result.stream_allowed_config,
                    "privacy_mode": "metadata_only_no_frame_storage",
                },
            )

    camera_service = request.app.state.camera_service
    if not camera_service.is_running():
        return JSONResponse(
            status_code=503,
            content={
                "allowed": True,
                "reason": "camera_not_running",
                "message": "Kamera çalışmıyor. /camera/start ile başlatın.",
                "privacy_mode": "metadata_only_no_frame_storage",
            },
        )

    return StreamingResponse(
        _mjpeg_frame_generator(camera_service),
        media_type=f"multipart/x-mixed-replace; boundary={_MJPEG_BOUNDARY}",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


# =============================================================================
# Evre 9E: Session lifecycle endpoints
# TOKEN IS NEVER REQUIRED FOR REFRESH/REVOKE/STATUS — session binding is auth.
# TOKEN VALUE IS NEVER WRITTEN TO ANY RESPONSE.
# =============================================================================


@router.post(
    "/media-preview/session/refresh",
    response_model=MediaPreviewSessionRefreshResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def refresh_preview_session(body: MediaPreviewSessionRefreshRequest, request: Request):
    """Extend the TTL of an existing valid session ticket.

    TOKEN IS NOT REQUIRED — the session_id itself acts as the credential.
    SESSION IS BOUND TO THE CLIENT HOST that created it.
    FRAME/IMAGE/VIDEO/BASE64 IS NEVER RETURNED.
    """
    svc = request.app.state.preview_session_service
    audit_svc = getattr(request.app.state, "preview_audit_service", None)
    client_host = (request.client.host if request.client else "unknown")

    updated = svc.refresh_session(body.session_id, client_host)

    if audit_svc is not None:
        audit_svc.record_event(
            request_type="session_refresh",
            decision="allow" if updated is not None else "deny",
            reason="session_refreshed" if updated is not None else "session_invalid",
            client_host=client_host,
            session_id=body.session_id,
        )

    if updated is None:
        return MediaPreviewSessionRefreshResponse(
            refreshed=False,
            reason="session_invalid",
            message="Oturum geçersiz, süresi dolmuş veya iptal edilmiş.",
        )

    return MediaPreviewSessionRefreshResponse(
        refreshed=True,
        session_id=updated.session_id,
        expires_in_seconds=svc.expires_in_seconds(updated),
        message="Önizleme oturumu yenilendi.",
    )


@router.post(
    "/media-preview/session/revoke",
    response_model=MediaPreviewSessionRevokeResponse,
    dependencies=[Depends(require_dashboard_control_access)],
)
async def revoke_preview_session(body: MediaPreviewSessionRevokeRequest, request: Request):
    """Immediately revoke a session ticket.

    TOKEN IS NOT REQUIRED.
    SESSION IS BOUND TO THE CLIENT HOST that created it.
    FRAME/IMAGE/VIDEO/BASE64 IS NEVER RETURNED.
    """
    svc = request.app.state.preview_session_service
    audit_svc = getattr(request.app.state, "preview_audit_service", None)
    client_host = (request.client.host if request.client else "unknown")

    # We accept revoke from the session's own client only
    session = svc.get_session(body.session_id, client_host=None)  # no host check — revoke is liberal
    if session is not None and session.client_host != client_host:
        # Reject cross-host revoke
        if audit_svc is not None:
            audit_svc.record_event(
                request_type="session_revoke",
                decision="deny",
                reason="wrong_client",
                client_host=client_host,
                session_id=body.session_id,
            )
        return MediaPreviewSessionRevokeResponse(
            revoked=False,
            message="Oturum bu istemciye ait değil.",
        )

    revoked = svc.revoke_session(body.session_id)

    if audit_svc is not None:
        audit_svc.record_event(
            request_type="session_revoke",
            decision="allow" if revoked else "deny",
            reason="session_revoked" if revoked else "session_not_found",
            client_host=client_host,
            session_id=body.session_id,
        )

    return MediaPreviewSessionRevokeResponse(
        revoked=revoked,
        message="Önizleme oturumu iptal edildi." if revoked else "Oturum bulunamadı veya zaten geçersiz.",
    )


@router.get("/media-preview/session/status", response_model=MediaPreviewSessionStatusResponse)
async def get_preview_session_status(
    session_id: str = Query(..., description="Session ticket ID"),
    request: Request = None,
):
    """Query remaining TTL and validity of a session ticket.

    TOKEN IS NOT REQUIRED.
    SESSION BOUND TO CLIENT HOST is checked.
    FRAME/IMAGE/VIDEO/BASE64 IS NEVER RETURNED.
    """
    svc = request.app.state.preview_session_service
    client_host = (request.client.host if request.client else "unknown")

    remaining = svc.remaining_seconds(session_id)
    is_valid = svc.validate_session(session_id, client_host)

    if is_valid:
        return MediaPreviewSessionStatusResponse(
            valid=True,
            expires_in_seconds=remaining,
            client_bound=True,
        )

    # Check without host to distinguish bound vs not-found
    session = svc.get_session(session_id)
    if session is not None:
        # Session exists but host doesn't match
        return MediaPreviewSessionStatusResponse(
            valid=False,
            expires_in_seconds=None,
            client_bound=False,
            reason="wrong_client",
        )

    return MediaPreviewSessionStatusResponse(
        valid=False,
        expires_in_seconds=None,
        client_bound=False,
        reason="session_not_found",
    )


@router.get("/media-preview/audit/recent", response_model=MediaPreviewAuditRecentResponse)
async def get_preview_audit_recent(
    limit: int = Query(default=20, ge=1, le=100),
    request: Request = None,
):
    """Return recent preview access audit events (metadata-only).

    Development/demo use only.
    TOKEN IS NEVER INCLUDED IN RESPONSE.
    FRAME/IMAGE/VIDEO/BASE64 IS NEVER INCLUDED IN RESPONSE.
    session_id is masked (first 8 chars only).
    client_host is normalized to 'local' or 'non-local'.
    """
    audit_svc = getattr(request.app.state, "preview_audit_service", None)
    if audit_svc is None:
        return MediaPreviewAuditRecentResponse(events=[], count=0)

    raw_events = audit_svc.list_recent(limit=limit)
    events = [
        MediaPreviewAuditEventResponse(
            audit_id=e["audit_id"],
            request_type=e["request_type"],
            decision=e["decision"],
            reason=e["reason"],
            local_client=e["local_client"],
            token_present=e["token_present"],
            operator_consent=e["operator_consent"],
            preview_enabled=e["preview_enabled"],
            stream_allowed=e["stream_allowed"],
            session_id_masked=e["session_id_masked"],
            client_host_masked=e["client_host_masked"],
        )
        for e in raw_events
    ]
    return MediaPreviewAuditRecentResponse(events=events, count=len(events))
