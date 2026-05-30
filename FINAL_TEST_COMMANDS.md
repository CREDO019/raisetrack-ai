# FINAL TEST COMMANDS (v1.0.0-rc2)

## Single-Command Final Regression (Evre 15A/15B)

Tüm API, güvenlik, gizlilik, kalibrasyon ve 404 politikalarını tek tuşla doğrulamak için final regresyon komut setini koşturabilirsiniz:

```bash
# Sadece entegrasyon ve API kontrolleri (hızlı)
python3.11 scripts/run_final_regression.py --base-url http://127.0.0.1:8000

# pytest testlerini de dahil ederek tam regresyon doğrulaması
python3.11 scripts/run_final_regression.py --base-url http://127.0.0.1:8000 --include-pytest
```

---

## Unit/integration tests

```bash
python3.11 -m pytest
```

## Preview/Auth policy

```bash
python3.11 scripts/check_preview_policy.py
python3.11 scripts/check_dashboard_auth.py --base-url http://127.0.0.1:8000
```

## Calibration/homography

```bash
python3.11 scripts/validate_calibration.py --path configs/calibration.example.json
python3.11 scripts/validate_calibration.py --path configs/calibration.homography.example.json --require-homography-ready
python3.11 scripts/compute_homography.py --path configs/calibration.homography.example.json
python3.11 scripts/homography_debug.py --path configs/calibration.homography.example.json --x 1343 --y 449
python3.11 scripts/live_homography_probe.py --calibration configs/calibration.homography.example.json --zones app/data/zones.live_test.example.json --x 1343 --y 449 --enable-homography
```

## Demo checklist

```bash
python3.11 scripts/start_live_demo.py --dry-run
python3.11 scripts/operator_checklist.py --base-url http://127.0.0.1:8000 --source 0
python3.11 scripts/final_demo_checklist.py --base-url http://127.0.0.1:8000
```

## Report export

```bash
python3.11 scripts/export_demo_report.py --base-url http://127.0.0.1:8000 --format json --output reports/demo/demo_report.json
python3.11 scripts/export_demo_report.py --base-url http://127.0.0.1:8000 --format markdown --output reports/demo/demo_report.md
```

## Final audit

```bash
python3.11 scripts/final_project_audit.py
```

## Release candidate (v1.0.0-rc2)

```bash
python3.11 scripts/build_release_candidate.py --output release/raisetrack-ai-v1.0.0-rc2
python3.11 scripts/check_release_candidate.py --path release/raisetrack-ai-v1.0.0-rc2
python3.11 scripts/export_presentation_package.py --output release/presentation_package
```

## Raw endpoint 404

```bash
curl -i http://127.0.0.1:8000/camera/frame
curl -i http://127.0.0.1:8000/camera/snapshot
curl -i http://127.0.0.1:8000/camera/stream
curl -i http://127.0.0.1:8000/loop/frame
curl -i http://127.0.0.1:8000/loop/snapshot
curl -i http://127.0.0.1:8000/loop/stream
```

## Live demo server command

```bash
RAISETRACK_HOMOGRAPHY_ENABLED=true \
RAISETRACK_CALIBRATION_PATH="$PWD/configs/calibration.homography.example.json" \
python3.11 -m uvicorn app.main:app --reload
```
