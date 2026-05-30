# RaiseTrack AI - Zone Alignment (Evre 8E)

Bu rehber, MediaPipe hand point koordinatlarini zone coordinate space ile hizalamak icindir.

## Neden Gerekli?

Kamera frame'i 1920x1080 calisabilirken zone dosyasi 1280x720 icin tanimlanmis olabilir. Bu durumda el tespiti basarili olsa bile `/zones/hit-test` false donebilir.

## Mapping Formulu

```text
mapped_x = original_x * target_width / source_width
mapped_y = original_y * target_height / source_height
```

Ornek:

```text
original: x=1343 y=449
source frame: 1920x1080
target zone: 1280x720
mapped: x≈895.33 y≈299.33
```

Komut:

```bash
python3.11 scripts/zone_alignment_debug.py \
  --x 1343 \
  --y 449 \
  --frame-width 1920 \
  --frame-height 1080 \
  --zone-width 1280 \
  --zone-height 720
```

## Live Test Zone Olusturma

Canli testte el koordinatinin queue'ya dusmesini dogrulamak icin gecici genis zone dosyasi uretilebilir:

```bash
python3.11 scripts/create_live_test_zone.py \
  --output app/data/zones.live_test.example.json \
  --width 1920 \
  --height 1080
```

Varsayilan polygon genis ve stabil canli demo alanidir. Su ornek el koordinatlarini kapsar: `749,321`, `728,570`, `695,287`, `1343,449`, `1438,478`, `1586,220`, `1565,176`, `1382,236`.

```text
[[550, 120], [1780, 120], [1780, 820], [550, 820]]
```

Bu zone gercek salon oturma planinin final hali degildir; yalnizca canli demo ve kamera kalibrasyonu icindir.

## Zone Dosyasi Secme

```bash
export RAISETRACK_ZONES_PATH="$PWD/app/data/zones.live_test.example.json"
python3.11 -m uvicorn app.main:app --reload
```

Hizli dogrulama:

```bash
curl -X POST http://127.0.0.1:8000/zones/hit-test \
  -H "Content-Type: application/json" \
  -d '{"x":1343,"y":449}'
```

Beklenen:

```json
{
  "hit": true,
  "zone_id": "live-test-zone"
}
```

## Pipeline Davranisi

MediaPipe observation metadata'sinda `frame_width` ve `frame_height` varsa, `DetectionPipeline` point hit-test oncesi bu noktayi aktif zone dosyasinin `coordinate_space` boyutuna map eder. Metadata yoksa eski davranis korunur.

## Privacy Siniri

Bu evrede goruntu gosterilmez, frame/screenshot kaydedilmez, raw frame/snapshot/stream endpointi eklenmez. Zone alignment yalnizca numeric point ve geometry metadata kullanir.
