#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 5D: Local Demo / Smoke Script
====================================================

Gerçek kamera, MediaPipe veya YOLO gerektirmeden uçtan uca temel
API akışını doğrular. Tüm iletişim HTTP üzerinden yapılır.

Kullanım:
    python3.11 scripts/demo_smoke.py
    python3.11 scripts/demo_smoke.py --base-url http://127.0.0.1:8000

Çıkış kodu:
    0 → tüm adımlar PASS
    1 → herhangi bir adım FAIL (veya sunucu erişilemiyor)
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any


# ---------------------------------------------------------------------------
# ANSI renk sabitleri (TTY yoksa devre dışı bırakılır)
# ---------------------------------------------------------------------------

_USE_COLOR = sys.stdout.isatty()

_GREEN = "\033[32m" if _USE_COLOR else ""
_RED = "\033[31m" if _USE_COLOR else ""
_BOLD = "\033[1m" if _USE_COLOR else ""
_RESET = "\033[0m" if _USE_COLOR else ""

# ---------------------------------------------------------------------------
# Sabit zaman damgaları (deterministik smoke senaryosu)
# ---------------------------------------------------------------------------

T0 = "2026-05-23T10:00:00Z"
T1 = "2026-05-23T10:00:01.600Z"
TARGET_ZONE = "seat-a1"

# ---------------------------------------------------------------------------
# Yardımcı HTTP işlevleri (saf urllib – yeni bağımlılık yok)
# ---------------------------------------------------------------------------


class HTTPError(Exception):
    """HTTP isteği beklenmeyen durum kodu döndürdüğünde fırlatılır."""

    def __init__(self, method: str, url: str, status: int, body: str) -> None:
        self.method = method
        self.url = url
        self.status = status
        self.body = body
        super().__init__(f"{method} {url} → HTTP {status}")


def _request(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    *,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """Basit JSON HTTP istek/yanıt sarmalayıcısı.

    Args:
        method: HTTP metodu ("GET", "POST", …).
        url: Tam URL.
        payload: JSON gövdesi (POST vb. için).
        timeout: Saniye cinsinden zaman aşımı süresi.

    Returns:
        Ayrıştırılmış JSON yanıt gövdesi.

    Raises:
        ConnectionError: Sunucuya ulaşılamazsa.
        HTTPError: Başarısız HTTP durum kodunda.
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
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        raise HTTPError(method, url, exc.code, raw) from exc
    except (urllib.error.URLError, OSError) as exc:
        raise ConnectionError(
            f"Sunucuya bağlanılamadı: {url}\n"
            f"Lütfen uvicorn'u başlatın:  uvicorn app.main:app --reload\n"
            f"Detay: {exc}"
        ) from exc


def http_get(base_url: str, path: str, **kw: Any) -> dict[str, Any]:
    return _request("GET", f"{base_url}{path}", **kw)


def http_post(
    base_url: str, path: str, payload: dict[str, Any] | None = None, **kw: Any
) -> dict[str, Any]:
    return _request("POST", f"{base_url}{path}", payload, **kw)


# ---------------------------------------------------------------------------
# PASS / FAIL raporlama yardımcıları
# ---------------------------------------------------------------------------


def pass_step(msg: str) -> None:
    print(f"{_GREEN}[PASS]{_RESET} {msg}")


def fail_step(msg: str) -> None:
    print(f"{_RED}[FAIL]{_RESET} {msg}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Smoke adımları (test edilebilir saf fonksiyonlar)
# ---------------------------------------------------------------------------


def step_health(base_url: str) -> bool:
    """GET /health → status==ok doğrulaması."""
    try:
        data = http_get(base_url, "/health")
    except ConnectionError as exc:
        fail_step(f"health – sunucu erişilemiyor:\n  {exc}")
        return False
    except HTTPError as exc:
        fail_step(f"health – HTTP {exc.status}: {exc.body[:200]}")
        return False

    if data.get("status") != "ok":
        fail_step(f"health – beklenen status='ok', gelen: {data.get('status')!r}")
        return False

    pass_step("health ok")
    return True


def step_zones(base_url: str) -> int:
    """GET /zones → zone sayısını döner; 0 ise hata basar.

    Returns:
        Yüklenen zone sayısı (hata durumunda -1).
    """
    try:
        data = http_get(base_url, "/zones")
    except (ConnectionError, HTTPError) as exc:
        fail_step(f"zones – {exc}")
        return -1

    zones = data.get("zones", [])
    count = len(zones)
    if count == 0:
        fail_step("zones – hiç zone yüklenmedi")
        return 0

    # seat-a1 zone'un gerçekten mevcut olup olmadığını kontrol et
    zone_ids = [z.get("zone_id") for z in zones]
    if TARGET_ZONE not in zone_ids:
        fail_step(
            f"zones – '{TARGET_ZONE}' bulunamadı. Mevcut zone'lar: {zone_ids}"
        )
        return -1

    pass_step(f"zones loaded: {count}")
    return count


def step_reset(base_url: str) -> bool:
    """POST /events/reset → tüm zone'lar IDLE durumunda olmalı."""
    try:
        data = http_post(base_url, "/events/reset")
    except (ConnectionError, HTTPError) as exc:
        fail_step(f"reset – {exc}")
        return False

    events = data.get("events", [])
    non_idle = [e for e in events if e.get("state") != "IDLE"]
    if non_idle:
        fail_step(f"reset – bazı zone'lar IDLE değil: {[e['zone_id'] for e in non_idle]}")
        return False

    pass_step("state reset")
    return True


def step_mock_sequence(base_url: str) -> bool:
    """POST /events/mock-sequence → seat-a1'i ACTIVE_REQUEST'e geçirir."""
    payload = {
        "sequence": [
            {
                "zone_id": TARGET_ZONE,
                "hand_raised": True,
                "confidence": 0.95,
                "observed_at": T0,
            },
            {
                "zone_id": TARGET_ZONE,
                "hand_raised": True,
                "confidence": 0.96,
                "observed_at": T1,
            },
        ]
    }
    try:
        data = http_post(base_url, "/events/mock-sequence", payload)
    except (ConnectionError, HTTPError) as exc:
        fail_step(f"mock-sequence – {exc}")
        return False

    results = data.get("results", [])
    if len(results) < 2:
        fail_step(f"mock-sequence – beklenen 2 sonuç, gelen: {len(results)}")
        return False

    # İkinci observation ACTIVE_REQUEST üretmeli
    last_event = results[-1].get("event") or {}
    state = last_event.get("state", "")
    if state != "ACTIVE_REQUEST":
        fail_step(
            f"mock-sequence – beklenen ACTIVE_REQUEST, gelen: {state!r}\n"
            f"  (İpucu: raise_confirmation_seconds > 1.6s olabilir; "
            f"veya zone_id eşleşmiyor)"
        )
        return False

    pass_step(f"mock sequence activated {TARGET_ZONE}")
    return True


def step_active_request(base_url: str) -> bool:
    """GET /events/active → seat-a1 ACTIVE_REQUEST doğrulaması."""
    try:
        data = http_get(base_url, "/events/active")
    except (ConnectionError, HTTPError) as exc:
        fail_step(f"active-events – {exc}")
        return False

    active = data.get("active", [])
    active_ids = {item.get("zone_id") for item in active}

    if TARGET_ZONE not in active_ids:
        fail_step(
            f"active-events – '{TARGET_ZONE}' aktif değil. "
            f"Aktif zone'lar: {active_ids or '(boş)'}"
        )
        return False

    # Durumu da doğrula
    target = next(
        (item for item in active if item.get("zone_id") == TARGET_ZONE), None
    )
    if target and target.get("state") != "ACTIVE_REQUEST":
        fail_step(
            f"active-events – '{TARGET_ZONE}' beklenen ACTIVE_REQUEST, "
            f"gelen: {target.get('state')!r}"
        )
        return False

    pass_step(f"ACTIVE_REQUEST confirmed: {TARGET_ZONE}")
    return True


def step_queue_count(base_url: str, expected: int) -> bool:
    """GET /queue → count == expected doğrulaması."""
    try:
        data = http_get(base_url, "/queue")
    except (ConnectionError, HTTPError) as exc:
        fail_step(f"queue – {exc}")
        return False

    count = data.get("count", -1)
    if count != expected:
        fail_step(f"queue count: beklenen {expected}, gelen {count}")
        return False

    pass_step(f"queue count: {count}")
    return True


def step_assign(base_url: str) -> bool:
    """POST /events/seat-a1/assign → ASSIGNED durumuna geçiş."""
    try:
        data = http_post(base_url, f"/events/{TARGET_ZONE}/assign", {})
    except HTTPError as exc:
        fail_step(f"assign {TARGET_ZONE} – HTTP {exc.status}: {exc.body[:200]}")
        return False
    except ConnectionError as exc:
        fail_step(f"assign {TARGET_ZONE} – {exc}")
        return False

    state = data.get("state", "")
    if state != "ASSIGNED":
        fail_step(f"assign – beklenen ASSIGNED, gelen: {state!r}")
        return False

    pass_step(f"assigned {TARGET_ZONE}")
    return True


def step_served(base_url: str) -> bool:
    """POST /events/seat-a1/served → SERVED durumuna geçiş."""
    try:
        data = http_post(base_url, f"/events/{TARGET_ZONE}/served", {})
    except HTTPError as exc:
        fail_step(f"served {TARGET_ZONE} – HTTP {exc.status}: {exc.body[:200]}")
        return False
    except ConnectionError as exc:
        fail_step(f"served {TARGET_ZONE} – {exc}")
        return False

    state = data.get("state", "")
    if state != "SERVED":
        fail_step(f"served – beklenen SERVED, gelen: {state!r}")
        return False

    pass_step(f"served {TARGET_ZONE}")
    return True


def step_summary(base_url: str) -> dict[str, Any] | None:
    """GET /events/summary → tüm zone snapshot'larını döner."""
    try:
        data = http_get(base_url, "/events/summary")
    except (ConnectionError, HTTPError) as exc:
        fail_step(f"summary – {exc}")
        return None
    return data


# ---------------------------------------------------------------------------
# Ana demo akışı
# ---------------------------------------------------------------------------


def run_demo(base_url: str) -> bool:
    """Tüm smoke adımlarını sırayla çalıştırır.

    Returns:
        True → tüm adımlar başarılı (DEMO PASS).
        False → en az bir adım başarısız (DEMO FAIL).
    """
    base_url = base_url.rstrip("/")
    passed = True

    # ── 1. Health ────────────────────────────────────────────────────────────
    if not step_health(base_url):
        # Sunucu yoksa devam etmenin anlamı yok
        return False

    # ── 2. Zone listesi ──────────────────────────────────────────────────────
    zone_count = step_zones(base_url)
    if zone_count <= 0:
        passed = False
        # Zone yoksa mock-sequence anlamsız; yine de devam edip diğer
        # endpoint'leri test etmeye çalışabiliriz, ama mock adımı başarısız olur.

    # ── 3. State reset ───────────────────────────────────────────────────────
    if not step_reset(base_url):
        passed = False

    # ── 4. Mock sequence → ACTIVE_REQUEST ────────────────────────────────────
    if not step_mock_sequence(base_url):
        passed = False

    # ── 5. Active request doğrula ────────────────────────────────────────────
    if not step_active_request(base_url):
        passed = False

    # ── 6. Queue count == 1 ──────────────────────────────────────────────────
    if not step_queue_count(base_url, expected=1):
        passed = False

    # ── 7. Assign ────────────────────────────────────────────────────────────
    if not step_assign(base_url):
        passed = False

    # ── 8. Queue/active durumunu doğrula (assign sonrası) ───────────────────
    #      ASSIGNED öğeler active'de görünür ama queue count sıfırlanmaz;
    #      sadece queue hâlâ erişilebilir olsun diye kontrol ediyoruz.
    try:
        http_get(base_url, "/queue")
        pass_step("queue reachable after assign")
    except (ConnectionError, HTTPError) as exc:
        fail_step(f"queue after assign – {exc}")
        passed = False

    # ── 9. Served ────────────────────────────────────────────────────────────
    if not step_served(base_url):
        passed = False

    # ── 10. Summary ──────────────────────────────────────────────────────────
    summary = step_summary(base_url)
    if summary is None:
        passed = False
    else:
        events = summary.get("events", [])
        target_snap = next(
            (e for e in events if e.get("zone_id") == TARGET_ZONE), None
        )
        if target_snap:
            served_state = target_snap.get("state", "")
            raise_count = target_snap.get("raise_count", 0)
            print(
                f"       summary: {TARGET_ZONE} → state={served_state}, "
                f"raise_count={raise_count}"
            )
        else:
            print(f"       summary: '{TARGET_ZONE}' bulunamadı (beklenmedik)")

    # ── Sonuç ────────────────────────────────────────────────────────────────
    print()
    if passed:
        print(f"{_BOLD}{_GREEN}DEMO PASS{_RESET}")
    else:
        print(f"{_BOLD}{_RED}DEMO FAIL{_RESET}", file=sys.stderr)

    return passed


# ---------------------------------------------------------------------------
# CLI giriş noktası
# ---------------------------------------------------------------------------


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "RaiseTrack AI Evre 5D – Local Demo / Smoke Script\n"
            "Gerçek kamera, MediaPipe veya YOLO gerektirmez."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="API sunucu adresi (varsayılan: http://127.0.0.1:8000)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Komut satırı giriş noktası.

    Returns:
        0 → PASS, 1 → FAIL
    """
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    print(f"RaiseTrack AI – Demo Smoke  [{args.base_url}]")
    print("-" * 50)

    success = run_demo(args.base_url)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
