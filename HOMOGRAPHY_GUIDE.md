# HOMOGRAPHY GUIDE (Evre 10B / 10C)

## Homografi Nedir?
Homografi, bir düzlem üzerindeki noktaları bir koordinat uzayından başka bir koordinat uzayına 3x3 matris ile dönüştürmektir.

## Bu Projede Neden Kullanılır?
RaiseTrack AI içinde homografi yalnızca anonim point/zone eşleme doğruluğunu artırmak için kullanılır.

- Kamera uzayındaki `image` noktaları
- Sahne/zone uzayındaki `target` noktaları

arasında güvenli bir metadata eşleme kurar.

## Ne Değildir?
Bu katman aşağıdakiler için kullanılmaz:

- Kişi takibi
- Yüz tanıma
- Biyometrik analiz
- Kimlik çıkarımı

## Minimum Gereksinim
Homografi hesabı için en az 4 referans nokta gerekir.

- Point ID benzersiz olmalı.
- `image` ve `target` koordinatları iki elemanlı, sayısal ve negatif olmayan değerler olmalı.
- Collinear/dejenere konfigürasyonlar kontrollü hata/warning üretir.

## Reprojection Error Nedir?
Hesaplanan matrisle `image` noktaları tekrar `target` uzayına projekte edilir.

- `reprojection_error_mean`: Ortalama hata
- `reprojection_error_max`: Maksimum hata

Düşük hata, kalibrasyonun daha tutarlı olduğunu gösterir.

## compute_homography.py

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

## homography_debug.py

```bash
python3.11 scripts/homography_debug.py \
  --path configs/calibration.homography.example.json \
  --x 1343 \
  --y 449
```

Beklenen örnek mapping yaklaşık:

- `mapped_x ≈ 895.33`
- `mapped_y ≈ 299.33`

## Homografi Nasıl Açılır?
Varsayılan olarak production homografi kapalıdır.

```bash
export RAISETRACK_HOMOGRAPHY_ENABLED=true
export RAISETRACK_CALIBRATION_PATH="$PWD/configs/calibration.homography.example.json"
python3.11 -m uvicorn app.main:app --reload
```

İsteğe bağlı hata eşiği:

```bash
export RAISETRACK_HOMOGRAPHY_MAX_REPROJECTION_ERROR=25.0
```

## Pipeline Homography Mapping (Evre 10D/10E)

Point observation akışı detection pipeline içinde metadata-only olarak çalışır:

`adapter point -> scale mapping -> homography mapping (enabled+ready ise) -> zone hit-test -> event/queue`

Önemli noktalar:

- Pipeline mapping yalnızca anonim `x/y` nokta metadata'sı kullanır.
- Homografi hazır değilse veya kapalıysa kontrollü `identity/scale` fallback uygulanır.
- `coordinate_space_mismatch=true` durumunda zone hit-test fallback path ile yürütülür.
- Bu akış kişi takibi değildir; yüz tanıma, re-id veya kimlik çıkarsama yapmaz.

### Mapping Metadata Alanları

Point observation metadata'sında aşağıdaki zincir alanları görülür:

- `original_x`, `original_y`
- `scale_mapped_x`, `scale_mapped_y`
- `homography_mapped_x`, `homography_mapped_y`
- `mapped_x`, `mapped_y`
- `mapping_method` (`identity`, `scale`, `homography`)
- `homography_enabled`, `homography_ready`
- `coordinate_space_mismatch`
- `coordinate_mapped`
- `target_width`, `target_height`

## Sınırlar (Bu Evrede)

- Çoklu kamera yok
- ByteTrack yok
- YOLO yok
- Production overlay yok
- Görüntü kaydı yok
- Snapshot/raw frame/base64 endpoint yok
