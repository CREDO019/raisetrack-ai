# scripts/

Bu dizin RaiseTrack AI geliştirme ve doğrulama araçlarını içerir.

## demo_smoke.py – Local Demo / Smoke Script (Evre 5D)

Gerçek kamera, MediaPipe veya YOLO gerektirmeden uçtan uca temel API akışını doğrular.

### Ne yapar?

1. Sunucu sağlık kontrolü (`GET /health`)  
2. Zone listesini yükler ve `seat-a1`'in varlığını doğrular (`GET /zones`)  
3. State makinesini sıfırlar (`POST /events/reset`)  
4. Deterministik `mock-sequence` ile `seat-a1` için 1.6 s aralıklı iki `hand_raised=true` gözlemi gönderir (`POST /events/mock-sequence`)  
5. `ACTIVE_REQUEST` oluştuğunu doğrular (`GET /events/active`)  
6. Queue sayısının 1 olduğunu doğrular (`GET /queue`)  
7. `seat-a1`'i atar → `ASSIGNED` durumunu doğrular (`POST /events/seat-a1/assign`)  
8. Assign sonrası queue erişilebilirliğini kontrol eder (`GET /queue`)  
9. `seat-a1`'i teslim eder → `SERVED` durumunu doğrular (`POST /events/seat-a1/served`)  
10. Özet yazdırır (`GET /events/summary`)

### Gereksinimler

- Python 3.11 (veya 3.10+)  
- Yalnızca standart kütüphane kullanır (`urllib`, `json`, `argparse`)  
- Ek bağımlılık **yoktur**  
- Gerçek kamera **gerekmez**  
- MediaPipe / YOLO / AI algılama **gerekmez**  
- Frame / görüntü / video **yoktur**

### Kullanım

```bash
# 1) Sunucuyu başlat (ayrı terminal)
cd raisetrack-ai
source .venv/bin/activate
uvicorn app.main:app --reload

# 2) Smoke scriptini çalıştır (başka bir terminal)
cd raisetrack-ai
python3.11 scripts/demo_smoke.py

# Özel adres kullanmak istersen:
python3.11 scripts/demo_smoke.py --base-url http://127.0.0.1:8000
```

### Beklenen çıktı

```
RaiseTrack AI – Demo Smoke  [http://127.0.0.1:8000]
--------------------------------------------------
[PASS] health ok
[PASS] zones loaded: 5
[PASS] state reset
[PASS] mock sequence activated seat-a1
[PASS] ACTIVE_REQUEST confirmed: seat-a1
[PASS] queue count: 1
[PASS] assigned seat-a1
[PASS] queue reachable after assign
[PASS] served seat-a1
       summary: seat-a1 → state=SERVED, raise_count=1

DEMO PASS
```

### Hata durumu

```
[FAIL] health – sunucu erişilemiyor: ...
DEMO FAIL
```

Çıkış kodu:  
- `0` → DEMO PASS (tüm adımlar başarılı)  
- `1` → DEMO FAIL (en az bir adım başarısız)

### Faz sınırları (bilinçli ertelemeler)

Bu script Evre 5D kapsamında aşağıdakiler **yoktur** ve olmayacaktır:

| Özellik | Durum |
|---|---|
| Canlı kamera | ❌ Yok |
| MediaPipe inference | ❌ Yok |
| YOLO | ❌ Yok |
| ByteTrack | ❌ Yok |
| Homografi | ❌ Yok |
| Çoklu kamera | ❌ Yok |
| Frame/snapshot/stream endpoint | ❌ Yok |
| Ham görüntü/video kaydı | ❌ Yok |
| Dashboard testi | ❌ Yok |

---

## Evre 7C Dataset Tooling Scriptleri

### prepare_dataset.py

Annotated klasöründeki image/label eşlerini çıkarır, eksik/orphan dosyaları raporlar.
`--apply` ile eşleşen çiftleri `data/yolo/_prepared/` altına kopyalar.

```bash
python3.11 scripts/prepare_dataset.py \
  --source data/annotated \
  --output data/yolo \
  --dry-run
```

### validate_annotations.py

Annotation kalite kontrolü yapar:
- class_id ve bbox formatı
- 0-1 aralık kontrolü
- missing/orphan/empty label uyarıları
- name-like filename riski uyarısı

```bash
python3.11 scripts/validate_annotations.py \
  --images data/annotated/images \
  --labels data/annotated/labels \
  --config configs/dataset.example.yaml
```

### generate_dataset_manifest.py

Dataset istatistiklerinden manifest JSON üretir.

```bash
python3.11 scripts/generate_dataset_manifest.py \
  --dataset data/yolo \
  --config configs/dataset.example.yaml \
  --output data/dataset_manifest.json \
  --dry-run
```

---

## Evre 7C.5 Dummy Dataset Dry Run Scriptleri

### create_dummy_dataset.py

Gerçek kişi görüntüsü kullanmadan küçük sentetik PNG + YOLO label çiftleri üretir.
Model eğitimi veya inference yapmaz.

```bash
python3.11 scripts/create_dummy_dataset.py \
  --output data/samples/dummy_yolo \
  --count 6 \
  --dry-run

python3.11 scripts/create_dummy_dataset.py \
  --output data/samples/dummy_yolo \
  --count 6 \
  --apply \
  --overwrite
```

### run_dataset_dry_run.py

Temp klasörde uçtan uca dataset pipeline provasını çalıştırır:
dummy annotated → prepare → split → validate → stats → manifest.

```bash
python3.11 scripts/run_dataset_dry_run.py
```

Beklenen sonuç:

```text
DATASET DRY RUN PASS
```

Bu script repo `data/yolo` klasörünü varsayılan olarak değiştirmez.

---

## Evre 7D.0 Training Scaffold Scriptleri

### plan_yolo_training.py

Training config scaffold'u okur ve plan basar. YOLO train calistirmaz, model indirmez.

```bash
python3.11 scripts/plan_yolo_training.py \
  --config configs/training.example.yaml
```

### check_training_readiness.py

Dataset, dataset config ve training config hazirlik durumunu kontrol eder.
Bos dataset icin kontrollu `NOT_READY_EMPTY_DATASET` sonucu beklenir.

```bash
python3.11 scripts/check_training_readiness.py \
  --dataset data/yolo \
  --dataset-config configs/dataset.example.yaml \
  --training-config configs/training.example.yaml
```

### create_readiness_fixture.py

Sentetik YOLO train/val/test split fixture uretir. Gercek kisi goruntusu veya model artifact olusturmaz.

```bash
python3.11 scripts/create_readiness_fixture.py \
  --output /tmp/raisetrack_readiness_dataset \
  --count 9 \
  --apply \
  --overwrite
```

### check_pilot_readiness.py

Pilot/dummy dataset icin ayrintili readiness kontrolu yapar. `READY`, egitim yapildigi anlamina gelmez.

```bash
python3.11 scripts/check_pilot_readiness.py \
  --dataset /tmp/raisetrack_readiness_dataset \
  --dataset-config configs/dataset.example.yaml \
  --training-config configs/training.example.yaml \
  --manifest /tmp/raisetrack_readiness_dataset/dataset_manifest.json
```

---

## Evre 7E Intake ve Privacy Review Scriptleri

### create_intake_manifest.py

Annotated staging klasorunden metadata-only intake manifest uretir. Goruntu icerigini analiz etmez, yuz tanima yapmaz ve training calistirmaz.

```bash
python3.11 scripts/create_intake_manifest.py \
  --source data/annotated \
  --output data/intake_manifest.json \
  --dry-run
```

### validate_intake_manifest.py

Intake manifest zorunlu alanlarini, allowed-use politikasini, consent/privacy bayraklarini ve forbidden artifact referanslarini kontrol eder.

```bash
python3.11 scripts/validate_intake_manifest.py \
  --manifest data/intake_manifest.json
```

### check_privacy_review.py

Intake manifest ve dataset manifesti birlikte okuyarak privacy review gate sonucu uretir. `READY`, yalnizca manifest seviyesinde privacy kapisinin gectigi anlamina gelir; model egitimi yapmaz.

```bash
python3.11 scripts/check_privacy_review.py \
  --intake-manifest data/intake_manifest.json \
  --dataset-manifest data/dataset_manifest.json
```

---

## Evre 7F Package Builder Scriptleri

### build_pilot_dataset_package.py

Pilot dataset hazirlik zincirini tek komutta orkestre eder:
intake/privacy/annotation/prepare/split/validate/stats/manifest/readiness/package report.

Ne yapmaz:

- YOLO train calistirmaz.
- Ultralytics import etmez.
- Model indirmez veya inference yapmaz.
- Frame, video, base64 veya model artifact uretmez.

```bash
python3.11 scripts/build_pilot_dataset_package.py \
  --config configs/pilot_package.example.json \
  --dry-run
```

---

## Evre 8A Camera Smoke Scriptleri

### camera_smoke.py

Calisan backend'e API uzerinden baglanip kamera configure/start/status/stop ve tek kare `detection/run-once` akisini test eder.

Ne yapmaz:

- `/camera/frame`, `/camera/snapshot`, `/camera/stream` cagirmak yok.
- Frame, image, video veya base64 response kabul etmek yok.
- Ham goruntu/video/fotograf yazmak yok.
- Surekli inference loop veya canli dashboard yok.

```bash
python3.11 scripts/camera_smoke.py \
  --base-url http://127.0.0.1:8000 \
  --source 0 \
  --adapter mediapipe
```

Kamera veya adapter kullanilamiyorsa default non-strict mod controlled PASS verebilir. `--strict` kameranin running duruma gecmesini bekler.

### camera_loop_smoke.py

Loop endpointlerini metadata-only sekilde test eder. Varsayilan olarak fake adapter ile manuel tick calistirir.

```bash
python3.11 scripts/camera_loop_smoke.py \
  --base-url http://127.0.0.1:8000 \
  --adapter fake \
  --ticks 3
```

Ne yapmaz:

- `/camera/frame`, `/camera/snapshot`, `/camera/stream` cagirmak yok.
- `/loop/frame`, `/loop/snapshot`, `/loop/stream` cagirmak yok.
- Frame/image/video/base64 response kabul etmek yok.

---

## Evre 8C Local Camera ve Live Test Scriptleri

### local_camera_probe.py

OpenCV ile local source indexlerini API kullanmadan memory-only test eder. Goruntu gostermez ve dosyaya yazmaz.

```bash
python3.11 scripts/local_camera_probe.py --sources 0,1,2
python3.11 scripts/local_camera_probe.py --sources 0,1,2 --strict
```

Sonuc:

- `LOCAL CAMERA PROBE: READY`
- `LOCAL CAMERA PROBE: NO_CAMERA_AVAILABLE`

### live_test_checklist.py

Canli test oncesi backend, dashboard, camera, detection, loop, queue ve raw endpoint 404 kontrollerini tek komutla calistirir.

```bash
python3.11 scripts/live_test_checklist.py \
  --base-url http://127.0.0.1:8000 \
  --source 0
```

Non-strict modda camera unavailable / adapter unavailable / camera_not_running controlled kabul edilebilir. Strict mod kamera running ve islenmis loop tick bekler.

---

## Evre 8D Camera Source ve Hand Detection Debug Scriptleri

### camera_source_diagnostics.py

OpenCV source indexlerini birden fazla memory-only sample ile test eder. Cozunurluk, fps, backend, brightness, variance ve read timing metadatasi uretir. `continuity_camera_possible` kesin tespit degildir; yalnizca heuristic sinyaldir.

```bash
python3.11 scripts/camera_source_diagnostics.py --sources 0,1,2,3,4
python3.11 scripts/camera_source_diagnostics.py --sources 0,1,2 --json
```

### mediapipe_hand_debug.py

Secili source ve MediaPipe adapter ile sample bazli el algilama debug metadatasi uretir. `MODEL_ASSET_MISSING`, `NO_HAND_DETECTED` veya `HAND_DETECTED` gibi kontrollu sonuc basar.

```bash
python3.11 scripts/mediapipe_hand_debug.py --source 0 --samples 20
python3.11 scripts/mediapipe_hand_debug.py --source 0 --samples 20 --json
```

Ne yapmaz:

- Goruntu gostermez.
- Frame/screenshot kaydetmez.
- Base64 uretmez.
- Raw camera/loop endpointi cagirmak veya olusturmak yok.

---

## Evre 8E Zone Alignment Scriptleri

### zone_alignment_debug.py

El point koordinatini source frame coordinate space'ten zone coordinate space'e olcekler. Default olarak network cagirmadan yalnizca numeric mapping yapar; `--base-url` verilirse mapped point ile `/zones/hit-test` cagirabilir.

```bash
python3.11 scripts/zone_alignment_debug.py \
  --x 1343 \
  --y 449 \
  --frame-width 1920 \
  --frame-height 1080 \
  --zone-width 1280 \
  --zone-height 720
```

### create_live_test_zone.py

Canli kamera testinde genis bir gecici zone dosyasi olusturur. Varsayilan polygon `x=1343, y=449` noktasini kapsar.

```bash
python3.11 scripts/create_live_test_zone.py \
  --output app/data/zones.live_test.example.json \
  --width 1920 \
  --height 1080
```

Yeni varsayilan genis demo polygonu:

```text
[[550, 120], [1780, 120], [1780, 820], [550, 820]]
```

Bu scriptler goruntu gostermez, frame kaydetmez, base64 uretmez ve YOLO/ByteTrack/homografi calistirmaz.

## Evre 8G Canli Demo Baslatici ve Operator Checklist

### start_live_demo.py

Canli demo icin live zone dosyasini, MediaPipe model yolunu ve uvicorn komutunu Turkce ciktiyla hazirlar. Server baslatabilir veya sadece calistirilacak komutu yazdirabilir.

```bash
python3.11 scripts/start_live_demo.py --create-zone --print-command
python3.11 scripts/start_live_demo.py --create-zone --run-server
```

Bu script frame/goruntu/video kaydetmez, kamera frame'i okumaz ve sadece env/config hazirligi yapar.

### operator_checklist.py

Server acikken canli demo oncesi operator kontrollerini yapar: `/health`, `/dashboard/`, `live-test-zone`, hit-test, detection/camera/queue durumu ve raw endpoint 404 kontrolleri.

```bash
python3.11 scripts/operator_checklist.py \
  --base-url http://127.0.0.1:8000 \
  --source 0
```

`--strict` verilirse kamera `running` ve MediaPipe adapter hazirligi da beklenir. Non-strict mod demo oncesi okunabilirlik ve guvenlik kontrolleri icindir.

## Evre 9A Media Preview Policy Notu

Canli demo scriptleri metadata-only calismaya devam eder. Evre 9A yalnizca kapali policy durumunu raporlayan endpoint ekler:

```bash
curl http://127.0.0.1:8000/media-preview/status
```

Bu evrede preview, snapshot, stream veya recording endpoint'i acilmaz.

## Evre 9A.1 Preview Policy Check Scripti

### check_preview_policy.py

Policy dokümanlarının ve config'in güvenli varsayılanları koruduğunu doğrular. Sunucu gerekmez; yalnızca dosya sistemi kontrollerini çalıştırır.

**Ne kontrol eder:**

- Zorunlu policy dokümanları mevcut (`MEDIA_PREVIEW_POLICY.md`, `PREVIEW_THREAT_MODEL.md`, `PREVIEW_OPERATOR_CONSENT.md`, `PREVIEW_AUDIT_POLICY.md`)
- `configs/media_preview.example.json` mevcut ve güvenli varsayılanları içeriyor
- Config'de `media_preview_enabled=false`, `allow_recording=false`, `allow_snapshot=false`, `allow_stream=false`, `production_allowed=false`
- Dokümanlar "yüz tanıma", "kişi kimliği", "görüntü kaydı" ifadelerini içeriyor
- Raw endpoint politikası belgelenmiş
- "default kapalı", "local-only", "token" ifadeleri dokümanlar içinde mevcut

**Ne yapmaz:**

- Sunucu başlatmaz.
- HTTP isteği göndermez.
- Görüntü, frame veya video üretmez.
- Config'i değiştirmez.

```bash
python3.11 scripts/check_preview_policy.py
```

Beklenen çıktı:

```text
PREVIEW POLICY CHECK PASS
```

**Hata durumu:**

```text
PREVIEW POLICY CHECK FAIL
```

Çıkış kodu: `0` → PASS, `1` → FAIL

## Evre 10A Calibration Scriptleri

### validate_calibration.py

Calibration JSON dosyasını metadata-only kurallara göre doğrular.

```bash
python3.11 scripts/validate_calibration.py \
  --path configs/calibration.example.json
```

Homography ready zorunlu kontrol:

```bash
python3.11 scripts/validate_calibration.py \
  --path configs/calibration.homography.example.json \
  --require-homography-ready
```

Kontroller:

- Dosya var mı, JSON parse ediliyor mu
- Nokta sayısı `>= 4`
- Point `id` değerleri benzersiz mi
- `image/target` iki elemanlı numerik ve negatif olmayan koordinat mı
- `coordinate_space` / `target_space` boyutları `> 0` mı
- `privacy_mode=metadata_only_no_frame_storage`
- `purpose` kimlik takibi etkinleştirmiyor mu

Başarılı çıktı:

```text
CALIBRATION VALIDATION PASS
```

### calibration_debug.py

Kalibrasyon dosyasını yükler, girilen noktayı `identity_placeholder` veya `homography` yöntemiyle map eder ve metadata özetini yazdırır.

```bash
python3.11 scripts/calibration_debug.py \
  --path configs/calibration.example.json \
  --x 1343 \
  --y 449
```

Homography açık debug:

```bash
python3.11 scripts/calibration_debug.py \
  --path configs/calibration.homography.example.json \
  --x 1343 \
  --y 449 \
  --method auto \
  --enable-homography
```

Başarılı çıktıda `method=identity_placeholder` (kapalıyken) veya `method=homography` (hazırken) beklenir.

## Evre 10B/10C Homography Scriptleri

### compute_homography.py

Kalibrasyon noktalarından 3x3 homografi matrisi hesaplar ve reprojection hata özetini yazdırır.

```bash
python3.11 scripts/compute_homography.py \
  --path configs/calibration.homography.example.json
```

Opsiyonlar:

```bash
--json
--fail-on-error-threshold
--max-error 25.0
```

Başarılı çıktı:

```text
HOMOGRAPHY COMPUTATION PASS
```

### homography_debug.py

Hesaplanan homografi ile tek nokta mapping debug çıktısı üretir.

```bash
python3.11 scripts/homography_debug.py \
  --path configs/calibration.homography.example.json \
  --x 1343 \
  --y 449
```

Beklenen örnek sonuç yaklaşık:

- `mapped_x ≈ 895.33`
- `mapped_y ≈ 299.33`

Bu script görüntü/frame/video/base64 üretmez.

## Evre 10D/10E Pipeline & Live Mapping Scriptleri

### live_homography_probe.py

Kamera açmadan, metadata-only point observation için pipeline mapping zincirini ve zone hit sonucunu doğrular.

```bash
python3.11 scripts/live_homography_probe.py \
  --calibration configs/calibration.homography.example.json \
  --zones app/data/zones.live_test.example.json \
  --x 1343 \
  --y 449 \
  --enable-homography
```

Opsiyonel:

```bash
--json
```

Başarılı çıktı son satırı:

```text
LIVE HOMOGRAPHY PROBE COMPLETE
```

### homography_pipeline_smoke.py

Çalışan backend üzerinde detection pipeline homography davranışını API üzerinden smoke test eder.

```bash
RAISETRACK_HOMOGRAPHY_ENABLED=true \
RAISETRACK_CALIBRATION_PATH="$PWD/configs/calibration.homography.example.json" \
python3.11 scripts/homography_pipeline_smoke.py \
  --base-url http://127.0.0.1:8000 \
  --x 1343 \
  --y 449
```

Script yalnızca metadata endpointlerini kullanır:

- `GET /calibration/status`
- `POST /calibration/map-point`
- `POST /events/reset`
- `POST /detection/run-once` (seed point observation)
- `GET /queue`

Raw media endpointlerini (`/camera/frame`, `/camera/snapshot`, `/camera/stream`, `/loop/frame`, `/loop/snapshot`, `/loop/stream`) çağırmaz.

## Evre 11A/11B/11C Final Demo Scriptleri

### final_demo_checklist.py

Sunum oncesi tek komutla final demo readiness kontrolu yapar.

```bash
python3.11 scripts/final_demo_checklist.py --base-url http://127.0.0.1:8000
```

Strict kontrol:

```bash
python3.11 scripts/final_demo_checklist.py --base-url http://127.0.0.1:8000 --strict
```

Kontroller:

- `/health`
- `/dashboard/`
- `/zones`
- `/queue`
- `/calibration/status`
- `/calibration/homography`
- `/media-preview/status`
- `/demo/status`
- `/demo/report`
- raw legacy endpoint 404 politikasi

Basarili cikti:

```text
FINAL DEMO CHECKLIST PASS
```

### export_demo_report.py

Canli backend'den demo raporunu JSON veya Markdown olarak diske export eder.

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

Kurallar:

- Output klasoru yoksa otomatik olusturulur.
- Rapor parse edilemiyorsa veya forbidden media/token/session/ip paterni bulunursa FAIL verir.
- Markdown cikti `Privacy Summary` bolumu icermelidir.

### final_project_audit.py

Repo duzeyinde final privacy/artifact audit calistirir.

```bash
python3.11 scripts/final_project_audit.py
```

Kontroller:

- forbidden artifact uzantilari (`.mp4`, `.mov`, `.avi`, `.mkv`, `.pt`, `.onnx`, `.engine`, `.tflite`)
- forbidden klasorler (`runs/`, `wandb/`)
- zorunlu final dokumanlarin varligi
- README/PRIVACY policy ifadeleri

Basarili cikti:

```text
FINAL PROJECT AUDIT PASS
```

---

## Evre 12A/12B/12C - Release Candidate Scriptleri

### build_release_candidate.py

Final teslimat dosyalarini tek release klasorunde toplar.

```bash
python3.11 scripts/build_release_candidate.py --output release/raisetrack-ai-v1.0.0-rc2
```

### check_release_candidate.py

Olusan release klasorunun tamlik ve privacy/artifact kosullarini kontrol eder.

```bash
python3.11 scripts/check_release_candidate.py --path release/raisetrack-ai-v1.0.0-rc2
```

### export_presentation_package.py

Sunumda kullanilacak ozet dokuman paketini uretir.

```bash
python3.11 scripts/export_presentation_package.py --output release/presentation_package
```

---

## Evre 15A/15B - Final Regression Otomasyon Scripti

### run_final_regression.py

Tüm sistem regresyonlarını, API gizlilik standartlarını, kalibrasyon/homografi akışını ve 404 politikalarını tek tuşla doğrulamak için tasarlanmış final regresyon betiğidir.

**Ne yapar:**
1. `check_dashboard_auth.py` doğrulaması
2. `check_preview_policy.py` doğrulaması
3. `final_project_audit.py` doğrulaması
4. `final_demo_checklist.py` doğrulaması
5. `validate_calibration.py configs/calibration.example.json`
6. `validate_calibration.py configs/calibration.homography.example.json --require-homography-ready`
7. `compute_homography.py` matris hesaplaması
8. `homography_debug.py` nokta mapping kontrolü
9. Raw endpoint HTTP 404 politikası sorgulaması
10. `--include-pytest` verilirse `pytest` test paketi çalıştırılması

```bash
# Sadece API ve mimari denetimler (hızlı)
python3.11 scripts/run_final_regression.py --base-url http://127.0.0.1:8000

# Tam pytest entegrasyonu ile beraber
python3.11 scripts/run_final_regression.py --base-url http://127.0.0.1:8000 --include-pytest
```

Başarılı Çıktı Son Satırı:
```text
FINAL REGRESSION PASS
```

