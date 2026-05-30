"""Service to securely load and summarize field pilot reports for the operator dashboard."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.services.detection_mode_service import DetectionModeService


class FieldPilotReportService:
    """FieldPilotReportService handles reading and analyzing anonymous field pilot metadata."""

    @staticmethod
    def get_report_paths() -> list[Path]:
        """Returns candidate paths for the field pilot report, in order of precedence."""
        return [
            Path("reports/field/field_pilot_report.json"),
            Path("configs/venue_test_report.example.json"),
        ]

    @classmethod
    def validate_forbidden_fields(cls, content: str) -> None:
        """Audits plain-text report content for forbidden word sequences or leaks."""
        content_lower = content.lower()

        # Clean allowed phrases to avoid false positives
        check_content = content_lower
        check_content = check_content.replace("no_identity_tracking_confirmed", "")
        check_content = check_content.replace("frame_width", "")
        check_content = check_content.replace("frame_height", "")
        check_content = check_content.replace("frame width", "")
        check_content = check_content.replace("frame height", "")
        check_content = check_content.replace("frame resolution", "")
        check_content = check_content.replace("frame dimension", "")
        check_content = check_content.replace("frame size", "")
        check_content = check_content.replace("frame rate", "")
        check_content = check_content.replace("frames", "")

        forbidden_words = [
            "image_path",
            "video_path",
            "base64",
            "token",
            "session_id",
            "ip_address",
            "face",
            "identity",
            "frame",
        ]

        found_violations = []
        for word in forbidden_words:
            if word in check_content:
                found_violations.append(word)

        if found_violations:
            raise ValueError(f"Security error: Forbidden phrase(s) {found_violations} detected in report.")

    @classmethod
    def validate_privacy(cls, report: dict[str, Any]) -> bool:
        """Verifies all strict privacy and no-recording agreements are confirmed."""
        privacy = report.get("privacy_confirmed")
        recording = report.get("no_recording_confirmed")
        identity = report.get("no_identity_tracking_confirmed")
        return bool(privacy and recording and identity)

    @classmethod
    def process_report_data(cls, report: dict[str, Any]) -> dict[str, Any]:
        """Enriches raw test configurations with scores, decisions, and recommendations if missing."""
        if "overall_score" in report and "decision" in report:
            return report

        test_points = report.get("test_points", [])
        total_score = 0
        warnings = []
        processed_points = []

        res = report.get("resolution", {"width": 1280, "height": 720})
        width = res.get("width", 1280)
        height = res.get("height", 720)
        preview_fps = report.get("measured_preview_fps", 30)

        if preview_fps < 10:
            warnings.append(f"Kamera/Performans Uyarısı: Önizleme hızı çok düşük ({preview_fps} FPS).")

        for pt in test_points:
            label = pt.get("label", "unknown")
            dist = pt.get("distance_m", 0)
            p_height = pt.get("person_height_px", 0)
            h_size = pt.get("hand_size_px", 0)
            z_hit = pt.get("zone_hit", True)
            q_hit = pt.get("queue_hit", True)

            pt_score = 100
            if h_size >= 50:
                pass
            elif 30 <= h_size < 50:
                pt_score -= 15
            else:
                pt_score -= 40
                warnings.append(f"Uzak Nokta Sınırı ({label}): El boyutu {h_size}px (MediaPipe Sınır Engeli).")

            if not z_hit:
                pt_score -= 25
                warnings.append(f"Açı/Kalibrasyon Uyarısı ({label}): Zone hit test başarısız.")
            if not q_hit:
                pt_score -= 30
                warnings.append(f"Akış Uyarısı ({label}): Queue kaydı başarısız.")

            pt_score = max(0, min(100, pt_score))
            total_score += pt_score

            mode_data = DetectionModeService.recommend_mode(
                frame_width=width,
                frame_height=height,
                estimated_person_height_px=p_height,
                estimated_hand_size_px=h_size,
            )
            rec_mode = mode_data["recommended_mode"]

            processed_points.append({
                "label": label,
                "distance_m": dist,
                "person_height_px": p_height,
                "hand_size_px": h_size,
                "zone_hit": z_hit,
                "queue_hit": q_hit,
                "point_score": pt_score,
                "recommended_mode": rec_mode,
                "reasoning": mode_data["reason"],
            })

        avg_score = int(total_score / len(test_points)) if test_points else 0

        if avg_score >= 80:
            decision = "READY_FOR_MVP_DEMO"
        elif 50 <= avg_score < 80:
            decision = "PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT"
        else:
            decision = "NOT_READY_USE_POSE_OR_YOLO_PLAN"

        next_actions = []
        if decision == "READY_FOR_MVP_DEMO":
            next_actions.append("Saha kurulumu MVP testi için uygundur. Demo provasına geçebilirsiniz.")
        elif decision == "PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT":
            next_actions.append("Kamerayı zone alanlarına daha da yaklaştırın veya eğim açısını dikey konumlandırın.")
            next_actions.append("Işıklandırmayı parmak parlamalarını engelleyecek şekilde düzenleyin.")
        else:
            next_actions.append("MediaPipe Hands bu salonda yetersiz kalmaktadır. YOLO veya Pose planını uygulayın.")

        processed_report = report.copy()
        processed_report["test_points"] = processed_points
        processed_report["overall_score"] = avg_score
        processed_report["decision"] = decision
        processed_report["warnings"] = warnings
        processed_report["next_actions"] = next_actions
        return processed_report

    @classmethod
    def load_report(cls, path: Path | str) -> dict[str, Any]:
        """Loads, parses, and validates the report file with absolute privacy gates."""
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Report file not found: {path}")

        content = p.read_text(encoding="utf-8")
        cls.validate_forbidden_fields(content)

        report = json.loads(content)

        # Validate privacy compliance first
        if not cls.validate_privacy(report):
            raise ValueError("Privacy validations not confirmed in report config.")

        return cls.process_report_data(report)

    @classmethod
    def latest_report_status(cls) -> dict[str, Any]:
        """Locates the latest pilot report, returning a controlled response if unavailable."""
        paths = cls.get_report_paths()
        loaded_report = None
        for p in paths:
            if p.exists():
                try:
                    loaded_report = cls.load_report(p)
                    break
                except Exception:
                    continue

        if loaded_report is None:
            return {
                "available": False,
                "decision_level": "NOT_READY_USE_POSE_OR_YOLO_PLAN",
                "overall_score": 0,
                "privacy_mode": "metadata_only_no_frame_storage",
                "message": "Saha pilot raporu bulunamadı veya gizlilik engeline takıldı.",
            }

        return {
            "available": True,
            "decision_level": loaded_report.get("decision", "NOT_READY_USE_POSE_OR_YOLO_PLAN"),
            "overall_score": loaded_report.get("overall_score", 0),
            "privacy_mode": "metadata_only_no_frame_storage",
            "message": "Saha pilot raporu başarıyla yüklendi.",
        }

    @classmethod
    def summarize_report(cls, report: dict[str, Any]) -> dict[str, Any]:
        """Generates statistical metadata counts for the report points."""
        test_points = report.get("test_points", [])
        ready = 0
        partial = 0
        not_ready = 0

        for pt in test_points:
            score = pt.get("point_score", 0)
            if score >= 80:
                ready += 1
            elif 50 <= score < 80:
                partial += 1
            else:
                not_ready += 1

        return {
            "test_point_count": len(test_points),
            "ready_points": ready,
            "partial_points": partial,
            "not_ready_points": not_ready,
        }

    @classmethod
    def build_dashboard_summary(cls, report: dict[str, Any]) -> dict[str, Any]:
        """Builds a rich dashboard summary matching all requested display fields."""
        summary = cls.summarize_report(report)
        next_actions = report.get("next_actions", [])
        recommended_action = next_actions[0] if next_actions else "Kamera yerleşimini ve zone sınırlarını optimize edin."

        return {
            "decision_level": report.get("decision", "NOT_READY_USE_POSE_OR_YOLO_PLAN"),
            "overall_score": report.get("overall_score", 0),
            "venue_type": report.get("venue_type", "unknown"),
            "measured_preview_fps": report.get("measured_preview_fps", 30),
            "test_point_count": summary["test_point_count"],
            "ready_points": summary["ready_points"],
            "partial_points": summary["partial_points"],
            "not_ready_points": summary["not_ready_points"],
            "recommended_next_action": recommended_action,
            "privacy_confirmed": bool(report.get("privacy_confirmed")),
            "no_recording_confirmed": bool(report.get("no_recording_confirmed")),
            "no_identity_tracking_confirmed": bool(report.get("no_identity_tracking_confirmed")),
        }
