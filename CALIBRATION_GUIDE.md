# CALIBRATION GUIDE (Evre 10A → 10B/10C)

## Kalibrasyon Nedir?
Kalibrasyon, kamera görüntüsü üzerindeki referans noktalarını sahne/zone koordinat sistemine bağlayan metadata katmanıdır.

## Neden Gerekir?
Amaç anonim point koordinatını doğru zone alanına düşürmektir. Kişi tanıma veya kimlik takibi amacı yoktur.

## Minimum Kurallar
- En az 4 referans nokta gerekir.
- Point `id` değerleri benzersiz olmalıdır.
- `image` ve `target` iki elemanlı sayısal dizi olmalıdır.
- Koordinatlar negatif olamaz.
- `coordinate_space` ve `target_space` boyutları `> 0` olmalıdır.

## JSON Örnekleri
- [configs/calibration.example.json](./configs/calibration.example.json)
- [configs/calibration.homography.example.json](./configs/calibration.homography.example.json)

## validate_calibration.py

```bash
python3.11 scripts/validate_calibration.py --path configs/calibration.example.json
```

Homography readiness zorunlu kontrolü:

```bash
python3.11 scripts/validate_calibration.py \
  --path configs/calibration.homography.example.json \
  --require-homography-ready
```

Başarılı çıktı:

```text
CALIBRATION VALIDATION PASS
```

## calibration_debug.py

Identity placeholder (varsayılan):

```bash
python3.11 scripts/calibration_debug.py \
  --path configs/calibration.example.json \
  --x 1343 \
  --y 449
```

Homography etkin:

```bash
python3.11 scripts/calibration_debug.py \
  --path configs/calibration.homography.example.json \
  --x 1343 \
  --y 449 \
  --method auto \
  --enable-homography
```

## Homography Detayları
Homografi matrisi hesaplama ve debug ayrıntıları için:

- [HOMOGRAPHY_GUIDE.md](./HOMOGRAPHY_GUIDE.md)

## Detection Pipeline Entegrasyonu (Evre 10D/10E)

Detection pipeline point observation'ları artık homography-aware mapping chain ile işler:

- `original -> scale -> homography (ready ise) -> zone hit-test`
- `coordinate_space_mismatch` durumunda kontrollü fallback uygulanır.
- Çıktı yalnızca numeric metadata alanları içerir; görüntü/frame/video/base64 içermez.

CLI doğrulama yardımcıları:

```bash
python3.11 scripts/live_homography_probe.py \
  --calibration configs/calibration.homography.example.json \
  --zones app/data/zones.live_test.example.json \
  --x 1343 \
  --y 449 \
  --enable-homography

python3.11 scripts/homography_pipeline_smoke.py \
  --base-url http://127.0.0.1:8000 \
  --x 1343 \
  --y 449
```

## Gizlilik Sınırları
- Kalibrasyon verisi kişi/kimlik/yüz bilgisi içermez.
- Debug ve API çıktıları görüntü/frame/video/base64 içermez.
- Snapshot veya raw frame endpoint eklenmez.
- Matris ve hata değerleri numeric metadata olarak döner.
