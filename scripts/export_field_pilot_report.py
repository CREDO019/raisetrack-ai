#!/usr/bin/env python3.11
"""RaiseTrack AI - Export Field Pilot Report CLI.

Parses field validation metadata, computes point/overall readiness scores, determines
the Go/No-Go decision, checks for privacy compliance, and exports to Markdown or JSON.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Add project root to sys.path to allow importing app service
sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))

from app.services.detection_mode_service import DetectionModeService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Exports field pilot reports.")
    parser.add_argument("--input", type=str, required=True, help="Input JSON test report path.")
    parser.add_argument("--output", type=str, required=True, help="Output destination path.")
    parser.add_argument("--format", type=str, required=True, choices=["markdown", "json"], help="Output format.")
    return parser.parse_args()


def check_forbidden_fields(data_str: str) -> None:
    """Verifies that no sensitive tokens or forbidden raw image references exist."""
    forbidden_words = [
        "token-value",
        "session_id_value",
        "ip_address_value",
        "data:image/jpeg",
        "base64_blob",
    ]
    for word in forbidden_words:
        if word in data_str.lower():
            raise ValueError(f"Security error: Forbidden phrase '{word}' detected in input.")


def main() -> int:
    args = parse_args()
    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        print(f"Error: Input file {args.input} does not exist.", file=sys.stderr)
        return 1

    try:
        with input_path.open(encoding="utf-8") as f:
            raw_content = f.read()
            check_forbidden_fields(raw_content)
            data = json.loads(raw_content)
    except Exception as exc:
        print(f"Error parsing input JSON: {exc}", file=sys.stderr)
        return 1

    # 1. Privacy compliance gates
    privacy = data.get("privacy_confirmed")
    recording = data.get("no_recording_confirmed")
    identity = data.get("no_identity_tracking_confirmed")

    if not privacy or not recording or not identity:
        print("FAIL: Privacy validations not confirmed in report config.", file=sys.stderr)
        return 1

    # 2. Evaluate each test point
    test_points = data.get("test_points", [])
    processed_points = []
    total_score = 0
    warnings = []

    # Get resolution properties
    res = data.get("resolution", {"width": 1280, "height": 720})
    width = res.get("width", 1280)
    height = res.get("height", 720)

    # Performance FPS check
    preview_fps = data.get("measured_preview_fps", 30)
    if preview_fps < 10:
        warnings.append(f"Kamera/Performans Uyarısı: Önizleme hızı çok düşük ({preview_fps} FPS).")

    for pt in test_points:
        label = pt.get("label", "unknown")
        dist = pt.get("distance_m", 0)
        p_height = pt.get("person_height_px", 0)
        h_size = pt.get("hand_size_px", 0)
        z_hit = pt.get("zone_hit", True)
        q_hit = pt.get("queue_hit", True)

        # Call DetectionModeService for mode recommendation
        mode_data = DetectionModeService.recommend_mode(
            frame_width=width,
            frame_height=height,
            estimated_person_height_px=p_height,
            estimated_hand_size_px=h_size,
        )
        rec_mode = mode_data["recommended_mode"]

        # Calculate point score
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

    # 3. Overall Readiness Score & Decision Level
    avg_score = int(total_score / len(test_points)) if test_points else 0

    if avg_score >= 80:
        decision = "READY_FOR_MVP_DEMO"
    elif 50 <= avg_score < 80:
        decision = "PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT"
    else:
        decision = "NOT_READY_USE_POSE_OR_YOLO_PLAN"

    # Next Actions recommendation
    next_actions = []
    if decision == "READY_FOR_MVP_DEMO":
        next_actions.append("Saha kurulumu MVP testi için uygundur. Demo provasına geçebilirsiniz.")
    elif decision == "PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT":
        next_actions.append("Kamerayı zone alanlarına daha da yaklaştırın veya eğim açısını dikey konumlandırın.")
        next_actions.append("Işıklandırmayı parmak parlamalarını engelleyecek şekilde düzenleyin.")
    else:
        next_actions.append("MediaPipe Hands bu salonda yetersiz kalmaktadır. YOLO veya Pose planını uygulayın.")

    # Create output directory
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if args.format == "markdown":
        md = []
        md.append(f"# Field Pilot Report - {data.get('venue_type', 'classroom_or_small_hall')}")
        md.append(f"**Test Tarihi:** {data.get('test_date', 'YYYY-MM-DD')}")
        md.append(f"**Kamera Cihazı:** {data.get('camera_device', 'webcam')}")
        md.append(f"**Çözünürlük:** {width}x{height} @ {data.get('target_fps', 30)} FPS")
        md.append(f"**Ölçülen Akış Hızı:** {preview_fps} FPS")
        md.append("\n## 1. Gizlilik Beyanı ve Doğrulama")
        md.append(f"- [x] Gizlilik Onayı (`privacy_confirmed`): {privacy}")
        md.append(f"- [x] Görüntü Kaydı Yok (`no_recording_confirmed`): {recording}")
        md.append(f"- [x] Kişi Takibi Yok (`no_identity_tracking_confirmed`): {identity}")
        md.append("\n## 2. Test Noktası Sonuçları")
        md.append("| Nokta | Mesafe (m) | Kişi (px) | El (px) | Zone Hit | Queue Hit | Skor | Önerilen Mod |")
        md.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
        for p in processed_points:
            md.append(f"| {p['label']} | {p['distance_m']}m | {p['person_height_px']}px | {p['hand_size_px']}px | {'Evet' if p['zone_hit'] else 'Hayır'} | {'Başarılı' if p['queue_hit'] else 'Hatalı'} | {p['point_score']} | {p['recommended_mode']} |")
        md.append("\n## 3. Go/No-Go Kararı")
        md.append(f"**Saha Hazırlık Skoru:** {avg_score} / 100")
        md.append(f"**KARAR SEVİYESİ:** `{decision}`")
        if warnings:
            md.append("\n## 4. Uyarılar ve Sınırlılıklar")
            for w in warnings:
                md.append(f"- {w}")
        md.append("\n## 5. Önerilen Sonraki Aksiyonlar")
        for action in next_actions:
            md.append(f"- {action}")
        md.append("\n\nFIELD PILOT REPORT EXPORT COMPLETE")

        output_path.write_text("\n".join(md), encoding="utf-8")
        print("\n".join(md))

    elif args.format == "json":
        report_json = {
            "venue_type": data.get("venue_type"),
            "test_date": data.get("test_date"),
            "camera_device": data.get("camera_device"),
            "resolution": res,
            "measured_preview_fps": preview_fps,
            "privacy_compliance": {
                "privacy_confirmed": privacy,
                "no_recording_confirmed": recording,
                "no_identity_tracking_confirmed": identity,
            },
            "points": processed_points,
            "overall_score": avg_score,
            "decision": decision,
            "warnings": warnings,
            "next_actions": next_actions,
        }
        json_output = json.dumps(report_json, indent=2)
        output_path.write_text(json_output, encoding="utf-8")
        print(json_output)
        print("FIELD PILOT REPORT EXPORT COMPLETE")

    return 0


if __name__ == "__main__":
    sys.exit(main())
