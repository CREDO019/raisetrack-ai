"""Unit tests for preview_fps_probe.py.

Asserts token masking format, HTTP connection mockups, session creation and revoking
triggers, and boundary streaming parsers.
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch
import sys
import io
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.preview_fps_probe import main, mask_token


class TestPreviewFpsProbe(unittest.TestCase):

    def test_token_masking(self) -> None:
        self.assertEqual(mask_token(""), "None")
        self.assertEqual(mask_token("123"), "***")
        self.assertEqual(mask_token("my-secret-token"), "my-***ken")

    @patch("scripts.preview_fps_probe.argparse.ArgumentParser.parse_args")
    @patch("urllib.request.urlopen")
    def test_preview_fps_probe_run(self, mock_urlopen, mock_parse_args) -> None:
        # Set up CLI args
        mock_args = MagicMock()
        mock_args.base_url = "http://127.0.0.1:8000"
        mock_args.token = "dev-local-preview-token"
        mock_args.seconds = 0.1
        mock_parse_args.return_value = mock_args

        # Mock urllib responses for:
        # 1. GET /media-preview/status
        # 2. POST /media-preview/session
        # 3. GET /media-preview/mjpeg
        # 4. POST /media-preview/session/revoke

        mock_status_resp = MagicMock()
        mock_status_resp.__enter__.return_value = mock_status_resp
        mock_status_resp.read.return_value = b'{"enabled": true, "stream_allowed": true}'
        
        mock_session_resp = MagicMock()
        mock_session_resp.__enter__.return_value = mock_session_resp
        mock_session_resp.read.return_value = b'{"session_id": "test_session_id_123"}'
        
        # Stream response yields simulated multipart MJPEG boundaries
        mock_stream_resp = MagicMock()
        mock_stream_resp.__enter__.return_value = mock_stream_resp
        mock_stream_resp.read.side_effect = [
            b"--raisetrack_mjpeg_boundary\r\nContent-Type: image/jpeg\r\n\r\n[JPEG DATA]",
            b"\r\n--raisetrack_mjpeg_boundary\r\nContent-Type: image/jpeg\r\n\r\n[JPEG DATA 2]",
            b"",
        ]

        mock_revoke_resp = MagicMock()
        mock_revoke_resp.__enter__.return_value = mock_revoke_resp
        mock_revoke_resp.read.return_value = b'{"revoked": true}'

        # Sequence of urlopen returns
        mock_urlopen.side_effect = [
            mock_status_resp,
            mock_session_resp,
            mock_stream_resp,
            mock_revoke_resp,
        ]

        with patch("builtins.print") as mock_print:
            code = main()
            self.assertEqual(code, 0)

            # Assert print output confirms pass status
            calls = [c[0][0] for c in mock_print.call_args_list if c[0]]
            has_passed = any("PREVIEW FPS PROBE PASS" in s for s in calls)
            self.assertTrue(has_passed)


if __name__ == "__main__":
    unittest.main()
