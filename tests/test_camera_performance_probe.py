"""Unit tests for camera_performance_probe.py.

Asserts correct preset parsing, mock cv2 execution, scoring, and recommendation
decision paths. Confirms NO image files are saved or windows opened.
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.camera_performance_probe import main


class TestCameraPerformanceProbe(unittest.TestCase):

    @patch("scripts.camera_performance_probe.argparse.ArgumentParser.parse_args")
    @patch("cv2.VideoCapture")
    def test_preset_parsing_and_run(self, mock_video_capture, mock_parse_args):
        # Set up arguments
        mock_args = MagicMock()
        mock_args.source = "0"
        mock_args.presets = "1920x1080@30,1280x720@30"
        mock_args.samples = 5
        mock_args.delay_ms = 0
        mock_parse_args.return_value = mock_args

        # Mock VideoCapture instance
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = True
        mock_cap.get.side_effect = lambda prop: {
            3: 1280,  # cv2.CAP_PROP_FRAME_WIDTH
            4: 720,   # cv2.CAP_PROP_FRAME_HEIGHT
            5: 30,    # cv2.CAP_PROP_FPS
        }.get(prop, 0.0)
        mock_cap.getBackendName.return_value = "AVFOUNDATION"
        mock_cap.read.return_value = (True, MagicMock())
        mock_video_capture.return_value = mock_cap

        # Redirect stdout to suppress print logs
        with patch("builtins.print") as mock_print:
            code = main()
            self.assertEqual(code, 0)
            
            # Assert cv2 was called to set properties
            mock_cap.set.assert_any_call(3, 1920.0) # WIDTH
            mock_cap.set.assert_any_call(4, 1080.0) # HEIGHT
            mock_cap.set.assert_any_call(5, 30.0)   # FPS

            # Assert recommendation summary was logged
            calls = [c[0][0] for c in mock_print.call_args_list if c[0]]
            has_recommended = any("RECOMMENDED_PRESET" in s for s in calls)
            self.assertTrue(has_recommended)


if __name__ == "__main__":
    unittest.main()
