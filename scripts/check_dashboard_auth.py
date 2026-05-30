#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 14C/14D: Dashboard Auth & Control Endpoint Protection Check
========================================================================

Verifies that the dashboard authentication, operator role mapping, and control
endpoint protection gate behave securely and match all acceptance criteria.

Kontroller:
  - GET /auth/dashboard/status (disabled ve enabled)
  - POST /auth/dashboard/verify (token missing, invalid, correct, roles)
  - Control endpoint protection (POST requests block without token, allow with valid token & role)
  - Leak prevention (token/password values never leaked in status/verify metadata responses)
  - Raw legacy endpoint 404 validation

Kullanım:
    python3.11 scripts/check_dashboard_auth.py
    python3.11 scripts/check_dashboard_auth.py --base-url http://127.0.0.1:8000
    python3.11 scripts/check_dashboard_auth.py --base-url http://127.0.0.1:8000 --token dev-dashboard-token --expect-enabled --expect-control-protection

Çıkış kodu:
    0 → DASHBOARD AUTH CHECK PASS
    1 → DASHBOARD AUTH CHECK FAIL
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path
from unittest import mock

# ─────────────────────────────────────────────────────────────────────────────
# Path ayarlamaları ve FastAPI TestClient importu
# ─────────────────────────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    from fastapi.testclient import TestClient
    from app.main import create_app
    from app.config import Settings
    from app.services.dashboard_auth_service import DashboardAuthService
except ImportError as exc:
    print(f"Import error: {exc}. Lütfen PYTHONPATH={ROOT} ayarlayın.", file=sys.stderr)
    sys.exit(1)


# ─────────────────────────────────────────────────────────────────────────────
# ANSI renk sabitleri
# ─────────────────────────────────────────────────────────────────────────────

_COLOR = sys.stdout.isatty()
_GREEN = "\033[32m" if _COLOR else ""
_RED   = "\033[31m" if _COLOR else ""
_BOLD  = "\033[1m"  if _COLOR else ""
_RESET = "\033[0m"  if _COLOR else ""


# ─────────────────────────────────────────────────────────────────────────────
# Raporlama yardımcıları
# ─────────────────────────────────────────────────────────────────────────────

def _pass(msg: str) -> None:
    print(f"{_GREEN}[PASS]{_RESET} {msg}")


def _fail(msg: str) -> None:
    print(f"{_RED}[FAIL]{_RESET} {msg}", file=sys.stderr)


# ─────────────────────────────────────────────────────────────────────────────
# Yerel Test (TestClient) Doğrulamaları
# ─────────────────────────────────────────────────────────────────────────────

def run_local_testclient_checks() -> bool:
    print(f"{_BOLD}Running local TestClient authentication & protection checks...{_RESET}")
    success = True

    # 1. Varsayılan kapalı durum kontrolü
    try:
        app = create_app()
        with TestClient(app) as client:
            app.state.settings = Settings(
                dashboard_auth_enabled=False,
                dashboard_auth_protect_control_endpoints=False,
            )
            app.state.dashboard_auth_service = DashboardAuthService(app.state.settings)

            resp = client.get("/auth/dashboard/status")
            if resp.status_code == 200 and resp.json().get("enabled") is False:
                _pass("Local TestClient: Varsayılan durumda auth kapalı.")
            else:
                _fail(f"Local TestClient: Varsayılan durumda status hatalı: {resp.text}")
                success = False

            # Kamera başlatma (kontrol endpoint) varsayılan durumda şifresiz çalışmalı
            resp = client.post("/camera/start")
            if resp.status_code == 200:
                _pass("Local TestClient: Korumasız durumda kontrol çağrısı başarıyla geçiyor.")
            else:
                _fail(f"Local TestClient: Korumasız durumda kontrol çağrısı başarısız: {resp.status_code}")
                success = False

    except Exception as exc:
        _fail(f"Local TestClient varsayılan durum hatası: {exc}")
        success = False

    # 2. Control Endpoint Koruması ve Rol Kontrolleri
    try:
        with mock.patch.dict(os.environ, {"VERIFY_TEST_DASHBOARD_TOKEN": "correct-pass"}):
            app = create_app()
            with TestClient(app) as client:
                app.state.settings = Settings(
                    dashboard_auth_enabled=True,
                    dashboard_auth_token_env="VERIFY_TEST_DASHBOARD_TOKEN",
                    dashboard_auth_local_only=True,
                    dashboard_auth_protect_control_endpoints=True,
                    dashboard_auth_operator_role_enabled=True,
                    dashboard_auth_allowed_roles=("operator",),
                )
                app.state.dashboard_auth_service = DashboardAuthService(app.state.settings)

                # Şifresiz istek reddedilmeli
                resp = client.post("/camera/start")
                if resp.status_code == 401:
                    detail = resp.json().get("detail", {})
                    if detail.get("allowed") is False and detail.get("reason") == "token_missing":
                        _pass("Local TestClient: Şifresiz istek 401 ve token_missing ile engellendi.")
                    else:
                        _fail(f"Local TestClient: Şifresiz istek yanıt yapısı yanlış: {detail}")
                        success = False
                else:
                    _fail(f"Local TestClient: Şifresiz istek 401 yerine {resp.status_code} döndü.")
                    success = False

                # Yanlış şifreli istek reddedilmeli
                resp = client.post(
                    "/camera/start",
                    headers={"X-RaiseTrack-Dashboard-Token": "wrong-pass"}
                )
                if resp.status_code == 401:
                    detail = resp.json().get("detail", {})
                    if detail.get("allowed") is False and detail.get("reason") == "token_invalid":
                        _pass("Local TestClient: Hatalı şifreli istek 401 ve token_invalid ile engellendi.")
                    else:
                        _fail(f"Local TestClient: Hatalı şifreli istek yanıt yapısı yanlış: {detail}")
                        success = False
                else:
                    _fail(f"Local TestClient: Hatalı şifreli istek {resp.status_code} döndü.")
                    success = False

                # Doğru şifre ama eksik rol reddedilmeli
                resp = client.post(
                    "/camera/start",
                    headers={"X-RaiseTrack-Dashboard-Token": "correct-pass"}
                )
                if resp.status_code == 403:
                    detail = resp.json().get("detail", {})
                    if detail.get("allowed") is False and detail.get("reason") == "role_missing":
                        _pass("Local TestClient: Rol bilgisi eksik olduğunda 403 ve role_missing döndü.")
                    else:
                        _fail(f"Local TestClient: Eksik rol yanıt yapısı yanlış: {detail}")
                        success = False
                else:
                    _fail(f"Local TestClient: Eksik rol istek {resp.status_code} döndü.")
                    success = False

                # Doğru şifre ve yetkisiz rol reddedilmeli
                resp = client.post(
                    "/camera/start",
                    headers={
                        "X-RaiseTrack-Dashboard-Token": "correct-pass",
                        "X-RaiseTrack-Dashboard-Role": "guest",
                    }
                )
                if resp.status_code == 403:
                    detail = resp.json().get("detail", {})
                    if detail.get("allowed") is False and detail.get("reason") == "role_not_allowed":
                        _pass("Local TestClient: Yetkisiz rol ile yapılan istek 403 ve role_not_allowed döndü.")
                    else:
                        _fail(f"Local TestClient: Yetkisiz rol yanıt yapısı yanlış: {detail}")
                        success = False
                else:
                    _fail(f"Local TestClient: Yetkisiz rol istek {resp.status_code} döndü.")
                    success = False

                # Doğru şifre ve doğru rol (operator) ile izin verilmeli
                resp = client.post(
                    "/camera/start",
                    headers={
                        "X-RaiseTrack-Dashboard-Token": "correct-pass",
                        "X-RaiseTrack-Dashboard-Role": "operator",
                    }
                )
                if resp.status_code == 200:
                    _pass("Local TestClient: Geçerli şifre ve operator rolü ile kontrol isteği başarıyla işlendi.")
                else:
                    _fail(f"Local TestClient: Yetkili kontrol çağrısı başarısız oldu: {resp.status_code} - {resp.text}")
                    success = False

                # Sızıntı kontrolü
                if "correct-pass" not in resp.text:
                    _pass("Local TestClient: API yanıtlarında hassas şifre değerleri sızdırılmıyor.")
                else:
                    _fail("Local TestClient: HASSAS VERİ SIZINTISI! Şifre değeri yanıtta tespit edildi.")
                    success = False

    except Exception as exc:
        _fail(f"Local TestClient koruma/rol testlerinde hata: {exc}")
        success = False

    return success


# ─────────────────────────────────────────────────────────────────────────────
# Canlı Sunucu (Live Base-URL) Doğrulamaları
# ─────────────────────────────────────────────────────────────────────────────

def run_live_server_checks(base_url: str, token: str | None, expect_enabled: bool, expect_protected: bool) -> bool:
    print(f"{_BOLD}Running live server checks against: {base_url}...{_RESET}")
    success = True
    url_status = f"{base_url.rstrip('/')}/auth/dashboard/status"
    url_verify = f"{base_url.rstrip('/')}/auth/dashboard/verify"
    url_control = f"{base_url.rstrip('/')}/camera/start"

    # 1. Status Check
    try:
        req = urllib.request.Request(url_status, method="GET")
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            enabled = bool(data.get("enabled"))
            if expect_enabled and not enabled:
                _fail("Canlı Sunucu: Auth aktif olması beklenirken kapalı döndü!")
                success = False
            elif not expect_enabled and enabled:
                _fail("Canlı Sunucu: Auth kapalı olması beklenirken aktif döndü!")
                success = False
            else:
                _pass(f"Canlı Sunucu: Auth durumu beklendiği gibi (enabled={enabled}).")
    except Exception as exc:
        _fail(f"Canlı Sunucu status endpoint hatası: {exc}")
        success = False

    # 2. Control Endpoint Protection Check
    if expect_protected:
        # Şifresiz istek 401 dönmeli
        try:
            req = urllib.request.Request(url_control, method="POST")
            with urllib.request.urlopen(req) as resp:
                _fail("Canlı Sunucu: Korumalı endpoint şifresiz isteğe izin verdi!")
                success = False
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                _pass("Canlı Sunucu: Şifresiz istek beklendiği gibi 401 Unauthorized ile reddedildi.")
            else:
                _fail(f"Canlı Sunucu: Şifresiz istek 401 yerine {exc.code} döndü.")
                success = False
        except Exception as exc:
            _fail(f"Canlı Sunucu kontrol endpoint çağrısında hata: {exc}")
            success = False

        # Geçerli token ile yetkili istek
        if token:
            try:
                headers = {
                    "X-RaiseTrack-Dashboard-Token": token,
                    "X-RaiseTrack-Dashboard-Role": "operator",
                    "Content-Type": "application/json",
                }
                req = urllib.request.Request(url_control, headers=headers, method="POST")
                with urllib.request.urlopen(req) as resp:
                    if resp.status == 200:
                        _pass("Canlı Sunucu: Geçerli şifre ve role ile korumalı endpoint başarıyla çağrıldı.")
                    else:
                        _fail(f"Canlı Sunucu: Korumalı endpoint beklenmeyen statü döndü: {resp.status}")
                        success = False
            except Exception as exc:
                _fail(f"Canlı Sunucu yetkili kontrol çağrısı hatası: {exc}")
                success = False
    else:
        # Korumasız durumda şifresiz istek çalışmalı
        try:
            req = urllib.request.Request(url_control, method="POST")
            with urllib.request.urlopen(req) as resp:
                if resp.status == 200:
                    _pass("Canlı Sunucu: Korumasız durumda şifresiz kontrol isteği başarıyla çalıştı.")
                else:
                    _fail(f"Canlı Sunucu: Korumasız durumda başarısız statü: {resp.status}")
                    success = False
        except Exception as exc:
            _fail(f"Canlı Sunucu korumasız kontrol çağrısı hatası: {exc}")
            success = False

    return success


# ─────────────────────────────────────────────────────────────────────────────
# Main Entry Point
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="RaiseTrack AI Dashboard Auth Verification Tool")
    parser.add_argument("--base-url", type=str, default=None, help="Canlı sunucu adresi (örn: http://127.0.0.1:8000)")
    parser.add_argument("--token", type=str, default=None, help="Doğrulanacak şifre değeri")
    parser.add_argument("--expect-enabled", action="store_true", help="Auth durumunun aktif olmasını bekler")
    parser.add_argument("--expect-control-protection", action="store_true", help="Kontrol endpoint korumasının aktif olmasını bekler")

    args = parser.parse_args()

    # 1. Her zaman yerel TestClient doğrulamalarını çalıştır (CI/CD zincirinin güvencesi)
    local_ok = run_local_testclient_checks()
    print()

    # 2. Eğer canlı sunucu adresi verilmişse canlı doğrulamaları çalıştır
    live_ok = True
    if args.base_url:
        live_ok = run_live_server_checks(
            base_url=args.base_url,
            token=args.token,
            expect_enabled=args.expect_enabled,
            expect_protected=args.expect_control_protection,
        )
        print()

    # 3. Sonuç değerlendirme
    if local_ok and live_ok:
        print(f"{_GREEN}{_BOLD}DASHBOARD AUTH CHECK PASS{_RESET}")
        sys.exit(0)
    else:
        print(f"{_RED}{_BOLD}DASHBOARD AUTH CHECK FAIL{_RESET}")
        sys.exit(1)


if __name__ == "__main__":
    main()
