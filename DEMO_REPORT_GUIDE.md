# DEMO REPORT GUIDE (v1.0.0-rc2)

## Amac

Demo report, canli akisin anonim metadata ozetini cikarmak icin vardir. Rapor, operatora demo hazirlik durumunu gosterir ve teslimat dosyasina eklenebilir.

## API Endpointleri

- `GET /demo/status`
- `GET /demo/report`
- `GET /demo/report/markdown`

## /demo/report Icerigi

JSON rapor su alanlari icerir:

- `generated_at`
- `project_version`
- `privacy_mode`
- `total_zones`
- `active_queue_count`
- `event_counts_by_state`
- `raise_counts_by_zone`
- `calibration_loaded`
- `homography_enabled`
- `homography_ready`
- `homography_method`
- `reprojection_error_mean`
- `reprojection_error_max`
- `preview_enabled`
- `preview_audit_count`
- `raw_endpoint_policy`
- `limitations`
- `next_steps`

Ek bolumler:

- `operator_summary`
- `privacy_summary`
- `calibration_summary`
- `queue_summary`

## Export Komutlari

```bash
python3.11 scripts/export_demo_report.py \
  --base-url http://127.0.0.1:8000 \
  --format json \
  --output reports/demo/demo_report.json

python3.11 scripts/export_demo_report.py \
  --base-url http://127.0.0.1:8000 \
  --format markdown \
  --output reports/demo/demo_report.md
```

## Privacy Constraints

Demo raporu asla su verileri icermez:

- frame/image/video/base64
- raw credential degerleri
- tam session id
- tam IP
- kisi adi / kimlik / yuz / biyometrik veri

Rapor yalnizca anonim metadata icerir.

## Release Candidate Entegrasyonu

Demo report, `build_release_candidate.py` calistirildiginda mevcutsa `reports/demo/` altindan release klasorune kopyalanir.

Sunum paketi icin markdown rapor:

```bash
python3.11 scripts/export_presentation_package.py --output release/presentation_package
```

Bu paket yalnizca dokuman ve metadata rapor dosyalari tasir.

## Saha Pilot Raporu Iliskisi (Field Pilot Integration)

Evre 19A itibariyla, saha testlerinden elde edilen Go/No-Go karari ve sayisal metadatasi da dashboard uzerinde "Saha Pilot Karari" paneli ile operator ekranindan takip edilebilmektedir. `/field-pilot/summary` ve `/field-pilot/status` API endpointleri uzerinden sunulan bu veriler, demo raporu gibi tamamen gizlilik-uyumlu sayisal metadatalardir ve herhangi bir sızıntı riski tasimaz.

