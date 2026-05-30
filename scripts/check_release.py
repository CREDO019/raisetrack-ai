#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 6.5: Release Contract Check
=================================================

Çalışan bir sunucuya karşı release sözleşmesini doğrular:
  - Kritik endpoint'ler 200 döner
  - Yasak raw-media endpoint'ler 404 döner
  - Mock sequence ACTIVE_REQUEST üretir
  - Queue count >= 1

Kullanım:
    python3.11 scripts/check_release.py
    python3.11 scripts/check_release.py --base-url http://127.0.0.1:8000

Çıkış kodu:
    0 → RELEASE CHECK PASS
    1 → RELEASE CHECK FAIL (veya sunucu erişilemiyor)
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any

# ─────────────────────────────────────────────────────────────────────────────
# ANSI renk sabitleri
# ─────────────────────────────────────────────────────────────────────────────

_COLOR = sys.stdout.isatty()
_GREEN = "\033[32m" if _COLOR else ""
_RED   = "\033[31m" if _COLOR else ""
_BOLD  = "\033[1m"  if _COLOR else ""
_RESET = "\033[0m"  if _COLOR else ""

# ─────────────────────────────────────────────────────────────────────────────
# Deterministik mock-sequence payload
# ─────────────────────────────────────────────────────────────────────────────

_MOCK_SEQUENCE = {
    "sequence": [
        {"zone_id": "seat-a1", "hand_raised": True, "confidence": 0.95,
         "observed_at": "2026-05-23T10:00:00Z"},
        {"zone_id": "seat-a1", "hand_raised": True, "confidence": 0.96,
         "observed_at": "2026-05-23T10:00:01.600Z"},
    ]
}

# ─────────────────────────────────────────────────────────────────────────────
# HTTP yardımcıları (saf urllib)
# ─────────────────────────────────────────────────────────────────────────────


def _request(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    *,
    timeout: float = 10.0,
) -> tuple[int, dict[str, Any]]:
    """HTTP isteği gönderir; (status_code, body_dict) döner.

    Bağlantı hatası → ConnectionError fırlatır.
    HTTP hataları → (status_code, {}) döner (fırlatmaz).
    """
    data: bytes | None = None
    headers: dict[str, str] = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode()
            content_type = resp.headers.get("Content-Type", "")
            if raw.strip() and "json" in content_type:
                body = json.loads(raw)
            elif raw.strip():
                # HTML veya diğer yanıt türleri için raw string sakla
                try:
                    body = json.loads(raw)
                except json.JSONDecodeError:
                    body = {"_raw": raw[:200]}
            else:
                body = {}
            return resp.status, body
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        try:
            body = json.loads(raw)
        except Exception:
            body = {}
        return exc.code, body
    except (urllib.error.URLError, OSError) as exc:
        raise ConnectionError(
            f"Sunucuya bağlanılamadı: {url}\n"
            f"Önce uvicorn'u başlatın:  uvicorn app.main:app --reload\n"
            f"Detay: {exc}"
        ) from exc


def http_get(base: str, path: str) -> tuple[int, dict[str, Any]]:
    return _request("GET", f"{base}{path}")


def http_post(base: str, path: str, payload: dict | None = None) -> tuple[int, dict[str, Any]]:
    return _request("POST", f"{base}{path}", payload)


# ─────────────────────────────────────────────────────────────────────────────
# Raporlama
# ─────────────────────────────────────────────────────────────────────────────


def _pass(msg: str) -> None:
    print(f"{_GREEN}[PASS]{_RESET} {msg}")


def _fail(msg: str) -> None:
    print(f"{_RED}[FAIL]{_RESET} {msg}", file=sys.stderr)


# ─────────────────────────────────────────────────────────────────────────────
# Kontrol fonksiyonları (test edilebilir saf fonksiyonlar)
# ─────────────────────────────────────────────────────────────────────────────


def check_returns_200(base: str, path: str, label: str | None = None) -> bool:
    """Verilen path'in 200 döndürdüğünü doğrular."""
    label = label or path
    status, _ = http_get(base, path)
    if status == 200:
        _pass(f"{label} → {status}")
        return True
    _fail(f"{label} → beklenen 200, gelen {status}")
    return False


def check_returns_404(base: str, path: str, label: str | None = None) -> bool:
    """Verilen path'in 404 döndürdüğünü (endpoint yok) doğrular."""
    label = label or path
    status, _ = http_get(base, path)
    if status == 404:
        _pass(f"{label} → 404 (doğru: endpoint yok)")
        return True
    _fail(
        f"{label} → beklenen 404, gelen {status}. "
        f"Bu endpoint raw media döndürmemeli!"
    )
    return False


def check_reset(base: str) -> bool:
    """POST /events/reset → 200 ve tüm zone'lar IDLE."""
    status, body = http_post(base, "/events/reset")
    if status != 200:
        _fail(f"events/reset → beklenen 200, gelen {status}")
        return False
    events = body.get("events", [])
    non_idle = [e for e in events if e.get("state") != "IDLE"]
    if non_idle:
        _fail(f"events/reset → bazı zone'lar IDLE değil: {[e['zone_id'] for e in non_idle]}")
        return False
    _pass("events/reset → 200")
    return True


def check_mock_sequence_active_request(base: str) -> bool:
    """POST /events/mock-sequence → son sonuç ACTIVE_REQUEST olmalı."""
    status, body = http_post(base, "/events/mock-sequence", _MOCK_SEQUENCE)
    if status != 200:
        _fail(f"mock-sequence → beklenen 200, gelen {status}")
        return False

    results = body.get("results", [])
    if len(results) < 2:
        _fail(f"mock-sequence → beklenen ≥2 sonuç, gelen {len(results)}")
        return False

    last_event = results[-1].get("event") or {}
    state = last_event.get("state", "")
    if state != "ACTIVE_REQUEST":
        _fail(f"mock-sequence → beklenen ACTIVE_REQUEST, gelen {state!r}")
        return False

    _pass("mock-sequence → ACTIVE_REQUEST")
    return True


def check_queue_count_gte_one(base: str) -> bool:
    """GET /queue → count >= 1 olmalı."""
    status, body = http_get(base, "/queue")
    if status != 200:
        _fail(f"queue → beklenen 200, gelen {status}")
        return False
    count = body.get("count", 0)
    if count < 1:
        _fail(f"queue count → beklenen >= 1, gelen {count}")
        return False
    _pass(f"queue count >= 1 (gelen: {count})")
    return True


# ─────────────────────────────────────────────────────────────────────────────
# Ana kontrol akışı
# ─────────────────────────────────────────────────────────────────────────────


def run_release_check(base_url: str) -> bool:
    """Tüm release contract kontrollerini çalıştırır.

    Returns:
        True → RELEASE CHECK PASS
        False → RELEASE CHECK FAIL
    """
    base = base_url.rstrip("/")
    passed = True

    # ── 1. Kritik endpoint'ler 200 döner ──────────────────────────────────────
    for path, label in [
        ("/health",          "health"),
        ("/camera/status",   "camera/status"),
        ("/zones",           "zones"),
        ("/dashboard/",      "dashboard"),
    ]:
        if not check_returns_200(base, path, label):
            passed = False
            if path == "/health":
                # Sunucu yoksa devam etmenin anlamı yok
                return False

    # ── 2. Yasak raw-media endpoint'ler 404 döner ─────────────────────────────
    for path in ["/camera/frame", "/camera/snapshot", "/camera/stream"]:
        if not check_returns_404(base, path):
            passed = False

    # ── 3. State reset ────────────────────────────────────────────────────────
    if not check_reset(base):
        passed = False

    # ── 4. Mock sequence → ACTIVE_REQUEST ────────────────────────────────────
    if not check_mock_sequence_active_request(base):
        passed = False

    # ── 5. Queue count >= 1 ───────────────────────────────────────────────────
    if not check_queue_count_gte_one(base):
        passed = False

    return passed


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "RaiseTrack AI Evre 6.5 – Release Contract Check\n"
            "Çalışan sunucuya karşı release sözleşmesini doğrular."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="API sunucu adresi (varsayılan: http://127.0.0.1:8000)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    """CLI giriş noktası. 0 → PASS, 1 → FAIL."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    base = args.base_url

    print(f"RaiseTrack AI – Release Check  [{base}]")
    print("=" * 50)

    try:
        success = run_release_check(base)
    except ConnectionError as exc:
        print(f"\n{_RED}[FAIL]{_RESET} Sunucuya bağlanılamadı:\n  {exc}", file=sys.stderr)
        print(f"\n{_BOLD}{_RED}RELEASE CHECK FAIL{_RESET}", file=sys.stderr)
        return 1

    print()
    if success:
        print(f"{_BOLD}{_GREEN}RELEASE CHECK PASS{_RESET}")
    else:
        print(f"{_BOLD}{_RED}RELEASE CHECK FAIL{_RESET}", file=sys.stderr)

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
