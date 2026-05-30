# FINAL DELIVERY CHECKLIST (Evre 11A / 11B / 11C / 14A / 14B / 14C / 14D / 15A / 15B)

## Zorunlu Komutlar

- [x] `python3.11 -m pytest` PASS
- [x] `python3.11 -m pytest tests/test_control_endpoint_auth.py` PASS
- [x] `python3.11 scripts/check_preview_policy.py` PASS
- [x] `python3.11 scripts/check_dashboard_auth.py` PASS
- [x] `python3.11 scripts/final_demo_checklist.py --base-url http://127.0.0.1:8000` PASS
- [x] `python3.11 scripts/final_project_audit.py` PASS
- [x] `python3.11 scripts/run_final_regression.py --base-url http://127.0.0.1:8000` PASS
- [x] `python3.11 scripts/export_demo_report.py --base-url http://127.0.0.1:8000 --format json --output reports/demo/demo_report.json` PASS
- [x] `python3.11 scripts/export_demo_report.py --base-url http://127.0.0.1:8000 --format markdown --output reports/demo/demo_report.md` PASS

## API ve Privacy Kontrolleri

- [x] `/demo/status` 200
- [x] `/demo/report` 200
- [x] `/demo/report/markdown` 200
- [x] `/auth/dashboard/status` 200
- [x] `/auth/dashboard/verify` 200/401/403
- [x] Kamera, Loop, Events ve Preview Session POST endpointleri token ve rol korumalı (seçenek aktifken)
- [x] Raw legacy endpointler 404:
  - [x] `/camera/frame`
  - [x] `/camera/snapshot`
  - [x] `/camera/stream`
  - [x] `/loop/frame`
  - [x] `/loop/snapshot`
  - [x] `/loop/stream`
- [x] Demo report goruntu/video/base64/tam session/tam IP icermez

## Sunum Paketi

- [x] `README.md` Evre 11, 14A/14B, 14C/14D ve 15A/15B bölümleri güncel
- [x] `PRIVACY_CHECKLIST.md` Evre 11, 14A/14B, 14C/14D ve 15A/15B maddeleri güncel
- [x] `FINAL_DEMO_GUIDE.md` güncel
- [x] `DEMO_REPORT_GUIDE.md` hazır
- [x] Dashboard `Demo Durumu` ve `Demo Raporu` bölümleri görünür
- [x] Dashboard auth ve erişim durumu paneli görünür ve gated kontroller doğrulanmış
- [x] `X-RaiseTrack-Dashboard-Role: operator` başlığı static olarak frontend isteklerine enjekte ediliyor

## Bilincli Ertelemeler Onayi

- [x] Yuz tanima yok
- [x] Kisi kimligi yok
- [x] ByteTrack yok
- [x] YOLO inference/train yok
- [x] Coklu kamera yok
- [x] Snapshot/raw frame/base64 endpoint yok
- [x] Goruntu kaydi yok

## Evre 15A / 15B - Release Candidate Refresh & Final Regression Lock

- [x] `python3.11 scripts/build_release_candidate.py --output release/raisetrack-ai-v1.0.0-rc2` PASS
- [x] `python3.11 scripts/check_release_candidate.py --path release/raisetrack-ai-v1.0.0-rc2` PASS
- [x] `python3.11 scripts/export_presentation_package.py --output release/presentation_package` PASS
- [x] `VERSION` dosyasi `v1.0.0-rc2`
- [x] `RELEASE_MANIFEST.json` valid
- [x] Dashboard release etiketi gorunur (`RaiseTrack AI v1.0.0-rc2`)
- [x] Release package forbidden artifact icermez
- [x] Presentation package forbidden artifact icermez
- [x] pytest PASS
- [x] check_dashboard_auth PASS
- [x] check_preview_policy PASS
- [x] final_project_audit PASS
- [x] final_demo_checklist PASS
- [x] run_final_regression PASS
- [x] release candidate rc2 build PASS
- [x] rc2 check PASS
- [x] `presentation package export` PASS
- [x] `raw endpoint 404` PASS
- [x] `privacy checklist reviewed`

## Evre 19A - Field Pilot Dashboard Integration & Final Binder

- [x] Dashboard `Saha Pilot Kararı` kartı eklenmiş ve dinamik çalışıyor
- [x] Rapor yükleme, yenileme ve JSON detayı gösterme butonları çalışıyor
- [x] `field_pilot_report_service.py` ve `routes_field_pilot.py` stabil çalışıyor
- [x] `/field-pilot/status`, `/field-pilot/report`, `/field-pilot/summary` API yolları 200/kontrollü fallback yanıtları üretiyor
- [x] `build_release_candidate.py` saha kılavuzlarını ve pilot raporlarını release klasörüne dahil ediyor
- [x] `export_presentation_package.py` sunum paketine ilgili saha kılavuzunu ve md raporunu kopyalıyor
- [x] `final_project_audit.py` saha dokümanlarını, sızıntı/leak durumlarını ve privacy onaylarını statik olarak denetliyor

