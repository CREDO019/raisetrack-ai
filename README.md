# SözSıra AI / RaiseTrack AI

RaiseTrack AI, büyük salonlar, sınıflar, konferans alanları ve belediye meclisi gibi mekanlarda el kaldırarak söz hakkı isteyen kişileri anonim koltuk veya bölge bilgisiyle takip etmek için geliştirilen yapay zeka destekli bir söz hakkı yönetim sistemidir.

İlk aşama tek kamera MVP temelidir. Bu sürümde Evre 1 kapsamında kamera servisi güvenli yaşam döngüsü (configure/start/stop/status) eklenmiştir. YOLO, ByteTrack, Jetson, DeepStream, çoklu kamera veya homografi entegrasyonu yoktur.

## Current Checkpoint — v0.6-dashboard-mvp

| | |
|---|---|
| **Sürüm** | v0.6-dashboard-mvp |
| **Test** | 259 passed, 1 skipped |
| **Demo** | `python3.11 scripts/demo_smoke.py` → DEMO PASS |
| **Dashboard** | `http://127.0.0.1:8000/dashboard/` |

### Belgeler

- 📋 [RELEASE_NOTES.md](./RELEASE_NOTES.md) — Evre 0-6 değişiklik özeti
- 🚀 [MVP_DEMO_GUIDE.md](./MVP_DEMO_GUIDE.md) — Adım adım demo rehberi
- 🏗 [ARCHITECTURE_OVERVIEW.md](./ARCHITECTURE_OVERVIEW.md) — Servis mimarisi ve veri akışı
- 🔒 [PRIVACY_CHECKLIST.md](./PRIVACY_CHECKLIST.md) — Privacy uyumluluk kontrol listesi
- 📐 [CALIBRATION_GUIDE.md](./CALIBRATION_GUIDE.md) — Evre 10A kalibrasyon metadata rehberi
- 🔢 [HOMOGRAPHY_GUIDE.md](./HOMOGRAPHY_GUIDE.md) — Evre 10B/10C homografi matrisi rehberi

### Release Check

```bash
# Sunucu çalışırken:
python3.11 scripts/check_release.py
# → RELEASE CHECK PASS
```

---

## Evre 7A – Veri Seti ve Etiketleme Stratejisi

> Bu evrede **model eğitimi yapılmamıştır.** Sadece veri seti sözleşmesi ve hazırlık altyapısı oluşturulmuştur.

### Veri Seti Belgeleri

- 📊 [DATASET_STRATEGY.md](./DATASET_STRATEGY.md) — Sınıflar, kaynaklar, gizlilik, kalite metrikleri
- 🏷 [ANNOTATION_GUIDE.md](./ANNOTATION_GUIDE.md) — YOLO bbox formatı, zor durumlar, iş akışı
- 🤖 [MODEL_TRAINING_PLAN.md](./MODEL_TRAINING_PLAN.md) — Model adayları, metrikler, eğitim planı
- 📁 [data/README.md](./data/README.md) — Klasör yapısı ve gizlilik kuralları
- ⚙️ [configs/dataset.example.yaml](./configs/dataset.example.yaml) — Örnek YOLO dataset config

### Sınıf Tanımları

| ID | Sınıf | Açıklama |
|---|---|---|
| 0 | `person` | Anonim üst gövde (kimlik yok) |
| 1 | `raised_hand` | El baş/omuz üzerinde, söz isteme |
| 2 | `ambiguous` | Belirsiz hareket (saç, esneme, telefon) |

### Dataset Yapı Kontrolü

```bash
python3.11 scripts/validate_dataset_structure.py
# → DATASET STRUCTURE CHECK PASS

```

---

## Evre 7B – Dataset Preparation Tooling

> Bu evrede **model eğitimi yapılmamıştır.** Yalnızca dataset doğrulama ve hazırlık araçları geliştirilmiştir.

### Araçlar

| Script | Komut | Amaç |
|---|---|---|
| `validate_yolo_dataset.py` | `python3.11 scripts/validate_yolo_dataset.py --dataset data/yolo --config configs/dataset.example.yaml` | YOLO dataset format doğrulama |
| `split_dataset.py` | `python3.11 scripts/split_dataset.py --source data/annotated --output data/yolo --train 0.7 --val 0.2 --test 0.1 --dry-run` | Train/val/test bölme |
| `dataset_stats.py` | `python3.11 scripts/dataset_stats.py --dataset data/yolo --config configs/dataset.example.yaml` | Dataset istatistikleri |

### Kontroller

- YOLO bbox formatı: `class_id x_center y_center width height` (0.0–1.0)
- Sınıf ID kontrolü: `person (0)`, `raised_hand (1)`, `ambiguous (2)`
- Image-label eşleşmesi, orphan label, boş label uyarısı
- Deterministik split: `seed=42`
- `--json` flag ile makine okunabilir istatistik çıktısı

### Privacy

- Gerçek kişi görüntüsü repo'ya eklenmemelidir.
- `data/raw/` ve `data/yolo/images/` Git'e commit edilmez.
- Label `.txt` dosyaları commit edilebilir (sadece koordinat ve class_id içerir).

## Evre 7C – Pilot Veri Toplama ve Annotation Quality Tooling

> Bu evrede **YOLO eğitimi yapılmaz** ve **model inference yapılmaz**. Sadece izinli pilot veri toplama protokolü, annotation kalite kontrolü ve dataset manifest üretimi eklenir.

### Yeni Belgeler

- [PILOT_DATA_COLLECTION_PROTOCOL.md](./PILOT_DATA_COLLECTION_PROTOCOL.md)
- [ANNOTATION_QUALITY_CHECKLIST.md](./ANNOTATION_QUALITY_CHECKLIST.md)
- [DATASET_MANIFEST_GUIDE.md](./DATASET_MANIFEST_GUIDE.md)
- [configs/dataset_manifest.example.json](./configs/dataset_manifest.example.json)

### Yeni Scriptler

| Script | Komut | Amaç |
|---|---|---|
| `prepare_dataset.py` | `python3.11 scripts/prepare_dataset.py --source data/annotated --output data/yolo --dry-run` | image-label eş kontrolü ve staging hazırlığı |
| `validate_annotations.py` | `python3.11 scripts/validate_annotations.py --images data/annotated/images --labels data/annotated/labels --config configs/dataset.example.yaml` | annotation kalite doğrulama |
| `generate_dataset_manifest.py` | `python3.11 scripts/generate_dataset_manifest.py --dataset data/yolo --config configs/dataset.example.yaml --output data/dataset_manifest.json --dry-run` | dataset manifest JSON üretimi |

### Evre 7C Privacy Notu

- Gerçek kişi görüntüleri repo'ya eklenmez.
- Ham video/frame uygulama içinde kaydedilmez.
- Sadece metadata odaklı kalite ve hazırlık çıktıları üretilir.

## Evre 7C.5 – Pilot Dataset Dry Run Pack

> Bu evrede **YOLO eğitimi yapılmaz**. Amaç, küçük sentetik/dummy dosyalarla dataset hazırlama zincirini prova etmektir.

### Komutlar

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

python3.11 scripts/run_dataset_dry_run.py
```

Beklenen zincir:

```text
dummy annotated
→ prepare
→ split
→ validate
→ stats
→ manifest
→ DATASET DRY RUN PASS
```

### Privacy Notu

- Dummy dataset gerçek kişi görüntüsü içermez.
- Frame/video kaydı yoktur.
- Yüz veya kişi kimliği yoktur.
- Model dosyası (`.pt`, `.onnx`, `.engine`) üretilmez.
- Eğitim veya inference çalıştırılmaz.

### Evre 7D Hazırlık Notu

7C.5 başarılıysa doğrudan eğitime geçmek yerine önce **YOLO Training Dry-Run Plan / Training Config Scaffold** hazırlanmalıdır:

- Ultralytics bağımlılık kararı
- train komut şablonları
- output klasörü ve `.gitignore` politikası
- model ağırlıklarının repo dışında tutulması
- metrik raporu şablonu

## Evre 7D.0 – YOLO Training Config Scaffold

> Bu evrede **YOLO train calistirilmaz**. Ultralytics bagimliligi eklenmez, model indirilmez ve `runs/` ciktisi uretilmez.

### Yeni Dosyalar

- [configs/training.example.yaml](./configs/training.example.yaml)
- [TRAINING_RUNBOOK.md](./TRAINING_RUNBOOK.md)
- [TRAINING_REPORT_TEMPLATE.md](./TRAINING_REPORT_TEMPLATE.md)
- [MODEL_ARTIFACT_POLICY.md](./MODEL_ARTIFACT_POLICY.md)

### Plan ve Readiness Komutlari

```bash
python3.11 scripts/plan_yolo_training.py \
  --config configs/training.example.yaml

python3.11 scripts/check_training_readiness.py \
  --dataset data/yolo \
  --dataset-config configs/dataset.example.yaml \
  --training-config configs/training.example.yaml
```

Bos `data/yolo` icin readiness sonucu su an beklenen sekilde:

```text
TRAINING READINESS: NOT_READY_EMPTY_DATASET
```

Bu bir training hatasi degildir; izinli pilot dataset hazir olmadan egitime gecilmemesi icin kontrollu durumdur.

## Evre 7D.1 – Pilot Dataset Readiness Pack

> Bu evrede **YOLO egitimi yapilmaz**. Readiness sadece datasetin egitim icin yapisal olarak hazir olup olmadigini kontrol eder.

### Komutlar

```bash
python3.11 scripts/create_readiness_fixture.py \
  --output /tmp/raisetrack_readiness_dataset \
  --count 9 \
  --apply \
  --overwrite

python3.11 scripts/generate_dataset_manifest.py \
  --dataset /tmp/raisetrack_readiness_dataset \
  --config configs/dataset.example.yaml \
  --output /tmp/raisetrack_readiness_dataset/dataset_manifest.json \
  --apply \
  --privacy-reviewed

python3.11 scripts/check_pilot_readiness.py \
  --dataset /tmp/raisetrack_readiness_dataset \
  --dataset-config configs/dataset.example.yaml \
  --training-config configs/training.example.yaml \
  --manifest /tmp/raisetrack_readiness_dataset/dataset_manifest.json
```

Beklenen sonuc:

```text
TRAINING READINESS: READY
```

`READY`, yalnizca dataset klasor yapisi, label formati, class dagilimi, manifest privacy review ve artifact policy kontrollerinin gectigi anlamina gelir. Model egitimi hala yapilmamistir.

## Evre 7E – Pilot Data Intake & Privacy Review Gate

> Bu evrede **YOLO egitimi yapilmaz**. Gercek izinli pilot veri gelmeden once metadata-only intake ve privacy review kapisi hazirlanir.

### Amac

- Pilot veri girisini manifest ile kayit altina almak.
- Dosya adi, image-label eslesmesi, forbidden artifact ve privacy flag kontrollerini standartlastirmak.
- `privacy_reviewed=true` olmadan gercek veriyle training readiness'in kabul edilmesini engellemek.

### Komutlar

```bash
python3.11 scripts/create_intake_manifest.py \
  --source data/annotated \
  --output data/intake_manifest.json \
  --dry-run

python3.11 scripts/validate_intake_manifest.py \
  --manifest data/intake_manifest.json

python3.11 scripts/check_privacy_review.py \
  --intake-manifest data/intake_manifest.json \
  --dataset-manifest data/dataset_manifest.json
```

`create_intake_manifest.py` goruntu icerigini analiz etmez, yuz tanima yapmaz ve training calistirmaz. Sadece `data/annotated/images` ve `data/annotated/labels` icin metadata manifesti uretir.

### Privacy Gate

- Gercek kisi goruntusu repo'ya eklenmez.
- Gercek pilot veri icin izin ve anonim dosya adlandirma zorunludur.
- `contains_real_people=true` ise `consent_confirmed=true` gerekir.
- Intake ve dataset manifestleri `privacy_reviewed=true` olmadan privacy gate `READY` olmaz.
- Ham video, model artifact ve stream/frame/snapshot endpointleri bu evrede yoktur.

## Evre 7F – Pilot Dataset Package Builder

> Bu evrede **YOLO egitimi yapilmaz**. Package builder yalnizca dataset hazirlik zincirini orkestre eder ve metadata-only report uretir.

### Amac

Tek komutla su zinciri prova edilir veya uygulanir:

`intake -> privacy -> annotations -> prepare -> split -> validate -> stats -> manifest -> readiness -> package report`

### Komutlar

```bash
python3.11 scripts/build_pilot_dataset_package.py \
  --config configs/pilot_package.example.json \
  --dry-run

python3.11 scripts/build_pilot_dataset_package.py \
  --config configs/pilot_package.example.json \
  --apply
```

Dummy/sentetik kaynakla rehearsal yaparken:

```bash
python3.11 scripts/build_pilot_dataset_package.py \
  --config configs/pilot_package.example.json \
  --allow-dummy \
  --dry-run
```

Package report varsayilan olarak `reports/dataset/pilot_package_report.json` yoluna yazilir. Report goruntu, video, base64, frame veya model dosyasi icermez; sadece status, step, count ve privacy metadata tasir.

`PACKAGE_READY`, yalnizca dataset hazirlik kapilarinin gectigi anlamina gelir. Model egitimi hala yapilmamistir.

## Evre 8A – Local Camera Smoke Test

> Bu evrede canlı video yoktur. Gerçek kamera yalnızca configure/start/status/stop ve tek kare `detection/run-once` akışıyla kontrollü test edilir.

```bash
python3.11 scripts/camera_smoke.py --source 0

python3.11 scripts/camera_smoke.py \
  --source 0 \
  --adapter mediapipe

python3.11 scripts/camera_smoke.py \
  --source 0 \
  --adapter fake
```

Default non-strict modda kamera yoksa veya MediaPipe kullanılamıyorsa script controlled PASS verebilir (`camera_not_running`, `adapter_unavailable`, `no_observations`). Strict mod kameranın `running` durumuna geçmesini bekler:

```bash
python3.11 scripts/camera_smoke.py --source 0 --strict
```

Privacy notu: script `/camera/frame`, `/camera/snapshot` veya `/camera/stream` çağırmaz; response içinde raw `frame`, `image`, `video`, `base64`, `snapshot` veya `stream` alanı görürse FAIL verir.

## Evre 8B – Local Camera Loop

> Bu evrede canlı video yoktur. Loop yalnızca metadata-only detection pipeline çalıştırır.

Loop endpointleri:

- `GET /loop/status`
- `POST /loop/configure`
- `POST /loop/start`
- `POST /loop/stop`
- `POST /loop/tick`
- `POST /loop/reset`

Smoke komutu:

```bash
python3.11 scripts/camera_loop_smoke.py \
  --adapter fake \
  --ticks 3
```

Kamera/MediaPipe ile controlled deneme:

```bash
python3.11 scripts/camera_loop_smoke.py \
  --adapter mediapipe \
  --source 0 \
  --ticks 3
```

Dashboard’da loop status, adapter seçimi, interval, start/stop ve tek tick kontrolleri bulunur. Dashboard hâlâ video göstermez ve raw camera endpoint çağırmaz.

## Evre 8C – Local Camera Permission & Live Test Assistant

Kamera `unavailable` durumunu teşhis etmek ve canlı test öncesi local readiness kontrolü yapmak için iki yardımcı araç eklendi.

Local kamera probe:

```bash
python3.11 scripts/local_camera_probe.py --sources 0,1,2
python3.11 scripts/local_camera_probe.py --sources 0,1,2 --strict
```

Live test checklist:

```bash
python3.11 scripts/live_test_checklist.py \
  --base-url http://127.0.0.1:8000 \
  --source 0
```

macOS kamera izni uygulama bazlıdır; Terminal, VS Code, Cursor veya Codex host uygulamasına ayrı izin gerekebilir. Strict mod kamera `running` ve en az bir işlenmiş loop tick bekler. Non-strict modda kamera/MediaPipe unavailable durumları controlled kabul edilebilir.

Detaylar:

- [LOCAL_CAMERA_TROUBLESHOOTING.md](./LOCAL_CAMERA_TROUBLESHOOTING.md)
- [LIVE_TEST_RUNBOOK.md](./LIVE_TEST_RUNBOOK.md)

Bu araçlar görüntü göstermez, frame kaydetmez ve raw camera/loop endpointi oluşturmaz.

## Evre 8D – Camera Source Diagnostics & Hand Detection Debug

OpenCV source indexlerini ve MediaPipe `no_observations` durumunu metadata-only debug etmek için iki araç eklendi.

```bash
python3.11 scripts/camera_source_diagnostics.py --sources 0,1,2,3,4
python3.11 scripts/mediapipe_hand_debug.py --source 0 --samples 20
```

`camera_source_diagnostics.py`, `source=0` gibi indexlerin çözünürlük/fps/read timing değerlerini raporlar ve `continuity_camera_possible` gibi kesin olmayan heuristic bilgi verir. `mediapipe_hand_debug.py`, el detection sample sonuçlarını `MODEL_ASSET_MISSING`, `NO_HAND_DETECTED` veya `HAND_DETECTED` gibi kontrollü durumlarla açıklar.

Bu araçlar görüntü göstermez, frame/screenshot kaydetmez, base64 üretmez ve raw frame/video/stream endpointi eklemez.

Detaylar:

- [CAMERA_SOURCE_DIAGNOSTICS_GUIDE.md](./CAMERA_SOURCE_DIAGNOSTICS_GUIDE.md)
- [HAND_DETECTION_DEBUG_GUIDE.md](./HAND_DETECTION_DEBUG_GUIDE.md)

## Evre 8E – Live Calibration & Zone Alignment

MediaPipe hand point koordinatlarini zone dosyasinin coordinate space'i ile hizalamak icin numeric mapping ve live test zone araclari eklendi.

```bash
python3.11 scripts/zone_alignment_debug.py \
  --x 1343 \
  --y 449 \
  --frame-width 1920 \
  --frame-height 1080 \
  --zone-width 1280 \
  --zone-height 720

python3.11 scripts/create_live_test_zone.py \
  --output app/data/zones.live_test.example.json \
  --width 1920 \
  --height 1080

export RAISETRACK_ZONES_PATH="$PWD/app/data/zones.live_test.example.json"
python3.11 -m uvicorn app.main:app --reload
```

`DetectionPipeline`, observation metadata'sinda `frame_width/frame_height` varsa point'i zone `coordinate_space` boyutuna map eder ve hit-test'i mapped point ile yapar. Bu araclar goruntu gostermez, frame kaydetmez ve raw endpoint eklemez.

Detaylar:

- [ZONE_ALIGNMENT_GUIDE.md](./ZONE_ALIGNMENT_GUIDE.md)

## Evre 8F – Türkçe Dashboard, iPhone Kamera ve Stabil Canlı Demo

Dashboard kullanıcıya görünen metinlerde Türkçeye taşındı. Canlı demo için iPhone / Continuity Camera kullanımı dokümante edildi ve geniş varsayılan `live-test-zone` üretimi güncellendi.

```bash
python3.11 scripts/create_live_test_zone.py \
  --output app/data/zones.live_test.example.json \
  --width 1920 \
  --height 1080

export RAISETRACK_ZONES_PATH="$PWD/app/data/zones.live_test.example.json"
export RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH="$PWD/models/mediapipe/hand_landmarker.task"
python3.11 -m uvicorn app.main:app --reload
```

Dashboard:

```text
http://127.0.0.1:8000/dashboard/
```

Canlı demo akışı: `Kamerayı Başlat` -> `Canlı Döngüyü Başlat` -> eli 2-3 saniye sabit tut -> `Canlı Söz Sırası` panelinde `live-test-zone` durumunu izle -> test sonunda `Canlı Döngüyü Durdur` ve `Kamerayı Durdur`.

`source=0` genellikle varsayılan kameradır; macOS Continuity Camera açıksa iPhone 14 Pro Max arka kamerası olabilir. Panel görüntü göstermez, frame kaydetmez ve yalnızca metadata gösterir.

## Evre 8G – Canlı Demo Başlatıcı ve Operatör Checklist

Canlı demo başlatma adımları `start_live_demo.py` ile tek komutta hazırlanabilir. Script live zone yolunu, MediaPipe model yolunu ve uvicorn komutunu Türkçe çıktıyla doğrular; görüntü göstermez veya kaydetmez.

```bash
python3.11 scripts/start_live_demo.py --create-zone --print-command
python3.11 scripts/start_live_demo.py --create-zone --run-server
```

Sunucu açıkken operatör checklist'i:

```bash
python3.11 scripts/operator_checklist.py \
  --base-url http://127.0.0.1:8000 \
  --source 0
```

Dashboard:

```text
http://127.0.0.1:8000/dashboard/
```

Beklenen checklist sonucu: `OPERATÖR CHECKLIST PASS`. Bu kontrol `/health`, `/dashboard/`, `live-test-zone`, örnek hit-test, kamera/detection/queue durumları ve raw endpoint 404 doğrulamasını yapar.

Detaylar:

- [LIVE_DEMO_OPERATOR_GUIDE.md](./LIVE_DEMO_OPERATOR_GUIDE.md)

## Evre 9A – Güvenli Canlı Önizleme Kapısı

Görüntü önizleme özelliği varsayılan olarak kapalıdır. Mevcut demo metadata-only çalışmaya devam eder; görüntü gösterilmez, kaydedilmez veya API response içinde taşınmaz.

Policy durumunu kontrol etmek için:

```bash
curl http://127.0.0.1:8000/media-preview/status
```

Varsayılan policy:

```text
enabled=false
local_only=true
require_token=true
snapshot_allowed=false
stream_allowed=false
recording_allowed=false
```

`/camera/frame`, `/camera/snapshot`, `/camera/stream`, `/loop/frame`, `/loop/snapshot` ve `/loop/stream` endpointleri hâlâ yoktur. İleride değerlendirilebilecek local-only preview erişimi için token env adı `RAISETRACK_PREVIEW_TOKEN` olarak tanımlıdır; bu evrede preview endpoint'i açılmaz.

Detaylar:

- [MEDIA_PREVIEW_POLICY.md](./MEDIA_PREVIEW_POLICY.md)

## Evre 9A.1 – Preview Threat Model ve Operatör Onayı

> Bu evrede **canlı video açılmaz**. Yalnızca preview güvenlik sözleşmesi, operatör onayı ve audit politikası hazırlanır.

Bu evrede canlı görüntü, snapshot, stream, recording veya base64 response açılmamıştır. Yalnızca policy dokümanları, operatör onayı ve audit sözleşmesi oluşturulmuştur.

### Yeni Belgeler

- 🔍 [PREVIEW_THREAT_MODEL.md](./PREVIEW_THREAT_MODEL.md) — Tehdit modeli, korunacak varlıklar, azaltımlar ve kabul koşulları
- ✅ [PREVIEW_OPERATOR_CONSENT.md](./PREVIEW_OPERATOR_CONSENT.md) — Operatör onayı ve sorumluluk checklist'i
- 📋 [PREVIEW_AUDIT_POLICY.md](./PREVIEW_AUDIT_POLICY.md) — Metadata-only audit sözleşmesi (frame/base64 loglanmaz)
- ⚙️ [configs/media_preview.example.json](./configs/media_preview.example.json) — Güvenli varsayılan config

### Kontrol Komutu

```bash
python3.11 scripts/check_preview_policy.py
```

Beklenen çıktı:

```text
PREVIEW POLICY CHECK PASS
```

### Bu Evredeki Güvenceler

- Canlı video endpoint yok.
- MJPEG stream, snapshot, frame, recording yok.
- Base64 image response yok.
- Yüz tanıma ve kişi kimliği takibi yok.
- Production deploy yok.
- Raw endpoint'ler (`/camera/frame`, `/camera/snapshot`, `/camera/stream`, `/loop/frame`, `/loop/snapshot`, `/loop/stream`) hâlâ 404 döner.

## Evre 9B – Local-only Token Protected Preview Handshake

Gerçek canlı video veya frame endpoint'i açmadan önce güvenli preview erişim handshake (el sıkışma) katmanı kurulmuştur.

- **4-Gate Sequential Policy:** 4 sıralı kapı (Preview Enabled, Local Loopback, Token, Operator Consent) ile erişim doğrulaması.
- **Güvenlik & Sızıntı Koruması:** Token doğrulama işlemi tamamen bellekte yapılır; token değerleri asla loglarda veya response yapılarında dışarı sızdırılmaz.
- **Metadata-only Yanıt:** `/media-preview/handshake` el sıkışma sonucu yalnızca metadata döndürür; görüntü, resim, video veya base64 veri üretmez.

## Evre 9B.1 – Preview Handshake Dashboard Integration

Bu evrede, moderatör panelinde (dashboard) görüntü önizleme handshake yetkisinin ve konfigürasyonunun durumu Türkçe ve operatör dostu şekilde entegre edilmiştir.

### Yapılan Geliştirmeler

1. **Görüntü Önizleme Yetkisi Paneli:** Dashboard'da eski statik metin kutusu geliştirilerek detaylı bir durum paneline dönüştürülmüştür.
   - `/media-preview/status` endpoint'inden canlı policy konfigürasyonu (enabled, local_only, require_token, operator_consent_required) okunarak UI'a yansıtılır.
   - Son Handshake yetki sorgusunun sonucu ve ret nedeni canlı ve Türkçe olarak gösterilir.
2. **Handshake Test Kontrolleri:**
   - **Önizleme Token:** Maskelenmiş güvenli token giriş alanı (`type="password"`).
   - **Operatör Onayı:** `PREVIEW_OPERATOR_CONSENT.md` sözleşmesinin okunduğunu doğrulayan onay kutusu.
   - **Önizleme Yetkisini Test Et Butonu:** Bu buton `/media-preview/handshake` endpoint'ine GET isteği atar; token'ı başlıkta (`X-RaiseTrack-Preview-Token`), onayı ise sorgu parametresi olarak gönderir.
3. **Güvenli Sızıntısız Loglama:** Test sonuçları Event Log paneline yazılırken girilen token değerleri kesinlikle loglanmaz; yalnızca Türkçe hata/başarı sonucu yazdırılır.
4. **Görüntüsüzlük Garantisi:** Bu entegrasyon tamamen metadata düzeyindedir ve tarayıcıya hiçbir canlı video veya görsel veri çekilmez. Raw endpoint'ler (`/camera/snapshot` vb.) hâlâ güvenle `404` dönmektedir.

### Doğrulama ve Testler

Geliştirilen bu entegrasyon hem birim hem de statik arayüz gizlilik testleriyle (`tests/test_dashboard_static.py`) kapsamlı şekilde taranmakta ve korunmaktadır:
```bash
python3.11 -m pytest tests/test_dashboard_static.py -v
```

## Gizlilik İlkeleri

- Yüz tanıma yapılmaz.
- Kişi kimliği tutulmaz.
- Video kaydı alınmaz.
- Ham görüntüler diske yazılmaz.
- Sadece anonim `seat_id` / `zone_id` bazlı event metadata tutulur.

Detaylar için [PRIVACY_PRINCIPLES.md](./PRIVACY_PRINCIPLES.md) dosyasına bakın.

## İlk MVP Hedefi

- Tek kamera akışına hazır modüler servis sınırları.
- JSON tabanlı örnek koltuk/bölge tanımı.
- 1.5 saniyelik el kaldırma doğrulamasına uygun state machine.
- Anonim event metadata saklama katmanı.
- Moderatör paneline temel oluşturacak sade dashboard dosyaları.
- FastAPI health endpoint ve ileride genişletilecek API modülleri.

## Kurulum

Python 3.10 veya üzeri gerekir. Bu makinede Homebrew Python 3.11 bulunduğu için örnek komut `python3.11` kullanır; kendi ortamınızda `python3.10`, `python3.11` veya daha yeni bir sürümü seçebilirsiniz.

```bash
cd raisetrack-ai
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`opencv-python` bağımlılığı Evre 1 kamera servisi içindir.

## Çalıştırma

```bash
uvicorn app.main:app --reload
```

Health kontrolü:

```bash
curl http://127.0.0.1:8000/health
```

Dashboard:

```text
http://127.0.0.1:8000/dashboard/
```

## Test

```bash
pytest
```

## Gizlilik Özeti

- Yüz tanıma yapılmaz.
- Kişi kimliği tutulmaz.
- Ham görüntü diske yazılmaz.
- Video kaydı alınmaz.
- Sadece anonim zone/seat event metadata tutulur.
- Kamera servisi hiçbir frame/fotoğraf/video dosyası yazmaz.

## Evre 1 Kamera Servisi

- Kamera sadece explicit API çağrılarıyla yönetilir: `configure`, `start`, `stop`.
- Uygulama açılışında kamera otomatik başlatılmaz.
- Kamera açılamazsa uygulama çökmez; güvenli status döner.
- RTSP kaynakları configure edilebilir, fakat Evre 1 güvenlik modu nedeniyle `start` çağrısında `unavailable` döndürülür.
- `read_frame()` yalnızca bellek içi kullanım içindir ve API ile dışarı verilmez.

## Evre 2 Zone / Polygon Sistemi

- Zone dosyası Evre 2 formatında yüklenir: `venue_id`, `venue_name`, `camera_id`, `coordinate_space`, `zones`.
- Polygon hit-test ray-casting ile yapılır.
- Kenar veya köşe üzerindeki noktalar zone içinde kabul edilir.
- Çoklu eşleşmede deterministik öncelik uygulanır: `seat > row > block > aisle > ignore`.
- Varsayılan hit-test davranışında `ignore` zone'lar hariç tutulur.

`zones.example.json` örnek formatı:

```json
{
  "venue_id": "demo-room-001",
  "venue_name": "Demo Room",
  "camera_id": "cam-001",
  "coordinate_space": { "type": "image_pixel", "width": 1280, "height": 720 },
  "zones": [
    {
      "zone_id": "seat-a1",
      "label": "A1",
      "type": "seat",
      "polygon": [[100, 100], [220, 100], [220, 220], [100, 220]],
      "metadata": { "row": "A", "seat_number": 1 }
    }
  ]
}
```

## Evre 3 Event State Machine

- Zone bazlı observation akışı temporal state machine ile yönetilir.
- `hand_raised=true` kesintisiz olarak en az `1.5s` sürerse `ACTIVE_REQUEST` oluşur.
- `ACTIVE_REQUEST` oluştuğunda `raise_count` yalnızca bir kez artar.
- `hand_raised=false` ile aktif istek `COOLDOWN` akışına girer.
- Cooldown süresi dolmadan gelen yeni `true` observation’lar sayılmaz.
- `ASSIGNED` ve `SERVED` geçişleri moderatör endpointleri ile yönetilir.
- `/events/reset` sadece development amaçlıdır.
- Bu evrede hâlâ kamera frame analizi veya AI el algılama yoktur.

## Evre 4 Mock Detection ile Uçtan Uca Test

- Gerçek kamera veya AI algılama olmadan metadata-only observation akışı test edilir.
- `POST /events/mock-detection` iki modu destekler:
  - `zone_id` tabanlı mock
  - `x/y` nokta tabanlı mock (zone hit-test sonrası)
- Zone bulunamazsa observation state machine’e yazılmaz, kontrollü `accepted=false` sonucu döner.
- `ignore` zone alanları event üretmez.
- `POST /events/mock-sequence` development/test amaçlıdır ve zamana yayılmış observation dizilerini tek çağrıda işler.
- WebSocket payload formatı metadata-only `event_update` olarak yayınlanır; frame/image/video/base64 içermez.

## Evre 5A Detection Adapter Interface

- Detection adapter arayüzü eklendi: farklı algılama modülleri ortak observation sözleşmesiyle entegre edilebilir.
- Bu evrede MediaPipe/YOLO entegrasyonu, model inference ve frame analizi yoktur.
- Adapter katmanı sadece metadata-only observation üretir.
- API response’larında frame/image/video/base64 dönülmez.
- `GET /detection/status` interface durumunu döner.
- `POST /detection/fake-run` development-only endpointidir; fake adapter ile observation üretimini doğrular.

## Evre 5B MediaPipe İlk El Algılama

- `MediaPipeHandAdapter` eklendi ve detection adapter sözleşmesine bağlandı.
- İlk sürüm yalnızca metadata-only **point observation** üretir (`mode=point`, `zone_id=None`).
- Basit MVP heuristic: el merkezi frame üst yarısındaysa `hand_raised=true`, alt yarıdaysa `false`.
- Zone eşleme adapter içinde yapılmaz; sistemin zone hit-test/event akışı tarafından yapılır.
- MediaPipe 0.10.30+ ortamlarında eski `mp.solutions` API bulunmayabilir. Adapter önce legacy `solutions` yolunu, yoksa MediaPipe Tasks `HandLandmarker` yolunu dener.
- Tasks API için model asset gerekiyorsa yol `RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH` env var ile verilir. Model asset dosyaları repo'ya commit edilmez.
- API üzerinden frame upload/stream bu evrede yoktur.
- Adapter hiçbir frame/image/video/base64 döndürmez ve hiçbir görüntüyü diske yazmaz.

## Evre 5C Tek Kare Detection Pipeline

- Kamera servisinden tek kare yalnızca bellek içinde okunur.
- Seçilen adapter (`fake` veya `mediapipe`) observation üretir.
- Observation → zone doğrulama/hit-test → event state machine → queue akışı tek çağrıda çalışır.
- Endpoint: `POST /detection/run-once` (development/MVP test amacıyla).
- Kamera running değilse veya frame alınamazsa kontrollü metadata-only sonuç döner.
- Frame döndürülmez, kaydedilmez, loglanmaz.
- Sürekli background inference loop bu evrede yoktur.

## Evre 5D Local Demo Smoke Script

Gerçek kamera, MediaPipe veya YOLO gerektirmeden uçtan uca temel API akışını
terminalden doğrular.

### Sunucuyu başlat

```bash
cd raisetrack-ai
source .venv/bin/activate
uvicorn app.main:app --reload
```

### Ayrı terminalde smoke scriptini çalıştır

```bash
python3.11 scripts/demo_smoke.py
# veya:
python3.11 scripts/demo_smoke.py --base-url http://127.0.0.1:8000
```

### Ne doğrular?

| Adım | Endpoint |
|------|----------|
| 1. Sunucu sağlık kontrolü | `GET /health` |
| 2. Zone listesi ve `seat-a1` varlığı | `GET /zones` |
| 3. State sıfırlama | `POST /events/reset` |
| 4. 1.6 s aralıklı mock sequence | `POST /events/mock-sequence` |
| 5. ACTIVE_REQUEST doğrulama | `GET /events/active` |
| 6. Queue sayısı == 1 | `GET /queue` |
| 7. seat-a1 atama | `POST /events/seat-a1/assign` |
| 8. Queue erişilebilirliği | `GET /queue` |
| 9. seat-a1 teslim | `POST /events/seat-a1/served` |
| 10. Özet | `GET /events/summary` |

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

Çıkış kodu `0` → PASS, `1` → FAIL.

> **Not:** Bu script gerçek kamera, MediaPipe, YOLO, frame/görüntü/video
> gerektirmez. Yalnızca standart Python kütüphanesi (`urllib`) kullanır.

---

## Evre 6 Dashboard – Moderatör Paneli

Metadata-only backend üzerinde çalışan canlı moderatör arayüzü.

### Adres

```
http://127.0.0.1:8000/dashboard/
```

### Özellikler

- **Sistem Durumu Bar**: API sağlık, kamera durumu, detection modu, zone sayısı, sıra sayısı.
- **Zone Haritası**: Tüm zone'lar state'e göre renk kodlu grid. ACTIVE_REQUEST nabız animasyonu ile belirgin.
- **Canlı Sıra Paneli**: Queue item'ları priority_rank, zone_id, state, raise_count, süre ve güven skoru ile gösterir.
- **Assign / Served Butonları**: Queue panelinden direkt işlem yapılır.
- **Mock Demo Butonu**: `seat-a1` için 1.6 saniyelik deterministik el kaldırma dizisi çalıştırır.
- **State Reset**: Tüm state machine IDLE'a sıfırlanır (development).
- **Event Log**: Son işlemler zaman damgasıyla okunur log listesi.
- **WebSocket**: `/ws/events` üzerinden gerçek zamanlı event_update yayını dinlenir.
- **Polling Fallback**: WebSocket yoksa 2 saniyede bir `/queue` + `/events/summary` otomatik çekilir.

### Canlı video yoktur

Dashboard yalnızca **metadata-only** çalışır:
- Kamera görüntüsü göstermez.
- Frame / snapshot / stream tüketmez.
- Base64 / image / video render etmez.
- `/camera/frame`, `/camera/snapshot`, `/camera/stream` endpoint'leri mevcut değildir.
- Privacy ilkeleri tamamen korunur.

### Sunucuyu başlat

```bash
cd raisetrack-ai
source .venv/bin/activate
uvicorn app.main:app --reload
```

Tarayıcıda aç: `http://127.0.0.1:8000/dashboard/`

---

## Bu Sürümde Bilinçli Olarak Yapılmayanlar

- YOLO yok.
- ByteTrack yok.
- Production homografi rollout yok (varsayılan kapalı, kontrollü metadata hesaplama dışında).
- Çoklu kamera yok.
- Video kaydı yok.
- Yüz tanıma yok.
- Canlı kamera dashboard yok.
- Raw frame/stream endpointleri yok.
- Kamera frame analizi yok.
- AI algılama yok.
- Canlı video yok.
- YOLO/ByteTrack tabanlı detection pipeline yok.

## Hazır Endpointler

- `GET /health`: servis durumu ve gizlilik modu.
- `GET /camera/status`: kamera servisinin durumunu döner.
- `POST /camera/configure`: kamera kaynağını ayarlar, başlatmaz.
- `POST /camera/start`: kamerayı güvenli şekilde başlatmayı dener.
- `POST /camera/stop`: kamerayı güvenli şekilde durdurur.
- `GET /zones?include_ignore=true|false`: zone listesini wrapper response ile döner.
- `GET /zones/{zone_id}`: tek zone detayını döner.
- `POST /zones/hit-test`: bir piksel noktasının zone eşleşmesini döner.
- `POST /zones/reload`: zone JSON dosyasını yeniden yükler.
- `GET /detection/status`: detection adapter arayüz durumunu döner.
- `POST /detection/fake-run`: development-only fake adapter observation üretimi.
- `POST /detection/run-once`: tek kare memory-only detection pipeline çalıştırır.
- `GET /events`: kaydedilmiş anonim event metadata listesi.
- `GET /events/active`: `ACTIVE_REQUEST` ve `ASSIGNED` zone özetlerini wrapper response ile döner.
- `GET /events/summary`: tüm zone snapshot listesini wrapper response ile döner.
- `GET /queue`: state machine snapshotlarından üretilen canlı queue (`items`, `count`, `counts`).
- `POST /events/observations`: tek observation işler ve güncel state snapshot döner.
- `POST /events/mock-detection`: zone_id veya point tabanlı mock observation işler, queue özeti ile wrapper response döner.
- `POST /events/mock-sequence`: development-only mock observation dizisi çalıştırır.
- `POST /events/{zone_id}/assign`: aktif isteği `ASSIGNED` durumuna geçirir.
- `POST /events/{zone_id}/served`: aktif/atanmış isteği `SERVED` akışına geçirir.
- `POST /events/reset`: development-only state reset endpointi.
- `WS /ws/events`: `type=event_update`, `source`, `event`, `queue` alanlarıyla metadata-only yayın yapar.

Bu evrede özellikle olmayan endpointler:
- `/camera/frame`
- `/camera/snapshot`
- `/camera/stream`

Örnek gözlem:

```bash
curl -X POST http://127.0.0.1:8000/events/observations \
  -H "Content-Type: application/json" \
  -d '{"zone_id":"seat-a1","hand_raised":true}'
```

Testler health/config/zone/event-state-machine iskeletini ve kamera servisinin Evre 1 güvenli davranışını doğrular.

## Konfigürasyon

Varsayılan ayarlar [app/config.py](./app/config.py) içindedir. İsteğe bağlı olarak ortam değişkenleri kullanılabilir:

- `RAISETRACK_CONFIG_PATH`: JSON config dosyası yolu.
- `RAISETRACK_ZONES_PATH`: zone JSON dosyası yolu.
- `RAISETRACK_DB_PATH`: SQLite veritabanı yolu.
- `RAISETRACK_CALIBRATION_PATH`: calibration JSON dosyası yolu (opsiyonel).
- `RAISETRACK_HOMOGRAPHY_ENABLED`: homography mapping özelliğini açar/kapatır (default `false`).
- `RAISETRACK_HOMOGRAPHY_MAX_REPROJECTION_ERROR`: homography ready eşiği (default `25.0`).
- `RAISETRACK_CAMERA_SOURCE`: webcam index değeri (`0`) veya RTSP/URL string.
- `RAISETRACK_CONFIRMATION_SECONDS`: el kaldırma doğrulama süresi.
- `RAISETRACK_COOLDOWN_SECONDS`: aktif event kapandıktan sonraki kısa bekleme süresi.

Bu aşamada JSON config desteklenir. YAML desteği için ileride `PyYAML` eklenebilir.

---

## Evre 9D – Dashboard Local Preview Viewer with Safe Session Ticket

Dashboard içinde canlı önizleme, token URL'ye yazılmadan session ticket mekanizmasıyla gösterilir.

### Ortam Değişkenleri

```bash
export RAISETRACK_MEDIA_PREVIEW_ENABLED=true
export RAISETRACK_MEDIA_PREVIEW_ALLOW_STREAM=true
export RAISETRACK_PREVIEW_TOKEN="dev-local-preview-token"
```

### Dashboard Erişimi

```
http://127.0.0.1:8000/dashboard/
```

### Önizleme Akışı

1. Dashboard'da "Görüntü Önizleme Yetkisi" bölümüne git
2. Token gir (maskeli input)
3. Operatör onayı checkbox'ını işaretle
4. "Önizleme Oturumu Oluştur" butonuna tıkla
5. Session başarıyla oluşturulunca "Önizlemeyi Başlat" butonu aktif olur
6. "Önizlemeyi Durdur" ile önizleme ve session temizlenir

### API Özeti (Evre 9D)

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `/media-preview/status` | GET | Preview policy metadata |
| `/media-preview/handshake` | GET | Erişim kapısı testi (metadata-only) |
| `/media-preview/session` | POST | Kısa ömürlü session ticket oluştur |
| `/media-preview/mjpeg` | GET | MJPEG stream (Path A: header token, Path B: session_id) |

### Güvenlik Notları

- Token asla URL query parametresine yazılmaz.
- Session ticket (session_id) kısa ömürlüdür (120s) ve memory-only'dir.
- Session, oluşturulduğu IP'ye bağlıdır.
- Recording, snapshot, base64 yoktur.
- Raw legacy endpoint'ler (`/camera/frame` vb.) hâlâ 404 döner.

---

## Evre 9E – Preview Session Lifecycle, Refresh, Revoke & Audit Metadata

Bu evrede, moderatör panelinde (dashboard) görüntü önizleme oturum yönetimi (session lifecycle) ve dairesel denetim günlüğü (audit logs) özellikleri entegre edilmiştir.

### Yaşam Döngüsü Özellikleri (Lifecycle)

- **Oturumu Yenile (Refresh):** Önizleme oturumu sona ermeden önce `POST /media-preview/session/refresh` ile oturum süresi (TTL) yeniden tam değere (120s) uzatılabilir. Tekrar token girmeye gerek yoktur.
- **Oturumu İptal Et (Revoke):** `POST /media-preview/session/revoke` ile aktif oturum sunucu belleğinden anında silinerek geçersiz kılınır.
- **Geri Sayım (Countdown):** Dashboard üzerinde kalan süre saniye bazında `⏱` canlı olarak gösterilir ve süre `0s` değerine düştüğünde önizleme otomatik durdurularak güvenlik sağlanır.

### Denetim Günlüğü (Audit Logs)

- **Circular Buffer:** Bellek içi (memory-only) dairesel arabellek yapısında maksimum 200 adet son olay günlüğü tutulur. Asla diske yazılmaz.
- **Maskeleme Güvencesi:** Loglarda `session_id` ilk 8 karakter + "…" formatında maskelenir. İstemci IP adresi ise tam olarak kaydedilmez, sadece `'local'` veya `'non-local'` şeklinde normalize edilir.
- **Sıfır Görüntü & Sıfır Token Saklama:** Loglarda frame, resim, video, base64 veya gerçek token değerleri kesinlikle yer almaz.

### API Özeti (Evre 9E Eklentileri)

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `/media-preview/session/refresh` | POST | Aktif oturumu uzat (session_id referanslı, tokensız) |
| `/media-preview/session/revoke` | POST | Aktif oturumu anında sonlandır ve sil |
| `/media-preview/session/status` | GET | Oturumun geçerliliğini ve kalan süresini (TTL) sorgula |
| `/media-preview/audit/recent` | GET | Maskelenmiş denetim loglarını listele (maks limit=100) |

---

## Evre 10A – Calibration & Homography Preparation Layer

Bu evrede gerçek salon/sınıf/toplantı alanı için kalibrasyon metadata katmanı eklendi. Amaç, kamera üzerindeki referans noktalarını zone/sahne koordinat sistemine hazırlamaktır.

### Bu Evrede Eklenenler

- `CalibrationService` (yükleme, validasyon, özet, identity placeholder mapping)
- Calibration metadata API:
  - `GET /calibration/status`
  - `GET /calibration/points`
  - `POST /calibration/map-point`
- Calibration örnek config:
  - [configs/calibration.example.json](./configs/calibration.example.json)
- Scriptler:
  - `python3.11 scripts/validate_calibration.py --path configs/calibration.example.json`
  - `python3.11 scripts/calibration_debug.py --path configs/calibration.example.json --x 1343 --y 449`
- Dashboard'da metadata-only **Kalibrasyon Durumu** kutusu

### Metadata-only Davranış

- `map-point` homography kapalıysa `identity_placeholder`, hazırsa `homography` yöntemiyle çalışır.
- `homography_enabled` varsayılan olarak `false` gelir; env/config ile kontrollü açılır.
- Görüntü/frame/video/base64 response yoktur.

### Bilinçli Ertelemeler (Evre Dışı)

- Production homografi hesaplama/uygulama
- Çoklu kamera
- ByteTrack
- YOLO inference/train
- Yüz tanıma veya kişi kimliği

---

## Evre 10B/10C – Homography Matrix Computation & Mapping API

Kalibrasyon noktalarından 3x3 homografi matrisi hesaplama ve metadata-only mapping akışı eklendi.

### Komutlar

```bash
python3.11 scripts/compute_homography.py --path configs/calibration.homography.example.json

python3.11 scripts/homography_debug.py \
  --path configs/calibration.homography.example.json \
  --x 1343 \
  --y 449

RAISETRACK_HOMOGRAPHY_ENABLED=true \
RAISETRACK_CALIBRATION_PATH=\"$PWD/configs/calibration.homography.example.json\" \
python3.11 -m uvicorn app.main:app --reload
```

### API

- `GET /calibration/homography`
- `POST /calibration/map-point`
- `GET /calibration/status` (homography readiness alanlarıyla)

### Notlar

- `matrix` çıktısı numeric calibration metadata’dır; görüntü değildir.
- Homografi yalnızca anonim point/zone eşleme içindir.
- Overlay, kişi takibi, yüz tanıma, YOLO/ByteTrack veya çoklu kamera bu evrede yoktur.

---

## Evre 10D/10E – Homography-Aware Detection Pipeline & Live Validation

Bu evrede point observation akışı detection pipeline içinde homography-aware hale getirildi:

`adapter point -> scale mapping -> homography mapping (enabled+ready ise) -> zone hit-test -> event/queue`

### Pipeline Davranışı

- Homography kapalıysa veya hazır değilse mevcut `identity/scale` davranışı korunur.
- Homography hazırsa `mapping_method=homography` metadata'sı üretilir.
- Zone coordinate space ile calibration target space uyuşmazsa `coordinate_space_mismatch=true` ile kontrollü fallback uygulanır.
- Tüm yanıtlar metadata-only kalır; frame/image/video/base64 yoktur.

### Yeni Mapping Metadata Alanları

- `original_x`, `original_y`
- `scale_mapped_x`, `scale_mapped_y`
- `homography_mapped_x`, `homography_mapped_y`
- `mapped_x`, `mapped_y`
- `mapping_method`
- `homography_enabled`, `homography_ready`
- `coordinate_space_mismatch`
- `coordinate_mapped`
- `target_width`, `target_height`

### Yeni Scriptler

```bash
python3.11 scripts/live_homography_probe.py \
  --calibration configs/calibration.homography.example.json \
  --zones app/data/zones.live_test.example.json \
  --x 1343 \
  --y 449 \
  --enable-homography

RAISETRACK_HOMOGRAPHY_ENABLED=true \
RAISETRACK_CALIBRATION_PATH="$PWD/configs/calibration.homography.example.json" \
python3.11 scripts/homography_pipeline_smoke.py \
  --base-url http://127.0.0.1:8000 \
  --x 1343 \
  --y 449
```

### Bu Evrede Yine Yok

- Yüz tanıma
- Kişi kimliği / re-id
- ByteTrack
- YOLO inference/train
- Çoklu kamera
- Snapshot/raw frame/base64 endpointleri
- Dashboard overlay / interactive picker

---

## Evre 11A/11B/11C – Final Demo Stabilization & Report Export

Bu evrede yeni model/inference ozelligi eklenmez; odak demo kararliligi, operator deneyimi ve final teslimat raporlaridir.

### Eklenenler

- `DemoReportService` ile metadata-only final rapor uretimi
- Demo API endpointleri:
  - `GET /demo/status`
  - `GET /demo/report`
  - `GET /demo/report/markdown`
- Dashboard `Demo Durumu` ve `Demo Raporu` bolumleri
- Final scriptler:
  - `scripts/final_demo_checklist.py`
  - `scripts/export_demo_report.py`
  - `scripts/final_project_audit.py`

### Komutlar

```bash
python3.11 scripts/final_demo_checklist.py --base-url http://127.0.0.1:8000

python3.11 scripts/export_demo_report.py \
  --base-url http://127.0.0.1:8000 \
  --format markdown \
  --output reports/demo/demo_report.md

python3.11 scripts/final_project_audit.py
```

### Privacy Notu

- Demo raporu yalnizca anonim metadata icerir.
- frame/image/video/base64 donmez.
- tam session id veya tam IP rapora girmez.
- Raw legacy endpointler 404 politikasini korur.

## Evre 13A – Web Preview Overlay & Hand Bounding Box

Dashboard local-only MJPEG preview uzerine tarayici tarafinda canvas overlay eklendi. El algilandiginda kullanici canli goruntu uzerinde el kutusunu, merkez noktasini, zone polygonunu, guven skorunu ve mapping method bilgisini gorebilir.

### Teknik Davranis

- MediaPipe hand landmark noktalarindan numeric `bbox` metadata uretilir.
- `DetectionPipeline` her point observation icin guvenli `overlay` metadata alani dondurur.
- Overlay cizimi frontend canvas ile yapilir; backend annotated goruntu veya yeni video stream uretmez.
- `bbox`, `center`, `mapped_center`, `zone_id`, `zone_hit`, `hand_raised`, `confidence` ve `mapping_method` alanlari numeric/anonim metadata olarak kalir.
- Dashboard overlay verisini `/loop/status` icindeki `last_results` uzerinden okur; yeni raw frame endpointi eklenmez.

### Gizlilik Sinirlari

- Canvas sadece transient cizim katmanidir.
- Canvas `toDataURL` veya `getImageData` kullanmaz.
- Screenshot/export/snapshot/base64 response yoktur.
- Goruntu kaydi yoktur; backend frame kaydetmez.
- Token URL query'ye yazilmaz; preview halen kisa omurlu session ticket ile calisir.
- Yuz tanima, kisi kimligi, re-id, ByteTrack, YOLO inference/train ve coklu kamera bu evrede yoktur.

## Evre 13B/13C – Guided Calibration UI & Zone Editor Preview

Dashboard canli preview uzerinde frontend-only hizalama overlay'i ve `Canli Hizalama Paneli` eklendi. Amac operatorun zone polygonlarini, el merkezi -> mapped center farkini ve homografi durumunu goruntu kaydetmeden hizlica dogrulamasidir.

### Eklenenler

- Overlay toggle kontrolleri:
  - El kutusu goster
  - Merkez noktasi goster
  - Zone alanlarini goster
  - Zone label goster
  - Mapping cizgisini goster
  - Debug metadatasini goster
- Aktif zone daha belirgin cizilir; ignore zone farkli stil alir.
- Zone label canvas uzerinde gorunur; hit varsa `Esleşti`, disindaysa `Zone disinda` bilgisi gosterilir.
- Original center ile mapped center farkliysa frontend canvas uzerinde `original -> mapped` cizgisi cizilir.
- `Hizalama metadatasini kopyala` yalnizca numeric/anonim JSON alanlarini clipboard'a yazar.

### Metadata Copy Siniri

Kopyalanan hizalama metadata'si sadece su alanlari icerir: `original_x/y`, `mapped_x/y`, `zone_id`, `mapping_method`, `homography_ready`, `coordinate_space_mismatch`, `confidence`.

Goruntu kaydedilmez, canvas export edilmez, screenshot alinmaz, clipboard'a token/session/full IP/frame/base64/video yazilmaz. Backend annotated stream, raw frame endpoint, production zone editor, drag-drop editor ve auto-calibration bu evrede yoktur.

## v1.0.0-rc1 Release Candidate

Evre 12A/12B/12C ile proje sunum ve teslimata hazir release candidate seviyesine alinmistir.

### Release Candidate Komutlari

```bash
python3.11 scripts/build_release_candidate.py --output release/raisetrack-ai-v1.0.0-rc1
python3.11 scripts/check_release_candidate.py --path release/raisetrack-ai-v1.0.0-rc1
python3.11 scripts/export_presentation_package.py --output release/presentation_package
```

### Release Candidate Icerigi

- `VERSION`: `v1.0.0-rc1`
- `RELEASE_MANIFEST.json`: final MVP release contract
- Final dokuman seti: demo, mimari, test komutlari, limitations
- Sunum paketi export scripti

### Privacy Notu

Bu release candidate metadata-only cizgisini korur. Yuz tanima yok, kisi kimligi yok, snapshot/raw frame endpoint yok, recording yoktur.

## Evre 13D – Overlay Demo Stabilization & UX Polish

Canlı demo rehearsals (provaları) ve jüri sunumu sırasında tarayıcı üzerindeki overlay katmanını daha kararlı, operatör dostu ve yüksek okunabilirliğe ulaştıran **frontend-only** iyileştirmeler yapılmıştır:

### Geliştirmeler & Çözümler

- **Canvas Ölçekleme & HiDPI/Retina Kararlılığı:**
  - Resim yüklenmeden çizim yapılması engellenmiştir.
  - Pencere yeniden boyutlandırıldığında (`resize`), canvas alanının `window.devicePixelRatio` ile uyumlu şekilde ölçeklenmesi ve pixel-perfect hizalanması sağlanmıştır.
- **Demo Kontrolleri (Frontend-only):**
  - **Overlay'i Temizle:** Sunum sırasında overlay canvas'ını anlık gizleme seçeneği.
  - **Son Veriyi Sabitle:** Gelen WebSocket/loop verilerini dondurarak (freeze) son algılanan el kutusu ve merkezini ekranda sabitleme yeteneği.
  - **Zone Dışı Uyarısını Göster:** Kamerada zone eşleşmesi olmasa bile zone dışı durum simülasyonunu frontend üzerinden tetikleme imkanı.
  - **Debug Görünümü Genişlet/Daralt:** Alignment debug metadata pre alanını compact whitelisted JSON veya expanded loop state formatına getirme.
- **Hassas Bilgi Taşma ve Bounding Box Geliştirmeleri:**
  - El zone dışındayken bounding box **sarı/turuncu** çizilerek operatöre görsel geribildirim sağlanır.
  - Canvas label kutuları ekran sınırlarına göre ötelenerek taşma engellenir; el ekranın en tepesindeyse etiket bbox'ın altına kaydırılır.
  - Çok uzun zone ID değerleri `slice(0, 15) + "..."` ile kısaltılır.
  - Son başarılı gözlemden 3 saniye geçince **"⚠️ Veri eski / Bağlantı zaman aşımı"** uyarısı verilerek stale data durumu yönetilir.
- **Log Spam Azaltma (Deduplication):**
  - Art arda gelen aynı `no_observations` güncellemelerinin işlem günlüğünü spam'lemesi engellenmiştir.
- **Güvenli Metadata Kopyalama:**
  - Clipboard kopyalama işlemine whitelist filtresi uygulanarak `token`, `session_id`, `ip_address` gibi kritik verilerin sızması önlenmiştir.

---

## Evre 14A/14B – Dashboard Auth & Demo Access Hardening

Bu evrede, dashboard'un (moderatör panelinin) ve hassas kontrol endpoint'lerinin yerel/demo erişim güvenliğini artırmak amacıyla, hafif, güvenli ve **varsayılan olarak kapalı** (disabled by default) bir token tabanlı yetkilendirme mekanizması eklenmiştir.

### Teknik Ayrıntılar & Özellikler

- **Varsayılan Olarak Kapalı (Disabled by Default):**
  - Mevcut entegrasyon testlerinin ve demo kullanım senaryolarının kesintiye uğramaması için koruma varsayılan olarak kapalı gelir.
  - `RAISETRACK_DASHBOARD_AUTH_ENABLED=true` ile aktif hale getirilir.
- **Güvenli Token Karşılaştırma & Fail-Closed:**
  - Token doğrulama işlemi timing side-channel saldırılarını engellemek için constant-time comparison (`secrets.compare_digest`) ile yapılır.
  - Auth aktif olmasına rağmen ortam şifresi tanımlanmamışsa sistem **fail-closed** davranarak tüm istekleri reddeder.
- **Sadece Yerel Erişim (Local-only):**
  - `RAISETRACK_DASHBOARD_AUTH_LOCAL_ONLY` ile aktif edilen koruma, istek atan istemcilerin yalnızca local/loopback (`127.0.0.1`, `localhost`, `::1`, `testclient`) aralığından gelmesini garanti altına alır.
- **Header Tabanlı Güvenli İletişim:**
  - Dashboard erişim şifresi asla URL query parametrelerine yazılmaz; strictly HTTP Header (`X-RaiseTrack-Dashboard-Token`) üzerinden taşınır.
- **Arayüz Entegrasyonu (Erişim Durum Paneli):**
  - Moderatör panelinin en üstünde modern glassmorphism "Dashboard Erişim Durumu" paneli yer alır.
  - Auth aktif olduğunda ve yetkilendirme henüz başarısızken demo kontrol butonları (Kamerayı Başlat, Canlı Döngüyü Başlat, Önizleme Oturumu Oluştur vb.) kısıtlanır/devre dışı bırakılır.
  - Doğrulama işlemi tarayıcı işlem günlüğüne şifre değeri sızdırılmadan anında yansıtılır.
- **Yetkilendirme Durum ve Doğrulama API'leri:**
  - `GET /auth/dashboard/status` -> Erişim parametrelerini ve gizlilik modunu döner.
  - `POST /auth/dashboard/verify` -> Gönderilen token'ı doğrular.

### Güvenlik & Gizlilik Sınırları

- **Hesap / DB Login Yok:** Kullanıcı tabanlı veritabanı logins veya session saklama mekanizması yer almaz.
- **Log ve Yanıt Sızıntısı Yok:** API yanıtlarında, event loglarında veya tarayıcı konsolunda şifre verileri asla loglanmaz.
- **Raw Endpoint Koruması:** Raw endpoint'ler (`/camera/frame` vb.) 404 politikasını korur.

### Komutlar & Doğrulama

```bash
# Doğrulama aracını çalıştırma
python3.11 scripts/check_dashboard_auth.py

# Sunucuyu auth aktif olarak başlatma
RAISETRACK_DASHBOARD_AUTH_ENABLED=true RAISETRACK_DASHBOARD_TOKEN="demo-mod-sifre" uvicorn app.main:app --reload
```

---

## Evre 14C/14D – Control Endpoint Protection & Operator Roles Lite

Bu evrede, dashboard auth altyapısını kritik demo/moderatör kontrol endpointleri (Kamera, Loop, Event ve Preview Session yönetimi) için isteğe bağlı koruma katmanına dönüştürdük ve konfigürasyon tabanlı operatör rol kontrollerini (Operator Roles Lite) ekledik.

### Teknik Ayrıntılar & Özellikler

- **Kontrol Endpoint Koruması:**
  - `RAISETRACK_DASHBOARD_AUTH_PROTECT_CONTROL_ENDPOINTS=true` ile aktif hale getirilir.
  - Aktif olduğunda, tüm kritik durum değiştiren POST endpointleri (`/camera/start`, `/loop/start`, `/events/reset`, `/media-preview/session` vb.) token doğrulamasına tabi tutulur.
  - Eksik veya hatalı token durumunda metadata-only `401 Unauthorized` hata detayları döner.
- **Hafif Operatör Rol Doğrulaması (Operator Roles Lite):**
  - `RAISETRACK_DASHBOARD_AUTH_OPERATOR_ROLE_ENABLED=true` ile aktif hale getirilir.
  - İzin verilen roller `RAISETRACK_DASHBOARD_AUTH_ALLOWED_ROLES` (varsayılan: `operator`) ortam değişkeni üzerinden liste halinde yönetilir.
  - Rol bilgisi HTTP header alanında (`X-RaiseTrack-Dashboard-Role`) taşınır. Eksik veya yetkisiz rol durumlarında metadata-only `403 Forbidden` döner.
- **Arayüz Entegrasyonu & Header Enjeksiyonu:**
  - Dashboard üzerindeki tüm `apiFetch` isteklerine `X-RaiseTrack-Dashboard-Token` ve `X-RaiseTrack-Dashboard-Role: operator` başlıkları otomatik olarak enjekte edilir.
  - Doğrulanmamış durumlarda tarayıcı işlem günlüğüne Türkçe açıklayıcı hata mesajları şifre bilgisi sızdırılmadan basılır: *"Dashboard erişimi doğrulanmadan bu kontrol çalıştırılamaz."*
- **Sızıntısız Yetkilendirme Politikası:**
  - Hata detaylarında asla token/şifre bilgileri veya hassas sistem yolları bulunmaz. Yalnızca whitelist'e uygun (`allowed`, `reason`, `message`) alanları içeren güvenli JSON formatı döner.

### Komutlar & Doğrulama

```bash
# E2E test süitini çalıştırma
python3.11 -m pytest tests/test_control_endpoint_auth.py -v

# Canlı sunucu üzerinde CLI doğrulaması
python3.11 scripts/check_dashboard_auth.py --base-url http://127.0.0.1:8000 --token "demo-mod-sifre" --expect-enabled --expect-control-protection
```

---

## v1.0.0-rc2 Release Candidate Refresh & Final Regression Lock

Evre 15A/15B ile v1.0.0-rc1 release candidate sonrası eklenen Evre 13D ve Evre 14A/14B/14C/14D geliştirmeleri final release paketine yansıtılmış, sürüm v1.0.0-rc2 olarak güncellenmiş ve regresyon doğrulama zinciri tek komutla çalışabilir şekilde kilitlenmiştir.

### Release Candidate Komutları

```bash
# Final regresyon zincirini tek komutla çalıştırma
python3.11 scripts/run_final_regression.py --base-url http://127.0.0.1:8000

# Sürüm paketini rc2 olarak derleme
python3.11 scripts/build_release_candidate.py --output release/raisetrack-ai-v1.0.0-rc2

# Sürüm paketi gizlilik ve manifesto uyumluluğunu doğrulama
python3.11 scripts/check_release_candidate.py --path release/raisetrack-ai-v1.0.0-rc2

# Sunum ve jüri dökümantasyon paketini dışa aktarma
python3.11 scripts/export_presentation_package.py --output release/presentation_package
```

### Release Candidate İçeriği

- `VERSION`: `v1.0.0-rc2`
- `RELEASE_MANIFEST.json`: updated MVP release contract with all new features (`dashboard_auth`, `control_endpoint_protection`, `operator_roles_lite`, vb.)
- Yenilenmiş final doküman seti
- Daire / homografi / hizalama ve kontrol koruma mekanizmalarıyla güçlendirilmiş entegre regresyon motoru.

### Privacy Notu

Bu release candidate metadata-only çizgisini ve sızıntısız yetkilendirme sözleşmesini tam olarak korur. Biyometrik veya yüz tanıma yok, kişi kimliği yok, snapshot/raw frame endpoint yok, görüntü veya ses kaydı kesinlikle bulunmaz.

---

## Evre 16A/16B – Dashboard Light Theme Redesign & Human-Centered Operator UI

Bu evrede, moderatör panelinin (dashboard) kullanıcı deneyimini daha sade, profesyonel ve insan odaklı hale getirmek amacıyla kapsamlı bir arayüz yenilemesi yapılmıştır:

### Tasarım Geliştirmeleri & Arayüz Özellikleri
- **Açık Tema Varsayılan (Default Light Theme):** Dashboard, gözü yormayan modern kırık beyaz arka plan (`#f8fafc`), temiz beyaz kartlar (`#ffffff`) ve yüksek kontrastlı gri/lacivert tipografi ile açılır.
- **Kişiselleştirilebilir Tema Seçici:** Operatör, üst başlık alanında bulunan "Açık Tema / Koyu Tema" butonu aracılığıyla tek tıkla koyu veya açık temaya geçebilir. Tema tercihi `localStorage` üzerinde saklanarak sonraki oturumlar için hatırlanır.
- **Daha Sade ve Doğal Tasarım:** Aşırı gradient'ler, yapay parlak neon çizgiler, abartılı blur cam efektleri ve "AI dashboard" havası veren gereksiz bileşenler kaldırılmış; kurumsal ama sıcak, doğal bir operatör paneli oluşturulmuştur.
- **Gelişmiş Kart Hiyerarşisi & Responsive Düzen:** Butonlar, veri alanları ve durum kartları düzenli bir grid yerleşimiyle gruplanarak operatörün en kritik bilgilere (canlı söz sırası, harita, önizleme yetkisi) anında erişmesi kolaylaştırılmıştır. Mobil ve tablet ekranları için responsive breakpoints optimize edilmiştir.
- **Gizlilik ve Güvenlik Standartları Korundu:** Tasarım yenilemesi sırasında backend API sözleşmeleri, token/session yetki yapıları ve metadata-only gizlilik sınırları tamamen korunmuştur.

---

## Evre 16D – Anti-AI-Look Dashboard Cleanup & Professional Operator UI

Bu evrede, moderatör panelinin (dashboard) görsel dili kurumsal, sade ve insani bir çizgide tamamen sadeleştirilmiştir:
- **Anti-AI-Look Tasarım Temizliği:** "AI dashboard", "cyber", "glassmorphism", "neon" veya "fazla gradient" gibi yapay gösteriş öğeleri, abartılı hover animasyonları ve parıltılar arayüzden bütünüyle temizlenmiştir. Panel artık belediye meclisi, konferans salonu veya okul sunum operatör ekranı gibi son derece ciddi, sade ve güven veren bir operatör paneli hissi sunmaktadır.
- **Açık Tema Öncelikli Sade Değişkenler:** Default olarak açık tema (#f6f7f9 arka plan, beyaz kartlar, ince gri sınırlar ve yüksek kontrastlı koyu tipografi) etkindir. Koyu tema ise gösterişten uzak, sade ve okunaklı koyu gri/lacivert kurumsal operatör gece modu şeklinde çalışır.
- **Gelişmiş Panel Yerleşimi (Layout):** Ekran, sol tarafta Canlı Önizleme, Overlay Kontrolleri ve Canlı Hizalama Paneli; sağ tarafta Canlı Sıra, Demo Kontrolleri ve Güvenlik/Erişim Yetkisi; alt alanda ise Bölge Haritası, Demo Raporu ve İşlem Günlüğü olacak şekilde son derece düzenli bir split-screen grid sistemine kavuşturulmuştur.
- **Emojilerin ve Karmaşık Metinlerin Sadeleştirilmesi:** Gereksiz emoji kullanımı kaldırılmış, tema buton metinleri emojilerden arındırılmıştır. Jargon içeren karmaşık açıklamalar azaltılmış, daha doğrudan ve anlaşılır operatör ifadeleri benimsenmiştir.
- **Teknik ve Güvenlik Standartları:** Değişiklikler yalnızca HTML/CSS katmanında yapılmış olup backend API, preview token handshake, dashboard auth ve gizlilik ilkeleri kesinlikle etkilenmemiştir.
---

## Evre 16E – Dashboard Layout Stabilization & Clean Operator Screen

Bu evrede, moderatör/operatör panelinin (dashboard) görsel düzeni, kart hiyerarşisi ve taşma/wrap sorunları çözülerek tamamen stabil, profesyonel ve sade bir operatör ekranı elde edilmiştir:
- **Yatay Kaydırma ve Taşma Engelleyici Yapı:** Sayfa genişliği ne olursa olsun body üzerinde yatay kaydırma çubuğu (`overflow-x: hidden`) kesinlikle oluşmaz. Çok uzun metinlerin veya log çıktılarının kartları itmesini önlemek amacıyla `min-width: 0`, `overflow-wrap: anywhere` ve `word-break: break-word` kuralları CSS katmanında entegre edilmiştir.
- **Kusursuz 16:9 Aspect Ratio:** Canlı önizleme stage alanı taşmaları önlemek için CSS `aspect-ratio: 16 / 9` kuralı ile sabitlenmiştir. Sahne içindeki görsel ve canvas üst katmanları (`preview-overlay-canvas`) absolute pozisyonlanarak tam üst üste oturması sağlanmıştır.
- **İki Kolonlu Operatör Grid Düzeni:** Ekran hiyerarşisi iki ana kolona bölünmüştür:
  - **Sol Kolon (`.layout-left` - Geniş Alan):** Canlı Önizleme (Primary), Canlı Önizleme Overlay Kontrolleri, Canlı Hizalama (Secondary) ve Kamera Performansı (Secondary) kartlarını barındırır.
  - **Sağ Kolon (`.layout-right` - Dar Sabit Alan):** Canlı Söz Sırası (Primary), Canlı Demo Kontrolleri (Primary), Güvenlik ve Yetki (Secondary), Algılama Modu (Tertiary) ve Saha Pilot Kararı (Tertiary) kartlarını içerir.
  - **Alt Bölüm (`.layout-bottom`):** Bölge Haritası, Demo Raporu ve İşlem Günlüğü gibi tamamlayıcı kartları barındırır.
- **Scroll Limitleri:** `queue-list` için maksimum yükseklik `max-height: 350px`, `event-log` için `max-height: 260px` olarak sınırlandırılmış ve dikey kaydırma çubuğu (`overflow-y: auto`) eklenerek ekranın dikeyde uzayıp gitmesi engellenmiştir.
- **Robust Responsive Breakpoints:** 1200px, 800px ve 560px çözünürlük kırılımları eklenerek ekranın farklı masaüstü, tablet veya mobil cihazlarda düzenli bir şekilde aşağı kırılması sağlanmıştır.
- **Güvenlik ve Gizlilik Standartları:** Layout stabilizasyonu sırasında hiçbir backend API, preview session token, dashboard auth, yüz tanıma veya kimlik tespiti yapılmama sözleşmesi bozulmamış, tüm testlerin 100% yeşil kalması sağlanmıştır.

---

## Evre 17A/17B – Camera FPS & Preview Performance Optimization

Bu evrede, kamera kaynağı, MJPEG önizleme, canlı algılama döngüsü (loop) ve dashboard overlay render zincirinin akıcılığını artırmak üzere kapsamlı performans optimizasyonları ve ölçüm araçları eklenmiştir:
- **Advanced Camera Capture Configuration:** `CameraService` ve POST `/camera/configure` API'si artık isteğe bağlı olarak genişlik (`width`), yükseklik (`height`), hedef FPS (`fps`), tampon bellek boyutu (`buffer_size`) ve video formatı (`fourcc`) parametrelerini kabul edip uygulayabilmektedir.
- **Dynamic Actual Status Exposing:** OpenCV capture ayarlandıktan sonra, gerçekte uygulanan çözünürlük, FPS, buffer ve backend ismi (Örn: `AVFOUNDATION`) `/camera/status` API'si üzerinden dinamik olarak dashboard'a aktarılır.
- **Configurable Preview FPS & Quality Throttle:** Canlı önizleme akış hızı (`RAISETRACK_PREVIEW_MAX_FPS`) ve JPEG sıkıştırma kalitesi (`RAISETRACK_PREVIEW_JPEG_QUALITY`) ortam değişkenleri ile sınırlandırılıp özelleştirilebilir hale getirilmiştir (FPS: 1-60, JPEG: 40-95).
- **Controlled Skip Frame Streamer:** Görüntü akışında olası takılmaları veya kopmaları engellemek adına frame okuma hatalarında yayını kesmek yerine kontrollü atlama ve bekleme mekanizması entegre edilmiştir.
- **Dashboard Kamera Performans Paneli & Kontrolleri:** Dashboard sol barına "Kamera Performansı" bilgi paneli ve gelişmiş çözünürlük/FPS ayarları eklenerek, akıcılık modları (Dengeli / Akıcı Demo / Hızlı Demo) operatörün tek tıkla canlı algılama döngü sıklığını 250-333ms aralığına hızlandırmasına olanak tanır.
- **Kapsamlı Performans Ölçüm Araçları (Scripts):**
  - `camera_performance_probe.py`: OpenCV üzerinden farklı çözünürlük ve FPS ayarlarını test edip ortalama okuma gecikmesi, kare varyansı ve verim ölçerek en uygun çözünürlüğü öneren CLI aracı.
  - `preview_fps_probe.py`: HTTP üzerinden multipart MJPEG yayınına bağlanarak, token şifrelerini sızdırmadan gerçek akış hızını hesaplayan CLI aracı.
- **Absolute Privacy Standard:** Hız ve akıcılık optimizasyonları sırasında kesinlikle görüntü kaydı, screenshot, snapshot endpoints, base64 data transferi veya yüz tanıma/kişi kimliği işlemleri yapılmamaktadır.

---

## Evre 18A – Large Hall Detection Strategy & Multi-Scale Detection Architecture

Bu evrede, büyük tiyatro, konferans salonu ve geniş salonlardaki el algılama sınırlarını çözmek için çok ölçekli algılama stratejisi (Multi-Scale Detection Architecture) tasarlanmış ve sisteme entegre edilmiştir:
- **Teknik Sınırlar Dokümantasyonu:** MediaPipe Hands'in yakın mesafe algılama sınırları (`LARGE_HALL_DETECTION_STRATEGY.md`), çok ölçekli plan (`MULTI_SCALE_DETECTION_PLAN.md`), kamera yerleşim kuralları (`CAMERA_PLACEMENT_GUIDE.md`) ve el/kişi piksel boyutlarına dayalı karar matrisi (`DETECTION_MODE_DECISION_MATRIX.md`) belgeleri oluşturulmuştur.
- **DetectionModeService:** Tamamen sayısal metadata girdilerini (çözünürlük, simüle el piksel boyutu, kişi piksel boyutu, salon türü) işleyerek en uygun algılama modunu, güven oranını ve uyarıları hesaplayan bir kural motoru oluşturulmuştur. Bu servis kesinlikle görüntü işlemez.
- **GET /detection/modes API:** Operatör paneli ve dış entegrasyonlar için mevcut modları, aktif modu, önerilen büyük salon modunu ve gizlilik durumunu anonim metadata olarak dönen yeni bir endpoint eklenmiştir.
- **Dashboard Algılama Modu Kartı:** Dashboard üzerinde flat ve minimalist tasarıma uygun, aktif algılama durumunu ve büyük salon önerilerini gösteren yeni bir kart eklenmiştir. Kartta "Yüz tanıma yok, kişi kimliği takibi yok" güvenceleri yer almaktadır.
- **estimate_detection_scale.py CLI:** CLI parametreleriyle girilen çözünürlük ve el/kişi piksellerine göre anında öneri üreten ve son satırda `ESTIMATE DETECTION SCALE COMPLETE` basan yeni bir script geliştirilmiştir.
- **Güvenlik ve Gizlilik Sınırları:** Tüm yeni mimari ve karar akışı kesinlikle kişi kimliği (re-identification) veya yüz tanıma önermez, görüntü diske kaydedilmez ve base64 olarak iletilmez.

---

## Evre 18B – Field Validation Pack & Hall Pilot Readiness

Bu evrede, SözSıra AI sistemini tiyatro, okul veya konferans salonu gibi gerçek ortamlara kurmadan önce, operatörlerin ve saha ekiplerinin tüm akışları doğrulamasını, piksel boyutlarını puanlamasını ve pilot hazırlığını ölçmesini sağlayan **saha doğrulama paketi** entegre edilmiştir:
- **Saha Kılavuzları ve Şablonları:** Türkçe Saha Doğrulama Rehberi (`FIELD_VALIDATION_GUIDE.md`), Saha Pilot Hazırlık Kontrol Listesi (`HALL_PILOT_READINESS_CHECKLIST.md`), Kamera Mesafe Test Planı (`CAMERA_DISTANCE_TEST_PLAN.md`) ve Kişisel veri içermeyen Test Rapor Şablonu (`VENUE_TEST_REPORT_TEMPLATE.md`) sisteme eklenmiştir.
- **Saha Test Planı CLI (`field_validation_plan.py`):** `configs/field_validation.example.json` konfigürasyonunu parse ederek test adımlarını ve başarı sınırlarını terminalde veya JSON formatında sunan teşhis aracıdır. Son satırında `FIELD VALIDATION PLAN READY` basmaktadır.
- **Saha Hazırlık Skoru CLI (`field_readiness_score.py`):** Operatörün sahada ölçtüğü sayısal metrikleri (piksel yükseklikleri, FPS, zone/queue isabet durumları) değerlendirerek 0-100 arasında saha uygunluk skoru ve seviyeleri (`READY_FOR_MVP_DEMO` vb.) hesaplayan araçtır. Son satırında `FIELD READINESS SCORE COMPLETE` basmaktadır.
- **Güvenlik ve Gizlilik Sınırları:** Saha doğrulama araçları tamamen sayısal metadata üzerinde çalışır, görüntü okumaz veya kaydetmez. Test raporları hiçbir biyometrik, yüz tanıma veya kişi kimliği verisi içermez.

---

## Evre 18C – Field Pilot Report Export & Go/No-Go Decision Pack

Bu evrede, saha doğrulama testlerinin ardından operatörler tarafından toplanan tamamen anonim sayısal metadatanın okunabilir, kurumsal bir pilot raporuna dönüştürülmesi ve Go/No-Go kararının otomatik verilmesi sağlanmıştır:
- **Otomatik Raporlama Yapılandırması (`configs/venue_test_report.example.json`):** Test edilen mekân özelliklerini, çözünürlüğü, ölçülen FPS değerini, gizlilik doğrulamalarını ve her bir test noktasındaki el/kişi piksel ölçümlerini barındıran örnek JSON şablonudur.
- **Karar Politikası (`FIELD_PILOT_DECISION_POLICY.md`):** `READY_FOR_MVP_DEMO`, `PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT` ve `NOT_READY_USE_POSE_OR_YOLO_PLAN` karar seviyelerini ve el boyutu, zone isabeti, FPS ve gizlilik doğrulama engelleri gibi değerlendirme kriterlerini tanımlayan resmi kılavuzdur.
- **Rapor Üretim Kılavuzu (`FIELD_PILOT_REPORT_GUIDE.md`):** Saha ekiplerinin rapor yapılandırmasını nasıl dolduracağını, markdown ve JSON formatlarında nasıl dışa aktarım yapacağını ve güvenlik denetimlerini nasıl gerçekleştireceğini açıklayan rehberdir.
- **Rapor Dışa Aktarıcı (`scripts/export_field_pilot_report.py`):** JSON girdi dosyasındaki sayısal ölçümleri değerlendirerek puanları hesaplar, Go/No-Go karar seviyesini belirler ve Markdown veya JSON formatında çıktı üretir. Gizlilik alanlarının eksik veya `false` olması durumunda çalışmayı durdurur.
- **Rapor Güvenlik Denetleyicisi (`scripts/check_field_pilot_report.py`):** Üretilen rapor üzerinde statik analiz gerçekleştirerek; Go/No-Go kararının mevcudiyetini, gizlilik doğrulamalarını doğrular ve raporda `base64`, `token`, `session_id`, `ip_address`, `image_path` gibi kişisel veya gizlilik riski barındıran yasaklı alanlar bulunursa çalışmayı sonlandırır.

### Rapor Üretimi ve Doğrulama Komutları:

```bash
# Markdown Formatında Rapor Dışa Aktarma
python3.11 scripts/export_field_pilot_report.py --input configs/venue_test_report.example.json --output reports/field/field_pilot_report.md --format markdown

# JSON Formatında Rapor Dışa Aktarma
python3.11 scripts/export_field_pilot_report.py --input configs/venue_test_report.example.json --output reports/field/field_pilot_report.json --format json

# Rapor Güvenlik ve Go/No-Go Denetimi
python3.11 scripts/check_field_pilot_report.py --path reports/field/field_pilot_report.md
```

- **Güvenlik ve Gizlilik Sınırları:** Rapor üretimi ve denetimi tamamen anonim sayısal veriler üzerinden çalışır. Hiçbir görüntü dosyası, frame veya video okuma/yazma işlemi içermez. Gizlilik onayları eksik olduğunda Go/No-Go kararı kesinlikle kilitlenir.

---

## Evre 19A – Field Pilot Dashboard Integration & Final Binder

Bu evrede, saha doğrulama testlerinin "Go/No-Go" kararları ve istatistiksel özetleri moderatör panelinde (dashboard) okunabilir şekilde gösterilmiş ve release/presentation paketleri ile otomatik audite dahil edilmiştir:
- **FieldPilotReportService (`app/services/field_pilot_report_service.py`):** Raporlama dosyalarını güvenli şekilde yükler, sızıntı (forbidden parameter) taraması yapar ve dashboard'a `FieldPilotSummaryResponse` formatında güvenli, sızıntısız metadata sunar. Rapor dosyası bulunmadığında controlled fallback ile sistemin çökmesini engeller.
- **Saha Rapor Rotaları (`app/api/routes_field_pilot.py`):** `/field-pilot/status`, `/field-pilot/report`, `/field-pilot/summary` endpointlerini FastAPI yapısına entegre eder.
- **Saha Pilot Kararı Kartı (`index.html`, `app.js`, `styles.css`):** Dashboard arayüzünün sağ menüsüne flat, minimalist tasarıma sahip yeni bir kart eklenmiştir. Kart üzerinde Go/No-Go Karar Seviyesi, uygunluk skoru, mekân türü, test edilen nokta sayısı, gizlilik, kayıt ve kimlik onay durumları dinamik olarak gösterilmektedir. Ayrıca, operatörlerin raporu yenilemesini ve ham özet JSON'u (base64/token filtrelenmiş olarak) panoda görüntülemesini sağlayan butonlar eklenmiştir.
- **Final Release & Presentation Güncellemesi (`build_release_candidate.py`, `export_presentation_package.py`):** Üretilen paketlere saha kılavuzları, kontrol listeleri ve test raporu dosyaları güvenle dahil edilmiştir.
- **Auditor Genişletmesi (`final_project_audit.py`):** Auditor aracı, saha pilotu dokümanlarının varlığını ve üretilen saha test raporlarının `base64`, `token`, `session_id` gibi forbidden artifact içermediğini otomatik denetleyen adımlarla zenginleştirilmiştir.

### Regresyon ve Denetim Çalıştırma Komutları:

```bash
# Markdown Formatında Rapor Dışa Aktarma
python3.11 scripts/export_field_pilot_report.py --input configs/venue_test_report.example.json --output reports/field/field_pilot_report.md --format markdown

# Rapor Güvenlik ve Go/No-Go Denetimi
python3.11 scripts/check_field_pilot_report.py --path reports/field/field_pilot_report.md

# Tüm Regresyon Zincirinin Tek Komutla Çalıştırılması
python3.11 scripts/run_final_regression.py --base-url http://127.0.0.1:8000
```





