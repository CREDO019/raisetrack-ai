#!/usr/bin/env python3.11
"""Camera performance probe script.

Measures OpenCV camera read latency, actual resolution, frame variance,
and throughput FPS for different preset configurations.
Respects the privacy line: NO image files are saved, and NO windows are opened.
"""

from __future__ import annotations

import argparse
import sys
import time


def main() -> int:
    parser = argparse.ArgumentParser(description="Camera performance probe CLI.")
    parser.add_argument("--source", type=str, default="0", help="Camera source index or URL.")
    parser.add_argument(
        "--presets",
        type=str,
        default="1920x1080@30,1280x720@30,1280x720@60",
        help="Comma-separated list of WxH@FPS presets to test.",
    )
    parser.add_argument("--samples", type=int, default=60, help="Number of frames to read per preset.")
    parser.add_argument("--delay-ms", type=int, default=0, help="Delay in milliseconds between reads.")
    args = parser.parse_args()

    # Parse source
    source: int | str = args.source
    if source.isdigit():
        source = int(source)

    # Parse presets
    presets_list: list[tuple[int, int, int]] = []
    for preset_str in args.presets.split(","):
        preset_str = preset_str.strip()
        if not preset_str:
            continue
        try:
            res_part, fps_part = preset_str.split("@")
            w_part, h_part = res_part.split("x")
            presets_list.append((int(w_part), int(h_part), int(fps_part)))
        except ValueError:
            print(f"ERROR: Invalid preset format: {preset_str}", file=sys.stderr)
            return 1

    try:
        import cv2
    except ImportError:
        print("ERROR: OpenCV (cv2) is not installed in the active environment.", file=sys.stderr)
        return 1

    results = []

    print("=" * 60)
    print(f"CAMERA PERFORMANCE PROBE STARTING (Source: {source})")
    print("=" * 60)

    for w, h, fps in presets_list:
        preset_name = f"{w}x{h}@{fps}"
        print(f"\nTesting Preset: {preset_name}")
        
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            print(f" -> Result: Could not open source {source}")
            results.append((preset_name, False, 0, 0, 0, 0.0, 0.0, 0.0, "unknown"))
            cap.release()
            continue

        # Set properties
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(w))
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(h))
        cap.set(cv2.CAP_PROP_FPS, float(fps))

        # Wait a tiny bit for the camera to warm up / apply settings
        time.sleep(0.5)

        # Get actual properties
        act_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        act_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        act_fps = int(cap.get(cv2.CAP_PROP_FPS))
        
        backend = "unknown"
        try:
            backend = cap.getBackendName()
        except AttributeError:
            backend = "AVFOUNDATION" if sys.platform == "darwin" else "V4L2"

        print(f" -> Actual Settings Applied: {act_w}x{act_h} @ {act_fps} FPS (Backend: {backend})")

        # Warm-up frames
        for _ in range(5):
            cap.read()

        successful_reads = 0
        failed_reads = 0
        read_latencies: list[float] = []

        start_time = time.perf_counter()
        for _ in range(args.samples):
            t_start = time.perf_counter()
            ok, frame = cap.read()
            t_end = time.perf_counter()

            if ok and frame is not None:
                successful_reads += 1
                read_latencies.append((t_end - t_start) * 1000.0)
            else:
                failed_reads += 1

            if args.delay_ms > 0:
                time.sleep(args.delay_ms / 1000.0)
        
        total_duration = time.perf_counter() - start_time

        cap.release()

        if successful_reads == 0:
            print(" -> Result: No successful frame reads!")
            results.append((preset_name, True, act_w, act_h, act_fps, 0.0, 0.0, 0.0, backend))
            continue

        measured_fps = successful_reads / total_duration
        avg_latency = sum(read_latencies) / len(read_latencies)
        
        # Calculate variance
        variance = sum((x - avg_latency) ** 2 for x in read_latencies) / len(read_latencies)
        std_dev = variance ** 0.5

        print(f" -> Reads: {successful_reads} success, {failed_reads} failed")
        print(f" -> Measured Read Rate: {measured_fps:.2f} FPS")
        print(f" -> Average Latency: {avg_latency:.2f} ms (StdDev: {std_dev:.2f} ms)")

        results.append((
            preset_name,
            True,
            act_w,
            act_h,
            act_fps,
            measured_fps,
            avg_latency,
            std_dev,
            backend
        ))

    # Recommendation Logic
    recommended = "None"
    best_score = -1.0

    print("\n" + "=" * 60)
    print("PROBE RESULTS SUMMARY")
    print("=" * 60)
    
    for name, opened, act_w, act_h, act_fps, measured_fps, avg_lat, std_dev, backend in results:
        if not opened or measured_fps == 0:
            print(f"- {name}: FAILED to open or read frames")
            continue

        # Simple score based on resolution, measured FPS and latency stability
        score = (act_w * act_h) * measured_fps / max(1.0, avg_lat)
        print(f"- {name}: Actual: {act_w}x{act_h}@{act_fps} | Measured FPS: {measured_fps:.2f} | Avg Latency: {avg_lat:.2f}ms | Score: {score:.1f}")

        if score > best_score:
            best_score = score
            recommended = name

    print("=" * 60)
    print("CAMERA PERFORMANCE PROBE COMPLETE")
    print(f"RECOMMENDED_PRESET: {recommended}")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
