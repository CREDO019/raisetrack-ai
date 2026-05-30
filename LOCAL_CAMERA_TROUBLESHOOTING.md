# RaiseTrack AI - Local Camera Troubleshooting (Evre 8C)

Bu rehber, local kameranin `unavailable` dondugu durumlarda guvenli ve privacy-first teshis icin kullanilir.

## macOS Kamera Izni

macOS kamera izni uygulama bazlidir. Python'u hangi uygulama baslatiyorsa izin o uygulamaya verilmelidir:

- Terminal
- iTerm
- VS Code
- Cursor
- Codex desktop host uygulamasi

Sistem Ayarlari -> Privacy & Security -> Camera bolumunden ilgili uygulamayi etkinlestir.

## Kamera Baska Uygulamada Acik Olabilir

Zoom, FaceTime, Teams, browser veya baska bir kamera kullanan uygulama aciksa OpenCV source unavailable donebilir. Bu uygulamalari kapatip tekrar dene.

## Source Index Deneme

Yerel indexleri sirayla dene:

```bash
python3.11 scripts/local_camera_probe.py --sources 0,1,2
```

Strict mod:

```bash
python3.11 scripts/local_camera_probe.py --sources 0,1,2 --strict
```

Non-strict modda kamera yoksa sonuc controlled `NO_CAMERA_AVAILABLE` olabilir. Strict modda bu durum exit code 1 verir.

## OpenCV Backend Notlari

OpenCV `VideoCapture(0)` macOS'ta AVFoundation backend'ini kullanabilir. Kamera izni yoksa veya device kilitliyse `opened=false` veya `read_ok=false` gorulebilir.

## Privacy Siniri

Probe scripti:

- goruntu gostermez,
- dosyaya goruntu/video yazmaz,
- base64 uretmez,
- `/camera/frame`, `/camera/snapshot`, `/camera/stream` endpointlerini cagirmayaz,
- yalnizca source/open/read/width/height/fps metadata yazdirir.
