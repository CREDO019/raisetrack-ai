# RaiseTrack AI – Architecture Overview

**Sürüm:** v0.6-dashboard-mvp  
**Mimari tipi:** Monolitik FastAPI uygulaması, servis katmanlı

---

## Genel Akış

```
┌─────────────────────────────────────────────────────────────────────┐
│                         FastAPI Application                         │
│                                                                     │
│  HTTP İstekleri           WebSocket          Static Files           │
│  /health /zones /queue    /ws/events         /dashboard/*           │
│        │                      │                    │                │
│        ▼                      ▼                    ▼                │
│  ┌──────────┐        ┌─────────────────┐   ┌──────────────┐        │
│  │  API     │        │ ConnectionManager│   │  Dashboard   │        │
│  │ Routers  │        │  (WebSocket hub) │   │  (HTML/JS)   │        │
│  └────┬─────┘        └────────┬────────┘   └──────────────┘        │
│       │                       │                                     │
│       ▼                       │ broadcast_event()                   │
│  ┌─────────────────────────────────────────────┐                   │
│  │              Service Layer                   │                   │
│  │                                              │                   │
│  │  CameraService   DetectionPipeline           │                   │
│  │       │               │                      │                   │
│  │       │         DetectionAdapter             │                   │
│  │       │         (Fake / MediaPipe)            │                   │
│  │       │               │                      │                   │
│  │       └───────────────┘                      │                   │
│  │                 │                             │                   │
│  │                 ▼                             │                   │
│  │           ZoneService ──────────────────────▶│                   │
│  │           (polygon hit-test)                  │                   │
│  │                 │                             │                   │
│  │                 ▼                             │                   │
│  │      HandRaiseStateMachine                    │                   │
│  │      (IDLE→CANDIDATE→ACTIVE→...)              │                   │
│  │                 │                             │                   │
│  │                 ▼                             │                   │
│  │           QueueService                        │                   │
│  │           (priority queue)    StorageService  │                   │
│  │                 │             (SQLite log)     │                   │
│  └─────────────────────────────────────────────┘                   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Servisler

### CameraService
**Dosya:** `app/services/camera_service.py`

| | |
|---|---|
| **Görev** | OpenCV kamera yaşam döngüsü yönetimi |
| **Input** | `source` (int webcam index veya RTSP URL) |
| **Output** | `read_frame()` → bellek-içi numpy array (API'ye verilmez) |
| **Ne yapmaz?** | Frame kaydetmez, diske yazmaz, API üzerinden frame döndürmez, snapshot almaz, video streamlemiyor |

Durumlar: `not_started → configured → starting → running / unavailable / stopped / error`

---

### DetectionAdapter (Sözleşme)
**Dosya:** `app/services/detection_adapter.py`

| | |
|---|---|
| **Görev** | Farklı algılama modüllerini ortak `DetectionObservation` çıktısıyla sarmalar |
| **Input** | Bellek-içi video frame (numpy array) |
| **Output** | `list[DetectionObservation]` — her biri `zone_id/x/y + hand_raised + confidence` |
| **Ne yapmaz?** | Frame kaydetmez, encode etmez, base64 üretmez, kişi kimliği çıkarmaz, yüz tanımaz |

**Implementasyonlar:**
- `FakeDetectionAdapter` — seed observation listesi döner (test / geliştirme)
- `MediaPipeHandAdapter` — MediaPipe ile hand landmark tespiti (Evre 5B)

---

### DetectionPipeline
**Dosya:** `app/services/detection_pipeline.py`

| | |
|---|---|
| **Görev** | Kamera → Adapter → ZoneService → StateMachine tek çağrıda çalıştırır |
| **Input** | `adapter` seçimi, opsiyonel `observed_at` |
| **Output** | `DetectionPipelineRunResponse` — sadece metadata (zone_id, state, confidence) |
| **Ne yapmaz?** | Frame döndürmez, kaydetmez, continuous loop çalıştırmaz, background thread başlatmaz |

---

### ZoneService
**Dosya:** `app/services/zone_service.py`

| | |
|---|---|
| **Görev** | Zone JSON'u yükler, polygon hit-test uygular |
| **Input** | `zones.json` dosyası, opsiyonel `(x, y)` koordinatı |
| **Output** | `ZoneDefinition` veya `ZoneMatchResult` |
| **Ne yapmaz?** | Görüntü işleme yapmaz, koordinat hesaplamak için kamera bilgisi tüketmez, YOLO veya homografi kullanmaz |

**Hit-test önceliği:** `seat > row > block > aisle > ignore`

---

### HandRaiseStateMachine
**Dosya:** `app/services/event_state_machine.py`

| | |
|---|---|
| **Görev** | Her zone için temporal state yönetimi |
| **Input** | `process_observation(zone_id, hand_raised, confidence, observed_at)` |
| **Output** | `EventStateTransitionResponse` — yeni state snapshot + emitted events |
| **Ne yapmaz?** | Kişi kimliği tutmaz, biometrik veri saklamaz, görüntü işlemez |

**State geçişleri:**
```
IDLE ──(hand_raised=true)──▶ CANDIDATE ──(≥1.5s sürer)──▶ ACTIVE_REQUEST
ACTIVE_REQUEST ──(assign)──▶ ASSIGNED ──(served)──▶ SERVED ──▶ COOLDOWN ──▶ IDLE
CANDIDATE ──(hand_raised=false)──▶ IDLE
ACTIVE_REQUEST ──(hand_raised=false)──▶ COOLDOWN
```

---

### QueueService
**Dosya:** `app/services/queue_service.py`

| | |
|---|---|
| **Görev** | StateMachine snapshotlarından öncelikli kuyruk türetir |
| **Input** | `RaiseEventMetadata` akışı |
| **Output** | `QueueSnapshot` — sıralı `QueueItem` listesi |
| **Ne yapmaz?** | Kişi kimliği taşımaz, görüntü içermez |

**Öncelik sırası:** `ASSIGNED > ACTIVE_REQUEST`; eşitlikte: `active_since` eski → önce, ardından `raise_count` ↓, ardından `zone_id` alfabetik.

---

### StorageService
**Dosya:** `app/services/storage_service.py`

| | |
|---|---|
| **Görev** | Event metadata'yı SQLite'a yazar |
| **Input** | `RaiseEventMetadata` |
| **Output** | Satır kaydı; `list_events()` → `list[RaiseEventMetadata]` |
| **Ne yapmaz?** | Frame, görüntü, video, ses veya biyometrik veri yazmaz |

---

### ConnectionManager / WebSocket
**Dosya:** `app/api/websocket.py`

| | |
|---|---|
| **Görev** | Bağlı istemcilere event_update broadcast eder |
| **Input** | `RaiseEventMetadata + QueueSnapshot` |
| **Output** | JSON payload `{type, source, event, queue}` |
| **Ne yapmaz?** | Frame, image, video, base64, snapshot, stream göndermez |

**Payload şeması:**
```json
{
  "type": "event_update",
  "source": "mock | state_machine | fake_adapter",
  "event": { "zone_id": "seat-a1", "event_type": "raise_confirmed", ... },
  "queue": { "items": [...], "count": 1 }
}
```

---

### Dashboard (Frontend)
**Dosya:** `app/dashboard/index.html + app.js + styles.css`

| | |
|---|---|
| **Görev** | Moderatör için metadata-only canlı sıra paneli |
| **Input** | REST API + WebSocket |
| **Output** | Sistem durumu, zone grid, queue listesi, event log |
| **Ne yapmaz?** | Görüntü render etmez, frame tüketmez, base64 decode etmez, `/camera/frame|snapshot|stream` çağırmaz |

---

## Veri Akışı Örneği (Mock Demo Senaryosu)

```
POST /events/mock-sequence
  └─▶ HandRaiseStateMachine.process_observation("seat-a1", hand_raised=True, t=T0)
        └─▶ state: IDLE → CANDIDATE
  └─▶ HandRaiseStateMachine.process_observation("seat-a1", hand_raised=True, t=T1=T0+1.6s)
        └─▶ state: CANDIDATE → ACTIVE_REQUEST
        └─▶ emitted: raise_confirmed event
  └─▶ QueueService.apply_event(raise_confirmed)
        └─▶ queue: [{ zone_id:"seat-a1", state:"ACTIVE_REQUEST", priority_rank:1 }]
  └─▶ StorageService.record_event(raise_confirmed)   [persisted]
  └─▶ WebSocket.broadcast({ type:"event_update", event:{...}, queue:{...} })
  └─▶ Dashboard renders: seat-a1 → ACTIVE_REQUEST (yeşil nabız)

POST /events/seat-a1/assign  →  ASSIGNED
POST /events/seat-a1/served  →  SERVED → COOLDOWN
```

---

## Klasör Yapısı

```
raisetrack-ai/
├── app/
│   ├── api/
│   │   ├── routes_camera.py       # Kamera yaşam döngüsü
│   │   ├── routes_detection.py    # Detection adapter/pipeline
│   │   ├── routes_events.py       # Event/queue/mock
│   │   ├── routes_health.py       # Health check
│   │   ├── routes_zones.py        # Zone CRUD / hit-test
│   │   └── websocket.py           # WS hub
│   ├── dashboard/
│   │   ├── index.html             # Moderatör paneli
│   │   ├── app.js                 # WS + polling + render
│   │   └── styles.css             # Dark-mode design system
│   ├── models/
│   │   └── schemas.py             # Pydantic şemaları
│   ├── services/
│   │   ├── camera_service.py
│   │   ├── detection_adapter.py
│   │   ├── detection_pipeline.py
│   │   ├── event_state_machine.py
│   │   ├── mediapipe_hand_adapter.py
│   │   ├── mock_detection_adapter.py
│   │   ├── queue_service.py
│   │   ├── storage_service.py
│   │   └── zone_service.py
│   ├── data/
│   │   └── zones.example.json     # Örnek zone tanımı
│   ├── config.py
│   └── main.py
├── scripts/
│   ├── demo_smoke.py              # Uçtan uca API doğrulama
│   ├── check_release.py           # Release contract check
│   └── README.md
├── tests/
│   ├── test_camera_routes.py
│   ├── test_camera_service.py
│   ├── test_config.py
│   ├── test_dashboard_static.py
│   ├── test_demo_smoke.py
│   ├── test_detection_adapter.py
│   ├── test_detection_pipeline.py
│   ├── test_detection_routes.py
│   ├── test_event_routes.py
│   ├── test_event_state_machine.py
│   ├── test_health_endpoint.py
│   ├── test_mediapipe_hand_adapter.py
│   ├── test_mock_detection_flow.py
│   ├── test_queue_service.py
│   ├── test_release_contract.py
│   ├── test_websocket_payload.py
│   ├── test_zone_routes.py
│   └── test_zone_service.py
├── RELEASE_NOTES.md
├── MVP_DEMO_GUIDE.md
├── ARCHITECTURE_OVERVIEW.md
├── PRIVACY_CHECKLIST.md
├── PRIVACY_PRINCIPLES.md
├── PROJECT_ROADMAP.md
└── README.md
```

---

## Evre 7 Geçiş Planı

Evre 6.5 checkpoint'inden sonra Evre 7 YOLO entegrasyonu:

1. `models/yolo/` — YOLOv8 veya YOLOv11 ağırlıkları
2. `app/services/yolo_detection_adapter.py` — `DetectionAdapter` sözleşmesini uygular
3. `scripts/prepare_dataset.py` — annotation → YOLO format dönüştürücü
4. `app/services/homography_service.py` — perspektif dönüşümü (x,y → zone koordinatı)
5. Pipeline: `CameraService → YOLOAdapter → HomographyService → ZoneService → StateMachine`
