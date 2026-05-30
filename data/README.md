# RaiseTrack AI – Veri Klasörleri

**Evre:** 7B – Dataset Preparation Tooling  
**Gizlilik:** Gerçek kişi görüntüleri bu repo'ya commit edilmez.

---

## Klasör Yapısı

```
data/
├── raw/            Ham ve izinli test görüntüleri / video klipleri
├── annotated/      Etiketlenmiş kaynaklar (araç çıktısı)
├── yolo/           YOLO formatına dönüştürülmüş final dataset
└── samples/        Küçük sentetik / açık lisanslı test dosyaları
```

---

## `data/raw/`

Ham görüntü ve video dosyaları.

**İçerik:**
- Kontrollü ortamda çekilen test klipleri (izin alınmış).
- Açık lisanslı veri kaynaklarından indirilen dosyalar.
- Her dosya için kaynak ve izin bilgisi `data/raw/SOURCES.md` dosyasında tutulur.

**Kurallar:**
- Gerçek kişi görüntüleri Git'e **commit edilmez** (`.gitignore` veya Git LFS).
- İzin belgesi olmayan hiçbir görüntü bu klasöre eklenmez.
- Yüz bulanıklaştırma uygulanmış versiyonlar `raw/blurred/` alt klasörüne.

**Beklenen yapı (Evre 7B sonrası):**
```
data/raw/
├── SOURCES.md
├── session_001/
│   ├── clip_001.mp4
│   └── consent_form_ref.txt
└── blurred/
    └── session_001_blurred/
```

---

## `data/annotated/`

Etiketleme araçlarının (CVAT, Labelimg, Roboflow) ham çıktıları.

**İçerik:**
- Annotation araçlarından export edilen dosyalar (JSON, XML, CSV).
- Henüz YOLO formatına dönüştürülmemiş intermediate formatlar.

**Beklenen yapı (Evre 7B+ ile):**
```
data/annotated/
├── images/         (.jpg / .png — Git'e commit edilmez)
└── labels/         (.txt — YOLO formatı, commit edilebilir)
```

`split_dataset.py` bu klasorden okuyarak `data/yolo/` altına böler:
```bash
python3.11 scripts/split_dataset.py \\
    --source data/annotated \\
    --output data/yolo \\
    --train 0.7 --val 0.2 --test 0.1 \\
    --dry-run
```

**Kurallar:**
- Ham görüntü dosyaları (`images/`) Git'e commit edilmez.
- Sadece `labels/*.txt` dosyaları commit edilebilir.

### Evre 7C Staging Hazırlığı

`prepare_dataset.py`, bu klasörden image-label eşlerini kontrol eder ve isteğe bağlı olarak `data/yolo/_prepared/` altında staging üretir:

```bash
python3.11 scripts/prepare_dataset.py \
  --source data/annotated \
  --output data/yolo \
  --dry-run
```

> Not: Bu araç video'dan frame çıkarmaz; sadece dosya eşleşmesi ve kopyalama hazırlar.

---

## `data/yolo/`

YOLO modeli için hazırlanmış final dataset.

**Yapı:**
```
data/yolo/
├── images/
│   ├── train/      (.jpg / .png)
│   ├── val/
│   └── test/
└── labels/
    ├── train/      (.txt — YOLO formatı)
    ├── val/
    └── test/
```

**Format:**
```
<class_id> <x_center> <y_center> <width> <height>
```

**Sınıf ID'leri:**
```
0: person
1: raised_hand
2: ambiguous
```

**Kurallar:**
- `images/` ve `labels/` dosya isimleri birebir eşleşmeli.
- `labels/` klasöründeki her `.txt` dosyası karşılık gelen bir `.jpg` / `.png` içermeli.
- Boş label dosyaları silinmez (görüntüde nesne yoksa boş `.txt`).

**Dataset config:** `configs/dataset.yaml` (Evre 7B'de oluşturulacak)  
**Örnek config:** `configs/dataset.example.yaml`

**Validator:**
```bash
python3.11 scripts/validate_yolo_dataset.py \\
    --dataset data/yolo \\
    --config  configs/dataset.example.yaml
```

**İstatistikler:**
```bash
python3.11 scripts/dataset_stats.py --dataset data/yolo --json
```

### Manifest

Dataset hazırlama çıktıları için manifest JSON üretilebilir:

```bash
python3.11 scripts/generate_dataset_manifest.py \
  --dataset data/yolo \
  --config configs/dataset.example.yaml \
  --output data/dataset_manifest.json \
  --dry-run
```

Manifest alanları için: [DATASET_MANIFEST_GUIDE.md](../DATASET_MANIFEST_GUIDE.md)

---

## `data/samples/`

Küçük boyutlu, sentetik veya açık lisanslı test dosyaları.

**Amaç:**
- Pipeline testleri için gerçek kamera gerekmeden çalıştırılabilen minimum örnek.
- CI/CD test ortamında annotation pipeline doğrulaması.

**Kurallar:**
- Gerçek kişi içermeyen veya açık lisanslı dosyalar.
- Maksimum 10 görüntü, her biri < 500KB.
- Eğitim verisi olarak kullanılmaz.

### `data/samples/dummy_yolo/`

Evre 7C.5 dummy dataset dry-run çıktıları için ayrılmıştır.

```bash
python3.11 scripts/create_dummy_dataset.py \
  --output data/samples/dummy_yolo \
  --count 6 \
  --apply \
  --overwrite
```

Bu klasördeki dummy dosyalar:

- Gerçek veri değildir.
- Gerçek kişi görüntüsü içermez.
- Yalnızca pipeline testi içindir.
- YOLO train öncesi `validate_yolo_dataset.py`, `dataset_stats.py` ve manifest kontrollerini prova eder.

Gerçek kişi görüntüsü, video veya model dosyası (`.pt`, `.onnx`, `.engine`) repo'ya eklenmemelidir.

---

## `data/intake_manifest.json`

Evre 7E pilot veri girisi icin metadata-only intake manifest dosyasidir.

```bash
python3.11 scripts/create_intake_manifest.py \
  --source data/annotated \
  --output data/intake_manifest.json \
  --dry-run
```

Gercek pilot veri icin:

- Intake manifest zorunludur.
- Privacy review gate tamamlanmadan training readiness gercek veri icin kabul edilmez.
- `data/annotated/images` altindaki gercek goruntuler Git'e commit edilmez.
- Dosya adlarinda kisi adi, ogrenci numarasi, kurum kimligi veya benzer kisisel veri bulunmamalidir.
- Ham video, model artifact ve buyuk binary dosyalar `data/` altina eklenmemelidir.

Privacy gate:

```bash
python3.11 scripts/check_privacy_review.py \
  --intake-manifest data/intake_manifest.json \
  --dataset-manifest data/dataset_manifest.json
```

## Package Report

Evre 7F package builder, pilot dataset hazirlik zinciri icin metadata-only rapor uretebilir:

- `data/dataset_manifest.json`: split/class/bbox metadata
- `data/intake_manifest.json`: veri girisi ve privacy metadata
- `reports/dataset/pilot_package_report.json`: paketleme step status raporu

Package report goruntu, video, frame, base64 veya model agirligi icermez. Gercek veri Git'e eklenmez; package report yalnizca kalite ve privacy kapilarinin sonucunu tasir.

```bash
python3.11 scripts/build_pilot_dataset_package.py \
  --config configs/pilot_package.example.json \
  --dry-run
```

---

## Gizlilik Notu

> Bu `data/` klasörü içindeki dosyalar **gerçek kişi görüntüsü içeremez**  
> ancak açık izin alınmış ve yüz bulanıklaştırılmış görüntüler `raw/blurred/` altında kabul edilir.

- **Yüz tanıma yapılmaz.**
- **Kişi kimliği tutulmaz.**
- **Gerçek kişi görüntüleri Git history'sine girmez.**
- Hukuki değerlendirme gerçek salon kullanımı öncesinde yapılmalıdır.
- Kişisel veri riski taşıyan dosya adları (isim benzeri) annotation kalite kontrolünde uyarı olarak işaretlenir.

---

## .gitignore Önerisi

```gitignore
# data/ klasörü için .gitignore
data/raw/**/*
!data/raw/.gitkeep
!data/raw/SOURCES.md

data/annotated/images/**/*
!data/annotated/images/.gitkeep
# Label dosyaları commit edilebilir:
# data/annotated/labels/ → commit ok

data/yolo/images/**/*
!data/yolo/images/**/.gitkeep

# Label dosyaları commit edilebilir:
# data/yolo/labels/ → commit ok (küçük .txt dosyaları)

data/samples/**/*.mp4
data/samples/**/*.avi
# Küçük PNG/JPG samples commit edilebilir (< 500KB, açık lisanslı)
```

---

## İlgili Dokümanlar

- [DATASET_STRATEGY.md](../DATASET_STRATEGY.md) — Veri toplama stratejisi
- [ANNOTATION_GUIDE.md](../ANNOTATION_GUIDE.md) — Etiketleme rehberi
- [MODEL_TRAINING_PLAN.md](../MODEL_TRAINING_PLAN.md) — Model eğitim planı
- [configs/dataset.example.yaml](../configs/dataset.example.yaml) — Örnek YOLO config

### Evre 7B Araçları

- [scripts/validate_yolo_dataset.py](../scripts/validate_yolo_dataset.py) — YOLO bbox/class format doğrulama
- [scripts/split_dataset.py](../scripts/split_dataset.py) — Train/val/test bölme (seed=42)
- [scripts/dataset_stats.py](../scripts/dataset_stats.py) — Sınıf dağılımı ve istatistikler
