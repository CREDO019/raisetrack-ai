"""Demo report aggregation service for Evre 11A/11B/11C.

Produces metadata-only demo summaries. Never includes frame/image/video/base64,
raw token values, full session ids, or full IP addresses.
"""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from typing import Any

from app.services.calibration_service import CalibrationService
from app.services.camera_loop_service import CameraLoopService
from app.services.camera_service import CameraService
from app.services.event_state_machine import HandRaiseStateMachine
from app.services.media_policy import MediaPolicy
from app.services.preview_audit_service import PreviewAuditService
from app.services.queue_service import QueueService
from app.services.zone_service import ZoneService


RAW_ENDPOINTS: tuple[str, ...] = (
    "/camera/frame",
    "/camera/snapshot",
    "/camera/stream",
    "/loop/frame",
    "/loop/snapshot",
    "/loop/stream",
)

LIMITATIONS: tuple[str, ...] = (
    "Yuz tanima yok",
    "Kisi kimligi takibi yok",
    "ByteTrack yok",
    "YOLO inference/train yok",
    "Coklu kamera yok",
    "Snapshot/raw frame/base64 endpoint yok",
    "Goruntu kaydi yok",
)

NEXT_STEPS: tuple[str, ...] = (
    "Sunum oncesi final_demo_checklist calistir",
    "Demo report JSON ve Markdown export al",
    "Final project audit ile artifact/policy kontrolu yap",
)


class DemoReportService:
    """Builds metadata-only final demo summaries and exports."""

    def __init__(
        self,
        *,
        app_version: str,
        zone_service: ZoneService,
        event_state_machine: HandRaiseStateMachine,
        queue_service: QueueService,
        calibration_service: CalibrationService,
        preview_audit_service: PreviewAuditService,
        camera_service: CameraService,
        camera_loop_service: CameraLoopService,
        media_policy: MediaPolicy,
    ) -> None:
        self.app_version = app_version
        self.zone_service = zone_service
        self.event_state_machine = event_state_machine
        self.queue_service = queue_service
        self.calibration_service = calibration_service
        self.preview_audit_service = preview_audit_service
        self.camera_service = camera_service
        self.camera_loop_service = camera_loop_service
        self.media_policy = media_policy

    def build_summary(self) -> dict[str, Any]:
        queue_summary = self.build_queue_summary()
        calibration_summary = self.build_calibration_summary()
        privacy_summary = self.build_privacy_summary()

        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "project_version": self.app_version,
            "privacy_mode": "metadata_only_no_frame_storage",
            "total_zones": int(queue_summary["total_zones"]),
            "active_queue_count": int(queue_summary["active_queue_count"]),
            "event_counts_by_state": dict(queue_summary["event_counts_by_state"]),
            "raise_counts_by_zone": dict(queue_summary["raise_counts_by_zone"]),
            "calibration_loaded": bool(calibration_summary["calibration_loaded"]),
            "homography_enabled": bool(calibration_summary["homography_enabled"]),
            "homography_ready": bool(calibration_summary["homography_ready"]),
            "homography_method": calibration_summary["homography_method"],
            "reprojection_error_mean": calibration_summary["reprojection_error_mean"],
            "reprojection_error_max": calibration_summary["reprojection_error_max"],
            "preview_enabled": bool(privacy_summary["preview_enabled"]),
            "preview_audit_count": int(privacy_summary["preview_audit_count"]),
            "raw_endpoint_policy": dict(privacy_summary["raw_endpoint_policy"]),
            "limitations": list(LIMITATIONS),
            "next_steps": list(NEXT_STEPS),
        }

    def build_operator_summary(self) -> dict[str, Any]:
        camera_status = _to_dict(self.camera_service.get_status())
        loop_status = self.camera_loop_service.get_status().model_dump(mode="json")
        queue_snapshot = self.queue_service.snapshot().model_dump(mode="json")
        calibration = self.build_calibration_summary()
        preview = self.media_policy.status()
        total_zones = len(self.zone_service.list_zones())
        ready = bool(total_zones > 0 and preview.get("privacy_mode") == "metadata_only_no_frame_storage")

        return {
            "ready": ready,
            "message": (
                "Canli demo metadata-only sekilde hazir."
                if ready
                else "Canli demo hazirlik kontrolu gerekiyor."
            ),
            "camera_status": camera_status,
            "loop_status": loop_status,
            "queue_count": int(queue_snapshot.get("count", 0)),
            "calibration_loaded": bool(calibration["calibration_loaded"]),
            "homography_ready": bool(calibration["homography_ready"]),
            "preview_policy": _preview_policy_label(preview),
            "raw_endpoints_expected_404": list(RAW_ENDPOINTS),
            "privacy_mode": "metadata_only_no_frame_storage",
        }

    def build_privacy_summary(self) -> dict[str, Any]:
        preview = self.media_policy.status()
        return {
            "privacy_mode": "metadata_only_no_frame_storage",
            "preview_enabled": bool(preview.get("enabled", False)),
            "preview_policy": _preview_policy_label(preview),
            "preview_audit_count": int(self.preview_audit_service.event_count()),
            "raw_endpoint_policy": {endpoint: "expected_404" for endpoint in RAW_ENDPOINTS},
            "exclusion_policy": "anonymous_metadata_only",
        }

    def build_calibration_summary(self) -> dict[str, Any]:
        summary = self.calibration_service.summarize()
        return {
            "calibration_loaded": bool(summary.get("loaded", False)),
            "calibration_id": summary.get("calibration_id"),
            "point_count": int(summary.get("point_count", 0)),
            "homography_enabled": bool(summary.get("homography_enabled", False)),
            "homography_ready": bool(summary.get("homography_ready", False)),
            "homography_method": summary.get("homography_method"),
            "reprojection_error_mean": summary.get("reprojection_error_mean"),
            "reprojection_error_max": summary.get("reprojection_error_max"),
            "warnings": list(summary.get("warnings", [])),
            "privacy_mode": str(summary.get("privacy_mode", "metadata_only_no_frame_storage")),
        }

    def build_queue_summary(self) -> dict[str, Any]:
        zones = self.zone_service.list_zones()
        zone_ids = [zone.zone_id for zone in zones]
        snapshots = self.event_state_machine.summary(zone_ids=zone_ids)
        queue_snapshot = self.queue_service.snapshot()

        event_counts_by_state: dict[str, int] = {}
        raise_counts_by_zone: dict[str, int] = {}
        for snapshot in snapshots:
            event_counts_by_state[snapshot.state] = event_counts_by_state.get(snapshot.state, 0) + 1
            if snapshot.raise_count > 0:
                raise_counts_by_zone[snapshot.zone_id] = snapshot.raise_count

        return {
            "total_zones": len(zones),
            "active_queue_count": queue_snapshot.count,
            "queue_zone_ids": [item.zone_id for item in queue_snapshot.items],
            "event_counts_by_state": event_counts_by_state,
            "raise_counts_by_zone": raise_counts_by_zone,
            "privacy_mode": "metadata_only_no_frame_storage",
        }

    def build_full_report(self) -> dict[str, Any]:
        summary = self.build_summary()
        operator_summary = self.build_operator_summary()
        privacy_summary = self.build_privacy_summary()
        calibration_summary = self.build_calibration_summary()
        queue_summary = self.build_queue_summary()

        report = dict(summary)
        report["operator_summary"] = operator_summary
        report["privacy_summary"] = privacy_summary
        report["calibration_summary"] = calibration_summary
        report["queue_summary"] = queue_summary
        report["ready"] = bool(operator_summary.get("ready", False))
        report["message"] = str(operator_summary.get("message", ""))
        return report

    def export_json(self) -> str:
        payload = self.build_full_report()
        return json.dumps(payload, indent=2, sort_keys=True)

    def export_markdown(self) -> str:
        report = self.build_full_report()
        queue = report["queue_summary"]
        calibration = report["calibration_summary"]
        privacy = report["privacy_summary"]
        operator = report["operator_summary"]

        lines = [
            "# RaiseTrack AI Final Demo Report",
            "",
            f"- Generated At: {report['generated_at']}",
            f"- Project Version: {report['project_version']}",
            f"- Ready: {'Yes' if report['ready'] else 'No'}",
            f"- Privacy Mode: {report['privacy_mode']}",
            "",
            "## Operator Summary",
            f"- Message: {operator['message']}",
            f"- Queue Count: {operator['queue_count']}",
            f"- Calibration Loaded: {operator['calibration_loaded']}",
            f"- Homography Ready: {operator['homography_ready']}",
            f"- Preview Policy: {operator['preview_policy']}",
            "",
            "## Queue Summary",
            f"- Total Zones: {queue['total_zones']}",
            f"- Active Queue Count: {queue['active_queue_count']}",
            f"- Event Counts By State: {json.dumps(queue['event_counts_by_state'], sort_keys=True)}",
            f"- Raise Counts By Zone: {json.dumps(queue['raise_counts_by_zone'], sort_keys=True)}",
            "",
            "## Calibration Summary",
            f"- Calibration Loaded: {calibration['calibration_loaded']}",
            f"- Homography Enabled: {calibration['homography_enabled']}",
            f"- Homography Ready: {calibration['homography_ready']}",
            f"- Homography Method: {calibration['homography_method']}",
            f"- Reprojection Error Mean: {calibration['reprojection_error_mean']}",
            f"- Reprojection Error Max: {calibration['reprojection_error_max']}",
            "",
            "## Privacy Summary",
            f"- Preview Enabled: {privacy['preview_enabled']}",
            f"- Preview Policy: {privacy['preview_policy']}",
            f"- Preview Audit Count: {privacy['preview_audit_count']}",
            f"- Raw Endpoint Policy: {json.dumps(privacy['raw_endpoint_policy'], sort_keys=True)}",
            f"- Exclusion Policy: {privacy['exclusion_policy']}",
            "",
            "## Limitations",
        ]
        lines.extend([f"- {item}" for item in report["limitations"]])
        lines.append("")
        lines.append("## Next Steps")
        lines.extend([f"- {item}" for item in report["next_steps"]])
        lines.append("")
        lines.append(
            "_Bu rapor yalnizca anonim metadata icerir; goruntu, video, tam session id veya tam IP icermez._"
        )
        lines.append("")
        return "\n".join(lines)


def _preview_policy_label(status: dict[str, Any]) -> str:
    enabled = bool(status.get("enabled", False))
    local_only = bool(status.get("local_only", False))
    require_token = bool(status.get("require_token", False))
    if not enabled:
        return "disabled"
    if local_only and require_token:
        return "controlled_local_only"
    if local_only:
        return "local_only"
    return "enabled"


def _to_dict(value: Any) -> dict[str, Any]:
    if is_dataclass(value):
        return asdict(value)
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return dict(value)
    return {"value": str(value)}
