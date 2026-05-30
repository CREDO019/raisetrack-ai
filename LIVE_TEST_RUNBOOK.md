# RaiseTrack AI - Live Test Runbook (Evre 8C)

Bu runbook, gercek oda testine gecmeden once local canli test adimlarini tanimlar.

## A) Sunucuyu Baslat

Kolay yol:

```bash
python3.11 scripts/start_live_demo.py --create-zone --print-command
python3.11 scripts/start_live_demo.py --create-zone --run-server
```

Sunucu acildiktan sonra operator checklist'i:

```bash
python3.11 scripts/operator_checklist.py \
  --base-url http://127.0.0.1:8000 \
  --source 0
```

Elle baslatma:

```bash
export RAISETRACK_ZONES_PATH="$PWD/app/data/zones.live_test.example.json"
export RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH="$PWD/models/mediapipe/hand_landmarker.task"
uvicorn app.main:app --reload
```

## B) Dashboard Ac

Tarayici:

```text
http://127.0.0.1:8000/dashboard/
```

Dashboard metadata-only calisir; video gostermez.

## C) Kamera Probe

```bash
python3.11 scripts/local_camera_probe.py --sources 0,1,2
python3.11 scripts/camera_source_diagnostics.py --sources 0,1,2,3,4
```

Beklenen:

- En az bir source `opened=true` ve `read_ok=true` ise `LOCAL CAMERA PROBE: READY`
- Kamera yok/izin yok ise controlled `LOCAL CAMERA PROBE: NO_CAMERA_AVAILABLE`

## D) Camera Smoke

```bash
python3.11 scripts/camera_smoke.py --source 0 --strict
```

Strict mod kamera `running` bekler. Kamera izni yoksa bu adim FAIL verebilir.

## E) Loop Smoke

```bash
python3.11 scripts/camera_loop_smoke.py \
  --adapter mediapipe \
  --source 0 \
  --ticks 5 \
  --strict
```

## F) Dashboard Uzerinden

1. Kamera Kaynagi alanina `0` yaz.
2. `Kamerayi Baslat` dugmesine bas.
3. Algilama motoru olarak `mediapipe` sec.
4. Aralik degerini `1000` yap.
5. `Canli Donguyu Baslat` dugmesine bas.
6. Elini 2-3 saniye kamera gorusunde sabit tut.
7. `Canli Soz Sirasi` panelinde `live-test-zone` gorunmesini bekle.
8. Gerekirse `Ata` ve `Tamamlandi` dugmeleriyle moderator akisina devam et.
9. Test bitince `Canli Donguyu Durdur` ve `Kamerayi Durdur` dugmelerine bas.

## iPhone / Continuity Camera Notu

- iPhone 14 Pro Max arka kamerasi demo icin tercih edilebilir.
- macOS bunu Continuity Camera olarak gosterebilir.
- OpenCV tarafinda `source=0` bazen iPhone olabilir.
- Kesin kamera secimi macOS/OpenCV tarafinda sinirli olabilir; source diagnostics ile dogrulayin.
- iPhone ve Mac ayni Apple ID'de olmali, Bluetooth/Wi-Fi acik olmali, iPhone'da Sureklilik Kamerasi acik olmali.

## G) Beklenen Sonuclar

- Kamera `running`
- Loop metadata tick uretir
- Queue metadata-only guncellenir
- Goruntu gosterilmez
- Raw frame/snapshot/stream endpointleri yoktur

## H) Sorun Giderme

- `camera unavailable`: macOS kamera izni ve baska uygulama kilidini kontrol et.
- `mediapipe unavailable`: aktif environment ve dependency durumunu kontrol et.
- `no_observations`: el gorulmuyor, kamera acisi/isitma/pozisyonu kontrol et.
- `zone_not_found`: el merkezi tanimli zone disinda olabilir.
- Queue bos kaliyor: state machine 1.5 saniye dogrulama ve zone hit-test akisini kontrol et.

## Privacy

Canli test sirasinda frame kaydi, video kaydi, snapshot, stream veya base64 response yoktur.
