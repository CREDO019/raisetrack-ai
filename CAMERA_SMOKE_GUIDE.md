# RaiseTrack AI - Local Camera Smoke Test (Evre 8A)

Bu rehber, gercek kamerayla ilk guvenli runtime temasini tanimlar. Amac kamera configure/start/status/stop ve tek kare `detection/run-once` akisini kontrollu test etmektir.

## Faz Siniri

Bu evrede:

- Canli video dashboard yoktur.
- `/camera/frame`, `/camera/snapshot`, `/camera/stream` endpointleri yoktur.
- Frame, image, video veya base64 API response'a girmez.
- Ham goruntu, video veya fotograf diske yazilmaz.
- YOLO train/inference, ByteTrack, homografi ve coklu kamera yoktur.

## On Kosullar

- Backend calisiyor olmali:

```bash
uvicorn app.main:app --reload
```

- macOS uzerinde terminal/Python icin kamera izni gerekebilir.
- MediaPipe kurulu degilse `adapter_unavailable` controlled sonuc olarak kabul edilebilir.
- Kamera yoksa veya kullanilamiyorsa `camera_not_running` / `unavailable` controlled sonuc olarak kabul edilebilir.

## Komutlar

```bash
python3.11 scripts/camera_smoke.py \
  --base-url http://127.0.0.1:8000 \
  --source 0

python3.11 scripts/camera_smoke.py \
  --base-url http://127.0.0.1:8000 \
  --source 0 \
  --adapter mediapipe

python3.11 scripts/camera_smoke.py \
  --base-url http://127.0.0.1:8000 \
  --source 0 \
  --adapter fake
```

Strict mode:

```bash
python3.11 scripts/camera_smoke.py --source 0 --strict
```

Strict mode kameranin `running` durumuna gecmesini bekler. Default non-strict mode'da kamera unavailable ise smoke testi controlled PASS verebilir.

## Beklenen Cikti

```text
[PASS] health ok
[PASS] camera configured
[PASS] camera start request completed: running
[PASS] detection status checked
[PASS] detection run-once completed
[PASS] queue reachable
[PASS] camera stopped
CAMERA SMOKE PASS
```

Controlled durum ornekleri:

- `camera_not_running`
- `frame_unavailable`
- `adapter_unavailable`
- `no_observations`

## Privacy

Smoke scripti goruntu gostermez, frame kaydetmez, raw camera endpointlerini cagirmayarak metadata-only response bekler. Response icinde `frame`, `image`, `video`, `base64`, `snapshot` veya `stream` gibi raw media alanlari gorurse FAIL verir.

## Sonraki Evre

Evre 8B: Local Camera Loop. Bu bir sonraki evrede de once metadata-only ve kontrollu interval/stop davranisi tasarlanmalidir.
