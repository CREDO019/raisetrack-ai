"""Application configuration for the RaiseTrack AI MVP."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from typing import Any


class ConfigError(RuntimeError):
    """Raised when configuration cannot be loaded safely."""


APP_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Settings:
    """Runtime settings with conservative defaults for the first MVP."""

    app_name: str = "RaiseTrack AI"
    environment: str = "development"
    zones_path: Path = APP_DIR / "data" / "zones.example.json"
    database_path: Path = APP_DIR / "data" / "app.db"
    calibration_path: Path | None = None
    homography_enabled: bool = False
    homography_max_reprojection_error: float = 25.0
    camera_source: int | str = 0
    camera_width: int | None = None
    camera_height: int | None = None
    camera_fps: int | None = None
    camera_buffer_size: int | None = None
    camera_fourcc: str | None = None
    preview_max_fps: int = 5
    preview_jpeg_quality: int = 80
    raise_confirmation_seconds: float = 1.5
    event_cooldown_seconds: float = 1.0
    max_event_history: int = 500
    media_preview_enabled: bool = False
    media_preview_local_only: bool = True
    media_preview_require_token: bool = True
    media_preview_token_env: str = "RAISETRACK_PREVIEW_TOKEN"
    media_preview_allow_snapshot: bool = False
    media_preview_allow_stream: bool = False
    media_preview_allow_recording: bool = False
    media_preview_operator_consent_required: bool = True
    dashboard_auth_enabled: bool = False
    dashboard_auth_token_env: str = "RAISETRACK_DASHBOARD_TOKEN"
    dashboard_auth_local_only: bool = True
    dashboard_auth_protect_static: bool = False
    dashboard_auth_protect_control_endpoints: bool = False
    dashboard_auth_operator_role_enabled: bool = False
    dashboard_auth_allowed_roles: tuple[str, ...] = ("operator",)
    dashboard_auth_role_header: str = "X-RaiseTrack-Dashboard-Role"

    @classmethod
    def load(cls) -> "Settings":
        settings = cls()

        config_path = os.getenv("RAISETRACK_CONFIG_PATH")
        if config_path:
            settings = settings.with_config_file(Path(config_path))

        env_overrides: dict[str, Any] = {}
        if os.getenv("RAISETRACK_ZONES_PATH"):
            env_overrides["zones_path"] = Path(os.environ["RAISETRACK_ZONES_PATH"])
        if os.getenv("RAISETRACK_DB_PATH"):
            env_overrides["database_path"] = Path(os.environ["RAISETRACK_DB_PATH"])
        if os.getenv("RAISETRACK_CALIBRATION_PATH"):
            env_overrides["calibration_path"] = Path(os.environ["RAISETRACK_CALIBRATION_PATH"])
        if os.getenv("RAISETRACK_HOMOGRAPHY_ENABLED") is not None:
            env_overrides["homography_enabled"] = _normalize_bool(
                os.environ["RAISETRACK_HOMOGRAPHY_ENABLED"],
                "RAISETRACK_HOMOGRAPHY_ENABLED",
            )
        if os.getenv("RAISETRACK_HOMOGRAPHY_MAX_REPROJECTION_ERROR"):
            try:
                env_overrides["homography_max_reprojection_error"] = float(
                    os.environ["RAISETRACK_HOMOGRAPHY_MAX_REPROJECTION_ERROR"]
                )
            except ValueError as exc:
                raise ConfigError(
                    "RAISETRACK_HOMOGRAPHY_MAX_REPROJECTION_ERROR must be a number."
                ) from exc
        if os.getenv("RAISETRACK_CAMERA_SOURCE"):
            env_overrides["camera_source"] = os.environ["RAISETRACK_CAMERA_SOURCE"]
        if os.getenv("RAISETRACK_CAMERA_WIDTH"):
            try:
                env_overrides["camera_width"] = int(os.environ["RAISETRACK_CAMERA_WIDTH"])
            except ValueError as exc:
                raise ConfigError("RAISETRACK_CAMERA_WIDTH must be an integer.") from exc
        if os.getenv("RAISETRACK_CAMERA_HEIGHT"):
            try:
                env_overrides["camera_height"] = int(os.environ["RAISETRACK_CAMERA_HEIGHT"])
            except ValueError as exc:
                raise ConfigError("RAISETRACK_CAMERA_HEIGHT must be an integer.") from exc
        if os.getenv("RAISETRACK_CAMERA_FPS"):
            try:
                env_overrides["camera_fps"] = int(os.environ["RAISETRACK_CAMERA_FPS"])
            except ValueError as exc:
                raise ConfigError("RAISETRACK_CAMERA_FPS must be an integer.") from exc
        if os.getenv("RAISETRACK_CAMERA_BUFFER_SIZE"):
            try:
                env_overrides["camera_buffer_size"] = int(os.environ["RAISETRACK_CAMERA_BUFFER_SIZE"])
            except ValueError as exc:
                raise ConfigError("RAISETRACK_CAMERA_BUFFER_SIZE must be an integer.") from exc
        if os.getenv("RAISETRACK_CAMERA_FOURCC"):
            env_overrides["camera_fourcc"] = os.environ["RAISETRACK_CAMERA_FOURCC"]
        if os.getenv("RAISETRACK_PREVIEW_MAX_FPS"):
            try:
                env_overrides["preview_max_fps"] = int(os.environ["RAISETRACK_PREVIEW_MAX_FPS"])
            except ValueError as exc:
                raise ConfigError("RAISETRACK_PREVIEW_MAX_FPS must be an integer.") from exc
        if os.getenv("RAISETRACK_PREVIEW_JPEG_QUALITY"):
            try:
                env_overrides["preview_jpeg_quality"] = int(os.environ["RAISETRACK_PREVIEW_JPEG_QUALITY"])
            except ValueError as exc:
                raise ConfigError("RAISETRACK_PREVIEW_JPEG_QUALITY must be an integer.") from exc
        if os.getenv("RAISETRACK_CONFIRMATION_SECONDS"):
            try:
                env_overrides["raise_confirmation_seconds"] = float(
                    os.environ["RAISETRACK_CONFIRMATION_SECONDS"]
                )
            except ValueError as exc:
                raise ConfigError("RAISETRACK_CONFIRMATION_SECONDS must be a number.") from exc
        if os.getenv("RAISETRACK_COOLDOWN_SECONDS"):
            try:
                env_overrides["event_cooldown_seconds"] = float(
                    os.environ["RAISETRACK_COOLDOWN_SECONDS"]
                )
            except ValueError as exc:
                raise ConfigError("RAISETRACK_COOLDOWN_SECONDS must be a number.") from exc
        for env_name, setting_name in (
            ("RAISETRACK_MEDIA_PREVIEW_ENABLED", "media_preview_enabled"),
            ("RAISETRACK_MEDIA_PREVIEW_LOCAL_ONLY", "media_preview_local_only"),
            ("RAISETRACK_MEDIA_PREVIEW_REQUIRE_TOKEN", "media_preview_require_token"),
            ("RAISETRACK_MEDIA_PREVIEW_ALLOW_SNAPSHOT", "media_preview_allow_snapshot"),
            ("RAISETRACK_MEDIA_PREVIEW_ALLOW_STREAM", "media_preview_allow_stream"),
            ("RAISETRACK_MEDIA_PREVIEW_ALLOW_RECORDING", "media_preview_allow_recording"),
            ("RAISETRACK_MEDIA_PREVIEW_OPERATOR_CONSENT_REQUIRED", "media_preview_operator_consent_required"),
            ("RAISETRACK_DASHBOARD_AUTH_ENABLED", "dashboard_auth_enabled"),
            ("RAISETRACK_DASHBOARD_AUTH_LOCAL_ONLY", "dashboard_auth_local_only"),
            ("RAISETRACK_DASHBOARD_AUTH_PROTECT_STATIC", "dashboard_auth_protect_static"),
            ("RAISETRACK_DASHBOARD_AUTH_PROTECT_CONTROL_ENDPOINTS", "dashboard_auth_protect_control_endpoints"),
            ("RAISETRACK_DASHBOARD_AUTH_OPERATOR_ROLE_ENABLED", "dashboard_auth_operator_role_enabled"),
        ):
            if os.getenv(env_name) is not None:
                env_overrides[setting_name] = _normalize_bool(os.environ[env_name], env_name)

        if os.getenv("RAISETRACK_DASHBOARD_AUTH_ALLOWED_ROLES"):
            roles = [r.strip() for r in os.environ["RAISETRACK_DASHBOARD_AUTH_ALLOWED_ROLES"].split(",") if r.strip()]
            env_overrides["dashboard_auth_allowed_roles"] = tuple(roles)

        if os.getenv("RAISETRACK_DASHBOARD_ROLE_HEADER"):
            env_overrides["dashboard_auth_role_header"] = os.environ["RAISETRACK_DASHBOARD_ROLE_HEADER"]

        if os.getenv("RAISETRACK_DASHBOARD_TOKEN_ENV"):
            env_overrides["dashboard_auth_token_env"] = os.environ["RAISETRACK_DASHBOARD_TOKEN_ENV"]

        return settings.with_values(env_overrides)

    def with_config_file(self, path: Path) -> "Settings":
        data = _load_structured_config(path)
        return self.with_values(data)

    def with_values(self, values: dict[str, Any]) -> "Settings":
        allowed = set(self.__dataclass_fields__)
        unknown_keys = set(values) - allowed
        if unknown_keys:
            unknown = ", ".join(sorted(unknown_keys))
            raise ConfigError(f"Unknown configuration key(s): {unknown}")

        normalized = dict(values)
        for key in ("zones_path", "database_path", "calibration_path"):
            if key in normalized:
                if normalized[key] is None:
                    continue
                normalized[key] = Path(normalized[key]).expanduser()

        if "camera_source" in normalized:
            normalized["camera_source"] = _normalize_camera_source(normalized["camera_source"])

        for key in ("camera_width", "camera_height", "camera_fps", "camera_buffer_size"):
            if key in normalized and normalized[key] is not None:
                val = int(normalized[key])
                if val <= 0:
                    raise ConfigError(f"{key} must be greater than zero.")
                normalized[key] = val

        if "camera_fourcc" in normalized and normalized["camera_fourcc"] is not None:
            fourcc_str = str(normalized["camera_fourcc"]).strip()
            normalized["camera_fourcc"] = fourcc_str if fourcc_str else None

        if "preview_max_fps" in normalized and normalized["preview_max_fps"] is not None:
            fps = int(normalized["preview_max_fps"])
            normalized["preview_max_fps"] = max(1, min(60, fps))

        if "preview_jpeg_quality" in normalized and normalized["preview_jpeg_quality"] is not None:
            quality = int(normalized["preview_jpeg_quality"])
            normalized["preview_jpeg_quality"] = max(40, min(95, quality))

        if "raise_confirmation_seconds" in normalized:
            seconds = float(normalized["raise_confirmation_seconds"])
            if seconds <= 0:
                raise ConfigError("raise_confirmation_seconds must be greater than zero.")
            normalized["raise_confirmation_seconds"] = seconds

        if "event_cooldown_seconds" in normalized:
            seconds = float(normalized["event_cooldown_seconds"])
            if seconds < 0:
                raise ConfigError("event_cooldown_seconds must be zero or greater.")
            normalized["event_cooldown_seconds"] = seconds

        if "max_event_history" in normalized:
            history = int(normalized["max_event_history"])
            if history <= 0:
                raise ConfigError("max_event_history must be greater than zero.")
            normalized["max_event_history"] = history

        if "homography_enabled" in normalized:
            normalized["homography_enabled"] = _normalize_bool(
                normalized["homography_enabled"],
                "homography_enabled",
            )

        if "homography_max_reprojection_error" in normalized:
            max_error = float(normalized["homography_max_reprojection_error"])
            if max_error <= 0:
                raise ConfigError("homography_max_reprojection_error must be greater than zero.")
            normalized["homography_max_reprojection_error"] = max_error

        for key in (
            "media_preview_enabled",
            "media_preview_local_only",
            "media_preview_require_token",
            "media_preview_allow_snapshot",
            "media_preview_allow_stream",
            "media_preview_allow_recording",
            "media_preview_operator_consent_required",
            "dashboard_auth_enabled",
            "dashboard_auth_local_only",
            "dashboard_auth_protect_static",
            "dashboard_auth_protect_control_endpoints",
            "dashboard_auth_operator_role_enabled",
        ):
            if key in normalized:
                normalized[key] = _normalize_bool(normalized[key], key)

        if "dashboard_auth_allowed_roles" in normalized:
            roles = normalized["dashboard_auth_allowed_roles"]
            if isinstance(roles, str):
                normalized["dashboard_auth_allowed_roles"] = tuple(
                    [r.strip() for r in roles.split(",") if r.strip()]
                )
            elif isinstance(roles, (list, tuple)):
                normalized["dashboard_auth_allowed_roles"] = tuple(roles)

        if "media_preview_token_env" in normalized:
            token_env = str(normalized["media_preview_token_env"]).strip()
            if not token_env:
                raise ConfigError("media_preview_token_env must not be empty.")
            normalized["media_preview_token_env"] = token_env

        if "dashboard_auth_token_env" in normalized:
            token_env = str(normalized["dashboard_auth_token_env"]).strip()
            if not token_env:
                raise ConfigError("dashboard_auth_token_env must not be empty.")
            normalized["dashboard_auth_token_env"] = token_env

        return replace(self, **normalized)


def _load_structured_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConfigError(f"Configuration file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".json":
        try:
            with path.open("r", encoding="utf-8") as config_file:
                data = json.load(config_file)
        except json.JSONDecodeError as exc:
            raise ConfigError(f"Invalid JSON configuration: {path}") from exc
    elif suffix in {".yaml", ".yml"}:
        raise ConfigError("YAML config is reserved for a later phase. Use JSON for the MVP.")
    else:
        raise ConfigError("Config file must use .json for the MVP.")

    if not isinstance(data, dict):
        raise ConfigError("Configuration root must be an object.")
    return data


def _normalize_camera_source(value: Any) -> int | str:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        source = value.strip()
        if source.isdigit():
            return int(source)
        return source
    raise ConfigError("camera_source must be an integer webcam index or a URL string.")


def _normalize_bool(value: Any, name: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off"}:
            return False
    raise ConfigError(f"{name} must be a boolean value.")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.load()
