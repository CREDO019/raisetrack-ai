from pathlib import Path

import pytest

from app.config import ConfigError, Settings


def test_settings_accepts_numeric_camera_source_string():
    settings = Settings().with_values({"camera_source": "0"})
    assert settings.camera_source == 0


def test_settings_accepts_rtsp_camera_source():
    settings = Settings().with_values({"camera_source": "rtsp://camera.local/stream"})
    assert settings.camera_source == "rtsp://camera.local/stream"


def test_settings_rejects_invalid_confirmation_value():
    with pytest.raises(ConfigError):
        Settings().with_values({"raise_confirmation_seconds": 0})


def test_settings_rejects_negative_cooldown():
    with pytest.raises(ConfigError):
        Settings().with_values({"event_cooldown_seconds": -1})


def test_settings_expands_paths():
    settings = Settings().with_values(
        {"database_path": "~/raisetrack/test.db", "calibration_path": "~/raisetrack/calib.json"}
    )
    assert isinstance(settings.database_path, Path)
    assert str(settings.database_path).startswith(str(Path.home()))
    assert isinstance(settings.calibration_path, Path)
    assert str(settings.calibration_path).startswith(str(Path.home()))


def test_media_preview_defaults_are_conservative():
    settings = Settings()

    assert settings.media_preview_enabled is False
    assert settings.media_preview_local_only is True
    assert settings.media_preview_require_token is True
    assert settings.media_preview_allow_snapshot is False
    assert settings.media_preview_allow_stream is False
    assert settings.media_preview_allow_recording is False
    assert settings.homography_enabled is False
    assert settings.homography_max_reprojection_error == 25.0


def test_media_preview_boolean_env_overrides(monkeypatch):
    monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ENABLED", "true")
    monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_LOCAL_ONLY", "false")

    settings = Settings.load()

    assert settings.media_preview_enabled is True
    assert settings.media_preview_local_only is False


def test_media_preview_rejects_invalid_boolean_env(monkeypatch):
    monkeypatch.setenv("RAISETRACK_MEDIA_PREVIEW_ENABLED", "sometimes")

    with pytest.raises(ConfigError):
        Settings.load()


def test_calibration_path_env_override(monkeypatch):
    monkeypatch.setenv("RAISETRACK_CALIBRATION_PATH", "/tmp/calibration.json")
    settings = Settings.load()
    assert settings.calibration_path == Path("/tmp/calibration.json")


def test_homography_env_overrides(monkeypatch):
    monkeypatch.setenv("RAISETRACK_HOMOGRAPHY_ENABLED", "true")
    monkeypatch.setenv("RAISETRACK_HOMOGRAPHY_MAX_REPROJECTION_ERROR", "12.5")

    settings = Settings.load()
    assert settings.homography_enabled is True
    assert settings.homography_max_reprojection_error == 12.5


def test_homography_max_error_must_be_positive():
    with pytest.raises(ConfigError):
        Settings().with_values({"homography_max_reprojection_error": 0})
