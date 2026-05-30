# RaiseTrack AI - Hand Detection Debug (Evre 8D)

Bu rehber, MediaPipe adapter'in neden `no_observations` dondurdugunu frame gostermeden ve kaydetmeden anlamak icindir.

## Komut

```bash
python3.11 scripts/mediapipe_hand_debug.py --source 0 --samples 20
```

MediaPipe Tasks model asset kullaniliyorsa:

```bash
python3.11 scripts/mediapipe_hand_debug.py \
  --source 0 \
  --samples 20 \
  --model-path models/mediapipe/hand_landmarker.task
```

JSON cikti:

```bash
python3.11 scripts/mediapipe_hand_debug.py --source 0 --samples 20 --json
```

## Durumlar

- `HAND DEBUG: MODEL_ASSET_MISSING` - MediaPipe Tasks API var ama hand landmarker model asset path yok veya dosya bulunamiyor.
- `HAND DEBUG: ADAPTER_UNAVAILABLE` - MediaPipe adapter calisabilir durumda degil.
- `HAND DEBUG: NO_FRAME` - Kamera acilamadi veya frame okunamadi.
- `HAND DEBUG: NO_HAND_DETECTED` - Frame okundu ama adapter el landmark'i uretmedi.
- `HAND DEBUG: HAND_DETECTED` - En az bir metadata-only hand observation uretildi.

## no_observations Ne Demek?

`no_observations`, frame okunsa bile adapter'in o sample'da el landmark'i bulamadigi anlamina gelir. Bu, kamera kaynagi, isik, elin kadraj disinda olmasi, model asset eksikligi veya MediaPipe runtime farkindan kaynaklanabilir.

## Deneme Ipuclari

- El kamera gorusunde net olmali.
- Ilk MVP heuristic'i el merkezinin frame ust yarisinda olmasini `hand_raised=true` kabul eder.
- Elinizi 2-3 saniye sabit tutun.
- Isigi artirin ve arka plani sade tutun.
- iPhone Continuity Camera kullaniliyorsa dogru source indexini `camera_source_diagnostics.py` ile kontrol edin.

## Privacy Siniri

Bu arac frame gostermez, frame kaydetmez, screenshot almaz, base64 uretmez ve raw frame/stream endpointi kullanmaz. Cikti sadece `observation_count`, `confidence`, `x/y`, `reason` gibi metadata alanlari icerir.
