# RaiseTrack AI - Local Camera Loop (Evre 8B)

Bu rehber, gercek kamera veya fake adapter ile kontrollu local camera loop kullanimini tanimlar. Loop belirli araliklarla memory-only `DetectionPipeline.run_once()` calistirir ve observation -> zone -> event -> queue akisina metadata-only veri besler.

## Faz Siniri

Bu evrede:

- Canli video dashboard yoktur.
- `/camera/frame`, `/camera/snapshot`, `/camera/stream` endpointleri yoktur.
- `/loop/frame`, `/loop/snapshot`, `/loop/stream` endpointleri yoktur.
- Frame, image, video veya base64 response yoktur.
- Ham goruntu/video/fotograf diske yazilmaz.
- YOLO train/inference, YOLODetectionAdapter, ByteTrack, homografi ve coklu kamera yoktur.

## On Kosullar

Backend calismali:

```bash
uvicorn app.main:app --reload
```

Kamera veya MediaPipe yoksa non-strict modda `camera_not_running`, `adapter_unavailable` veya `no_observations` controlled sonuc olarak kabul edilebilir.

MediaPipe 0.10.30+ ortamlarinda eski `mp.solutions` API bulunmayabilir. Adapter runtime'da once legacy `solutions` yolunu, yoksa MediaPipe Tasks `HandLandmarker` yolunu dener. Tasks API model asset gerektirirse yol `RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH` env var ile verilir; model dosyalari repo'ya commit edilmez. Model path yoksa `model_asset_missing` controlled sonuc olarak raporlanir.

## API Komutlari

```bash
curl http://127.0.0.1:8000/loop/status

curl -X POST http://127.0.0.1:8000/loop/configure \
  -H "Content-Type: application/json" \
  -d '{"adapter":"fake","interval_ms":500,"max_iterations":3}'

curl -X POST http://127.0.0.1:8000/loop/tick
curl -X POST http://127.0.0.1:8000/loop/start
curl -X POST http://127.0.0.1:8000/loop/stop
```

## Smoke Script

```bash
python3.11 scripts/camera_loop_smoke.py \
  --base-url http://127.0.0.1:8000 \
  --adapter fake \
  --ticks 3
```

Kamera ile deneme:

```bash
python3.11 scripts/camera_loop_smoke.py \
  --adapter mediapipe \
  --source 0 \
  --ticks 3
```

## Dashboard

Dashboard yeni loop paneliyle su islemleri sunar:

- Loop status goruntuleme
- Adapter secimi (`fake` / `mediapipe`)
- Interval girisi
- Start Loop
- Stop Loop
- Tick Once

Dashboard goruntu veya video gostermez.

## Controlled Durumlar

- `camera_not_running`
- `frame_unavailable`
- `adapter_unavailable`
- `no_observations`
- `zone_not_found`
- `ignore_zone`

## Privacy

Loop frame saklamaz, frame loglamaz ve frame response dondurmez. WebSocket payload `loop_update` tipinde metadata-only kalir:

```json
{
  "type": "loop_update",
  "source": "camera_loop",
  "loop": {},
  "event": null,
  "queue": {}
}
```

## Sonraki Evre

Evre 8C: Gercek oda testi. Kamera konumu, isik, zone kalibrasyonu ve moderator workflow'u kontrollu saha senaryosunda test edilir.
