"""
Evre 5D: demo_smoke.py smoke testleri.

Gerçek uvicorn sunucusu gerektirmez.  API çağrıları monkeypatching ile
taklit edilir; sadece saf mantık fonksiyonları test edilir.
"""

from __future__ import annotations

import sys
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

# demo_smoke modülünü projenin scripts/ dizininden içe aktar.
# Pytest'in çalışma dizini raisetrack-ai kökü olduğunda sys.path
# scripts/ dizinini kapsamayabilir; bunu burada güvenle çözeriz.
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import demo_smoke as ds  # noqa: E402  (sys.path manipülasyonu gerekiyor)


# ---------------------------------------------------------------------------
# _request yardımcı fonksiyon testleri
# ---------------------------------------------------------------------------


class TestHttpHelpers:
    """http_get / http_post'un urllib'i doğru çağırdığını doğrular."""

    def test_http_get_calls_urlopen(self):
        fake_response = MagicMock()
        fake_response.read.return_value = b'{"status":"ok"}'
        fake_response.__enter__ = lambda s: s
        fake_response.__exit__ = MagicMock(return_value=False)

        with patch("urllib.request.urlopen", return_value=fake_response) as mock_open:
            result = ds.http_get("http://localhost:8000", "/health")

        mock_open.assert_called_once()
        assert result == {"status": "ok"}

    def test_http_post_sends_json_body(self):
        fake_response = MagicMock()
        fake_response.read.return_value = b'{"count":0}'
        fake_response.__enter__ = lambda s: s
        fake_response.__exit__ = MagicMock(return_value=False)

        with patch("urllib.request.urlopen", return_value=fake_response):
            result = ds.http_post(
                "http://localhost:8000", "/events/reset", payload=None
            )

        assert "count" in result

    def test_connection_error_raises_connection_error(self):
        import urllib.error

        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("connection refused"),
        ):
            with pytest.raises(ConnectionError):
                ds.http_get("http://localhost:8000", "/health")

    def test_http_error_raises_http_error(self):
        import urllib.error

        exc = urllib.error.HTTPError(
            url="http://localhost:8000/missing",
            code=404,
            msg="Not Found",
            hdrs=MagicMock(),  # type: ignore[arg-type]
            fp=MagicMock(read=lambda: b"not found"),
        )
        exc.read = lambda: b"not found"

        with patch("urllib.request.urlopen", side_effect=exc):
            with pytest.raises(ds.HTTPError) as exc_info:
                ds.http_get("http://localhost:8000", "/missing")

        assert exc_info.value.status == 404

    def test_empty_response_body_returns_empty_dict(self):
        fake_response = MagicMock()
        fake_response.read.return_value = b""
        fake_response.__enter__ = lambda s: s
        fake_response.__exit__ = MagicMock(return_value=False)

        with patch("urllib.request.urlopen", return_value=fake_response):
            result = ds.http_get("http://localhost:8000", "/empty")

        assert result == {}


# ---------------------------------------------------------------------------
# step_health testleri
# ---------------------------------------------------------------------------


class TestStepHealth:
    def _make_response(self, body: dict[str, Any]) -> MagicMock:
        import json

        r = MagicMock()
        r.read.return_value = json.dumps(body).encode()
        r.__enter__ = lambda s: s
        r.__exit__ = MagicMock(return_value=False)
        return r

    def test_pass_when_status_ok(self):
        with patch(
            "urllib.request.urlopen",
            return_value=self._make_response({"status": "ok"}),
        ):
            assert ds.step_health("http://localhost:8000") is True

    def test_fail_when_status_not_ok(self):
        with patch(
            "urllib.request.urlopen",
            return_value=self._make_response({"status": "degraded"}),
        ):
            assert ds.step_health("http://localhost:8000") is False

    def test_fail_on_connection_error(self):
        import urllib.error

        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("refused"),
        ):
            assert ds.step_health("http://localhost:8000") is False

    def test_fail_on_http_error(self):
        import urllib.error

        exc = urllib.error.HTTPError("url", 500, "ISE", MagicMock(), MagicMock())
        exc.read = lambda: b"server error"

        with patch("urllib.request.urlopen", side_effect=exc):
            assert ds.step_health("http://localhost:8000") is False


# ---------------------------------------------------------------------------
# step_zones testleri
# ---------------------------------------------------------------------------


def _urlopen_with(body: dict[str, Any]) -> MagicMock:
    import json

    r = MagicMock()
    r.read.return_value = json.dumps(body).encode()
    r.__enter__ = lambda s: s
    r.__exit__ = MagicMock(return_value=False)
    return r


class TestStepZones:
    def test_returns_count_when_target_zone_present(self):
        zones_body = {
            "zones": [
                {"zone_id": "seat-a1", "label": "A1", "type": "seat"},
                {"zone_id": "seat-a2", "label": "A2", "type": "seat"},
            ]
        }
        with patch("urllib.request.urlopen", return_value=_urlopen_with(zones_body)):
            count = ds.step_zones("http://localhost:8000")
        assert count == 2

    def test_returns_negative_when_target_zone_missing(self):
        zones_body = {"zones": [{"zone_id": "seat-b1", "label": "B1", "type": "seat"}]}
        with patch("urllib.request.urlopen", return_value=_urlopen_with(zones_body)):
            count = ds.step_zones("http://localhost:8000")
        assert count == -1

    def test_returns_zero_when_no_zones(self):
        zones_body = {"zones": []}
        with patch("urllib.request.urlopen", return_value=_urlopen_with(zones_body)):
            count = ds.step_zones("http://localhost:8000")
        assert count == 0

    def test_returns_negative_on_connection_error(self):
        import urllib.error

        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("no route"),
        ):
            count = ds.step_zones("http://localhost:8000")
        assert count == -1


# ---------------------------------------------------------------------------
# step_reset testleri
# ---------------------------------------------------------------------------


class TestStepReset:
    def test_pass_when_all_idle(self):
        body = {
            "events": [
                {"zone_id": "seat-a1", "state": "IDLE"},
                {"zone_id": "seat-a2", "state": "IDLE"},
            ],
            "count": 2,
        }
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_reset("http://localhost:8000") is True

    def test_fail_when_non_idle_present(self):
        body = {
            "events": [
                {"zone_id": "seat-a1", "state": "ACTIVE_REQUEST"},
            ],
            "count": 1,
        }
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_reset("http://localhost:8000") is False

    def test_fail_on_error(self):
        import urllib.error

        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("timeout"),
        ):
            assert ds.step_reset("http://localhost:8000") is False


# ---------------------------------------------------------------------------
# step_mock_sequence testleri
# ---------------------------------------------------------------------------


class TestStepMockSequence:
    def test_pass_when_second_result_is_active_request(self):
        body = {
            "results": [
                {"accepted": True, "event": {"zone_id": "seat-a1", "state": "CANDIDATE"}},
                {"accepted": True, "event": {"zone_id": "seat-a1", "state": "ACTIVE_REQUEST"}},
            ],
            "final_active": [],
            "final_queue": {"items": [], "count": 1},
            "count": 2,
        }
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_mock_sequence("http://localhost:8000") is True

    def test_fail_when_last_state_not_active_request(self):
        body = {
            "results": [
                {"accepted": True, "event": {"zone_id": "seat-a1", "state": "CANDIDATE"}},
                {"accepted": True, "event": {"zone_id": "seat-a1", "state": "CANDIDATE"}},
            ],
            "count": 2,
        }
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_mock_sequence("http://localhost:8000") is False

    def test_fail_when_insufficient_results(self):
        body = {"results": [{"accepted": True, "event": {"state": "CANDIDATE"}}], "count": 1}
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_mock_sequence("http://localhost:8000") is False

    def test_fail_on_connection_error(self):
        import urllib.error

        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("timeout"),
        ):
            assert ds.step_mock_sequence("http://localhost:8000") is False


# ---------------------------------------------------------------------------
# step_active_request testleri
# ---------------------------------------------------------------------------


class TestStepActiveRequest:
    def test_pass_when_target_zone_active(self):
        body = {
            "active": [{"zone_id": "seat-a1", "state": "ACTIVE_REQUEST"}],
            "count": 1,
        }
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_active_request("http://localhost:8000") is True

    def test_fail_when_target_zone_missing(self):
        body = {"active": [], "count": 0}
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_active_request("http://localhost:8000") is False

    def test_fail_when_target_zone_wrong_state(self):
        body = {
            "active": [{"zone_id": "seat-a1", "state": "CANDIDATE"}],
            "count": 1,
        }
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_active_request("http://localhost:8000") is False


# ---------------------------------------------------------------------------
# step_queue_count testleri
# ---------------------------------------------------------------------------


class TestStepQueueCount:
    def test_pass_when_count_matches(self):
        body = {"items": [], "count": 1}
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_queue_count("http://localhost:8000", expected=1) is True

    def test_fail_when_count_mismatches(self):
        body = {"items": [], "count": 0}
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_queue_count("http://localhost:8000", expected=1) is False

    def test_fail_on_error(self):
        import urllib.error

        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("refused"),
        ):
            assert ds.step_queue_count("http://localhost:8000", expected=1) is False


# ---------------------------------------------------------------------------
# step_assign testleri
# ---------------------------------------------------------------------------


class TestStepAssign:
    def test_pass_when_state_assigned(self):
        body = {"zone_id": "seat-a1", "state": "ASSIGNED", "raise_count": 1, "duration_ms": 0, "confidence": 0.9}
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_assign("http://localhost:8000") is True

    def test_fail_when_state_not_assigned(self):
        body = {"zone_id": "seat-a1", "state": "ACTIVE_REQUEST", "raise_count": 1, "duration_ms": 0, "confidence": 0.9}
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_assign("http://localhost:8000") is False

    def test_fail_on_http_409(self):
        import urllib.error

        exc = urllib.error.HTTPError("url", 409, "Conflict", MagicMock(), MagicMock())
        exc.read = lambda: b'{"detail":"conflict"}'

        with patch("urllib.request.urlopen", side_effect=exc):
            assert ds.step_assign("http://localhost:8000") is False


# ---------------------------------------------------------------------------
# step_served testleri
# ---------------------------------------------------------------------------


class TestStepServed:
    def test_pass_when_state_served(self):
        body = {"zone_id": "seat-a1", "state": "SERVED", "raise_count": 1, "duration_ms": 0, "confidence": 0.9}
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_served("http://localhost:8000") is True

    def test_fail_when_state_not_served(self):
        body = {"zone_id": "seat-a1", "state": "ASSIGNED", "raise_count": 1, "duration_ms": 0, "confidence": 0.9}
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            assert ds.step_served("http://localhost:8000") is False

    def test_fail_on_http_error(self):
        import urllib.error

        exc = urllib.error.HTTPError("url", 409, "Conflict", MagicMock(), MagicMock())
        exc.read = lambda: b'{"detail":"cannot serve"}'

        with patch("urllib.request.urlopen", side_effect=exc):
            assert ds.step_served("http://localhost:8000") is False


# ---------------------------------------------------------------------------
# step_summary testleri
# ---------------------------------------------------------------------------


class TestStepSummary:
    def test_returns_data_dict(self):
        body = {"events": [{"zone_id": "seat-a1", "state": "SERVED"}], "count": 1}
        with patch("urllib.request.urlopen", return_value=_urlopen_with(body)):
            result = ds.step_summary("http://localhost:8000")
        assert result is not None
        assert result["count"] == 1

    def test_returns_none_on_error(self):
        import urllib.error

        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("timeout"),
        ):
            result = ds.step_summary("http://localhost:8000")
        assert result is None


# ---------------------------------------------------------------------------
# run_demo PASS/FAIL mantık testleri
# ---------------------------------------------------------------------------


class TestRunDemoPassFail:
    """run_demo'nun genel PASS/FAIL mantığını kontrol eder.

    Her step fonksiyonu ayrı ayrı test edildiğinden burada sadece
    üst-seviye sonuç kombinasyonları kontrol edilir.
    """

    def _patch_all_steps(
        self,
        health: bool = True,
        zone_count: int = 5,
        reset: bool = True,
        mock_seq: bool = True,
        active: bool = True,
        queue: bool = True,
        assign: bool = True,
        served: bool = True,
        summary: dict | None = None,
    ):
        """Tüm step fonksiyonlarını tek seferde patch'ler."""
        if summary is None:
            summary = {"events": [], "count": 0}

        return [
            patch.object(ds, "step_health", return_value=health),
            patch.object(ds, "step_zones", return_value=zone_count),
            patch.object(ds, "step_reset", return_value=reset),
            patch.object(ds, "step_mock_sequence", return_value=mock_seq),
            patch.object(ds, "step_active_request", return_value=active),
            patch.object(ds, "step_queue_count", return_value=queue),
            patch.object(ds, "step_assign", return_value=assign),
            patch.object(ds, "step_served", return_value=served),
            patch.object(ds, "step_summary", return_value=summary),
            # queue reachable after assign → urlopen döner
            patch(
                "urllib.request.urlopen",
                return_value=_urlopen_with({"items": [], "count": 1}),
            ),
        ]

    def test_all_pass_returns_true(self):
        patches = self._patch_all_steps()
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7], patches[8], patches[9]:
            result = ds.run_demo("http://localhost:8000")
        assert result is True

    def test_health_fail_short_circuits(self):
        with patch.object(ds, "step_health", return_value=False):
            result = ds.run_demo("http://localhost:8000")
        assert result is False

    def test_any_step_fail_returns_false(self):
        patches = self._patch_all_steps(assign=False)
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5], patches[6], patches[7], patches[8], patches[9]:
            result = ds.run_demo("http://localhost:8000")
        assert result is False


# ---------------------------------------------------------------------------
# main() çıkış kodu testleri
# ---------------------------------------------------------------------------


class TestMain:
    def test_main_returns_0_on_pass(self):
        with patch.object(ds, "run_demo", return_value=True):
            code = ds.main(["--base-url", "http://localhost:8000"])
        assert code == 0

    def test_main_returns_1_on_fail(self):
        with patch.object(ds, "run_demo", return_value=False):
            code = ds.main(["--base-url", "http://localhost:8000"])
        assert code == 1

    def test_main_uses_default_base_url(self):
        with patch.object(ds, "run_demo", return_value=True) as mock_run:
            ds.main([])
        mock_run.assert_called_once_with("http://127.0.0.1:8000")

    def test_main_passes_custom_base_url(self):
        with patch.object(ds, "run_demo", return_value=True) as mock_run:
            ds.main(["--base-url", "http://192.168.1.10:9000"])
        mock_run.assert_called_once_with("http://192.168.1.10:9000")


# ---------------------------------------------------------------------------
# Sabit zaman damgası doğrulama
# ---------------------------------------------------------------------------


def test_deterministic_timestamps():
    """T0 ve T1 arasındaki fark tam 1.6 saniye olmalıdır."""
    from datetime import datetime, timezone

    fmt = "%Y-%m-%dT%H:%M:%S.%fZ"
    t0 = datetime.strptime(ds.T0.replace("Z", ".000000Z"), fmt).replace(
        tzinfo=timezone.utc
    )
    t1 = datetime.strptime(
        ds.T1 if "." in ds.T1 else ds.T1.replace("Z", ".000000Z"), fmt
    ).replace(tzinfo=timezone.utc)
    delta = (t1 - t0).total_seconds()
    assert abs(delta - 1.6) < 1e-6, f"Beklenen 1.6s delta, gelen: {delta}"


def test_target_zone_constant():
    """Hedef zone sabitinin değeri beklenen gibi olmalıdır."""
    assert ds.TARGET_ZONE == "seat-a1"
