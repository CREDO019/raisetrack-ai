#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 9A.1: Preview Policy Check
================================================

Policy dokümanlarının ve config'in güvenli varsayılanları koruduğunu doğrular.

Kontroller:
  - Zorunlu policy dokümanları mevcut
  - media_preview.example.json güvenli varsayılanlar içeriyor
  - Dokümanlar zorunlu güvenlik ifadelerini içeriyor
  - Raw endpoint'lerin kapalı olduğu beyan ediliyor

Kullanım:
    python3.11 scripts/check_preview_policy.py
    python3.11 scripts/check_preview_policy.py --root /path/to/raisetrack-ai

Çıkış kodu:
    0 → PREVIEW POLICY CHECK PASS
    1 → PREVIEW POLICY CHECK FAIL
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# ─────────────────────────────────────────────────────────────────────────────
# ANSI renk sabitleri
# ─────────────────────────────────────────────────────────────────────────────

_COLOR = sys.stdout.isatty()
_GREEN = "\033[32m" if _COLOR else ""
_RED   = "\033[31m" if _COLOR else ""
_BOLD  = "\033[1m"  if _COLOR else ""
_RESET = "\033[0m"  if _COLOR else ""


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


def check_doc_exists(root: Path, relative_path: str) -> bool:
    """Belirtilen dokümanın var olduğunu kontrol eder."""
    target = root / relative_path
    if target.exists():
        _pass(f"{relative_path} mevcut")
        return True
    _fail(f"{relative_path} bulunamadı")
    return False


def check_config_exists(root: Path) -> bool:
    """configs/media_preview.example.json dosyasının var olduğunu kontrol eder."""
    return check_doc_exists(root, "configs/media_preview.example.json")


def load_preview_config(root: Path) -> dict | None:
    """configs/media_preview.example.json dosyasını yükler."""
    config_path = root / "configs" / "media_preview.example.json"
    if not config_path.exists():
        return None
    try:
        with config_path.open(encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def check_config_field_false(config: dict, field: str) -> bool:
    """Config alanının False olduğunu doğrular."""
    value = config.get(field)
    if value is False:
        _pass(f"config.{field} = false (güvenli)")
        return True
    _fail(f"config.{field} = {value!r} — false olmalı!")
    return False


def check_config_safe_defaults(root: Path) -> bool:
    """Tüm config güvenlik varsayılanlarını doğrular."""
    config = load_preview_config(root)
    if config is None:
        _fail("configs/media_preview.example.json yüklenemedi")
        return False

    passed = True

    # Zorunlu false alanları
    for field in [
        "media_preview_enabled",
        "media_preview_allow_recording",
        "media_preview_allow_snapshot",
        "media_preview_allow_stream",
        "production_allowed",
    ]:
        if not check_config_field_false(config, field):
            passed = False

    # intended_use kontrolü
    intended_use = config.get("intended_use", "")
    if intended_use == "local_calibration_only":
        _pass(f"config.intended_use = {intended_use!r} (doğru)")
    else:
        _fail(f"config.intended_use = {intended_use!r} — 'local_calibration_only' olmalı")
        passed = False

    return passed


def check_doc_contains_phrase(root: Path, relative_path: str, phrase: str) -> bool:
    """Dokümanın belirtilen ifadeyi içerip içermediğini kontrol eder."""
    target = root / relative_path
    if not target.exists():
        _fail(f"{relative_path} bulunamadı — ifade kontrol edilemiyor: {phrase!r}")
        return False
    content = target.read_text(encoding="utf-8").lower()
    phrase_lower = phrase.lower()
    if phrase_lower in content:
        _pass(f"{relative_path} içeriyor: {phrase!r}")
        return True
    _fail(f"{relative_path} içermiyor: {phrase!r}")
    return False


def check_privacy_phrases(root: Path) -> bool:
    """
    Dokümanların zorunlu güvenlik ifadelerini içerdiğini doğrular.
    'yüz tanıma yok', 'kişi kimliği yok', 'görüntü kaydı yok' ifadeleri.
    """
    passed = True

    # Her doküman için kontrol edilecek (dokuman_yolu, zorunlu ifade) çiftleri
    checks = [
        # MEDIA_PREVIEW_POLICY.md
        ("MEDIA_PREVIEW_POLICY.md", "yüz tanıma yok"),
        ("MEDIA_PREVIEW_POLICY.md", "kişi kimliği"),
        ("MEDIA_PREVIEW_POLICY.md", "görüntü kaydı yok"),
        # PREVIEW_THREAT_MODEL.md
        ("PREVIEW_THREAT_MODEL.md", "yüz tanıma"),
        ("PREVIEW_THREAT_MODEL.md", "kişi kimliği"),
        ("PREVIEW_THREAT_MODEL.md", "görüntü kaydı"),
        # PREVIEW_OPERATOR_CONSENT.md
        ("PREVIEW_OPERATOR_CONSENT.md", "yüz tanıma"),
        ("PREVIEW_OPERATOR_CONSENT.md", "kayıt yapılmayacak"),
        ("PREVIEW_OPERATOR_CONSENT.md", "katılımcı"),
        # PREVIEW_AUDIT_POLICY.md
        ("PREVIEW_AUDIT_POLICY.md", "frame"),
        ("PREVIEW_AUDIT_POLICY.md", "base64"),
        ("PREVIEW_AUDIT_POLICY.md", "token"),
    ]

    for doc, phrase in checks:
        if not check_doc_contains_phrase(root, doc, phrase):
            passed = False

    return passed


def check_raw_endpoint_policy(root: Path) -> bool:
    """
    MEDIA_PREVIEW_POLICY.md dosyasının raw endpoint'lerin kapalı olduğunu
    belirttiğini doğrular.
    """
    passed = True
    raw_endpoints = [
        "/camera/frame",
        "/camera/snapshot",
        "/camera/stream",
        "/loop/frame",
        "/loop/snapshot",
        "/loop/stream",
    ]
    policy_path = "MEDIA_PREVIEW_POLICY.md"
    target = root / policy_path
    if not target.exists():
        _fail(f"{policy_path} bulunamadı — raw endpoint kontrolü yapılamıyor")
        return False

    content = target.read_text(encoding="utf-8")
    for ep in raw_endpoints:
        if ep in content:
            _pass(f"{policy_path} raw endpoint'i belgeler: {ep}")
        else:
            _fail(f"{policy_path} içinde raw endpoint belgelenmemiş: {ep}")
            passed = False

    return passed


def check_default_disabled_phrases(root: Path) -> bool:
    """
    Policy dokümanlarında 'default kapalı', 'local-only', 'token' ifadelerinin
    varlığını doğrular.
    """
    passed = True
    checks = [
        ("MEDIA_PREVIEW_POLICY.md", "varsayılan"),
        ("MEDIA_PREVIEW_POLICY.md", "local"),
        ("MEDIA_PREVIEW_POLICY.md", "token"),
        ("PREVIEW_THREAT_MODEL.md", "default kapalı"),
        ("PREVIEW_THREAT_MODEL.md", "local-only"),
        ("PREVIEW_THREAT_MODEL.md", "token"),
        ("PREVIEW_OPERATOR_CONSENT.md", "local"),
        ("PREVIEW_OPERATOR_CONSENT.md", "token"),
    ]
    for doc, phrase in checks:
        if not check_doc_contains_phrase(root, doc, phrase):
            passed = False
    return passed


# ─────────────────────────────────────────────────────────────────────────────
# Ana kontrol akışı
# ─────────────────────────────────────────────────────────────────────────────


def run_preview_policy_check(root: Path) -> bool:
    """
    Tüm preview policy kontrollerini çalıştırır.

    Returns:
        True  → PREVIEW POLICY CHECK PASS
        False → PREVIEW POLICY CHECK FAIL
    """
    passed = True

    # ── 1. Zorunlu dokümanlar mevcut ──────────────────────────────────────────
    print("\n── 1. Zorunlu Dokümanlar ──")
    for doc in [
        "MEDIA_PREVIEW_POLICY.md",
        "PREVIEW_THREAT_MODEL.md",
        "PREVIEW_OPERATOR_CONSENT.md",
        "PREVIEW_AUDIT_POLICY.md",
    ]:
        if not check_doc_exists(root, doc):
            passed = False

    # ── 2. Config dosyası mevcut ───────────────────────────────────────────────
    print("\n── 2. Config Dosyası ──")
    if not check_config_exists(root):
        passed = False

    # ── 3. Config güvenli varsayılanlar ───────────────────────────────────────
    print("\n── 3. Config Güvenli Varsayılanlar ──")
    if not check_config_safe_defaults(root):
        passed = False

    # ── 4. Zorunlu gizlilik ifadeleri ─────────────────────────────────────────
    print("\n── 4. Zorunlu Gizlilik İfadeleri ──")
    if not check_privacy_phrases(root):
        passed = False

    # ── 5. Raw endpoint politikası ────────────────────────────────────────────
    print("\n── 5. Raw Endpoint Politikası ──")
    if not check_raw_endpoint_policy(root):
        passed = False

    # ── 6. Default kapalı / local-only / token ifadeleri ─────────────────────
    print("\n── 6. Default Kapalı / Local-Only / Token İfadeleri ──")
    if not check_default_disabled_phrases(root):
        passed = False

    return passed


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "RaiseTrack AI Evre 9A.1 – Preview Policy Check\n"
            "Policy dokümanlarının ve config'in güvenli varsayılanları koruduğunu doğrular."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "--root",
        default=None,
        help="Proje kök dizini (varsayılan: script'in iki üst dizini)",
    )
    return p


def _resolve_root(root_arg: str | None) -> Path:
    if root_arg:
        return Path(root_arg).resolve()
    # scripts/check_preview_policy.py → proje kökü
    return Path(__file__).parent.parent.resolve()


def main(argv: list[str] | None = None) -> int:
    """CLI giriş noktası. 0 → PASS, 1 → FAIL."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    root = _resolve_root(args.root)

    print(f"RaiseTrack AI – Preview Policy Check  [{root}]")
    print("=" * 55)

    success = run_preview_policy_check(root)

    print()
    if success:
        print(f"{_BOLD}{_GREEN}PREVIEW POLICY CHECK PASS{_RESET}")
    else:
        print(f"{_BOLD}{_RED}PREVIEW POLICY CHECK FAIL{_RESET}", file=sys.stderr)

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
