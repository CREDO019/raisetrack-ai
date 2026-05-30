# TECHNICAL ARCHITECTURE FINAL (v1.0.0-rc2)

## ASCII mimari diyagram

```text
                    +------------------------------+
                    |        FastAPI App           |
                    |          app.main            |
                    +--------------+---------------+
                                   |
                   +---------------+----------------+
                   |                                |
             +-----v------+                    +-----v----------------+
             | API Routes |                    | Dashboard Static UI   |
             | /health... |                    | /dashboard/*          |
             +-----+------+                    +-----------+-----------+
                   |                                       |
                   |                                       |
       +-----------+---------------------------------------+----------+
       |                      Application Services                     |
       |                                                              |
       | CameraService -> DetectionPipeline -> ZoneService            |
       |                                |                             |
       |                                v                             |
       |                     EventStateMachine -> QueueService        |
       |                                                              |
       | CalibrationService -> HomographyService                      |
       | PreviewSessionService + PreviewAuditService                  |
       | DemoReportService                                            |
       | DashboardAuthService (Token & Operator Roles Lite Guard)     |
       +--------------------------------------------------------------+
```

## Servis tablosu

| Servis | Sorumluluk |
|---|---|
| `CameraService` | Kamera configure/start/stop/status yaşam döngüsü |
| `DetectionPipeline` | Observation akışını zone/event zincirine taşır |
| `ZoneService` | Polygon zone yükleme, hit-test ve metadata erişimi |
| `EventStateMachine` | Zone bazlı temporal state yönetimi |
| `QueueService` | Aktif istekleri öncelikli sıraya çevirme |
| `CalibrationService` | Kalibrasyon metadata ve homography readiness |
| `HomographyService` | Perspective transform/hata metrikleri |
| `PreviewSessionService` | Preview oturum üretme/yenileme/iptal |
| `PreviewAuditService` | Preview erişim denetim metadata'sı |
| `DemoReportService` | Final demo status/report JSON ve Markdown üretimi |
| `DashboardAuthService` | Güvenli timing side-channel korumalı token yetkilendirmesi, istemci local-only IP doğrulaması ve hafif operatör rol denetimi (Operator Roles Lite) |
| `require_dashboard_control_access` | Kritik durum değiştiren POST endpoint'leri güvence altına alan FastAPI dependency katmanı |

## API grupları

- Core: `/health`
- Camera: `/camera/*` (durum okuma serbest, POST kontroller korumalı)
- Zones: `/zones*`
- Events/Queue: `/events*`, `/queue*` (reset, mock, assign, served POST'lar korumalı)
- Detection/Loop: `/detection*`, `/loop*` (loop POST kontroller korumalı)
- Calibration/Homography: `/calibration*`
- Preview: `/media-preview*` (session POST'lar korumalı)
- Dashboard Auth: `/auth/dashboard/*`
- Demo report: `/demo/*`

## Data flow

### hand observation flow

`camera source -> detection adapter -> detection pipeline -> zone hit-test -> event state machine -> queue snapshot -> dashboard/ws`

### preview flow

`policy check -> handshake -> session ticket -> local preview stream gate -> audit metadata`

### dashboard auth flow

`token input -> verify POST -> secrets.compare_digest comparison -> dashboard authenticated state`

### control endpoint protection flow

`moderator control action -> HTTP headers (Token + Role) -> require_dashboard_control_access dependency check -> can_call_control_endpoint service check -> process control action (or 401/403 metadata-only detail)`

### report flow

`services snapshots -> DemoReportService -> /demo/status or /demo/report(/markdown) -> export script`

### calibration/homography flow

`calibration points -> homography compute -> reprojection metrics -> pipeline mapping method`

## Privacy boundary

- Raw frame/image/video/base64 içerikleri API sözleşmesinde taşınmaz.
- Dashboard raw media endpoint çağırmaz; local preview transient canvas overlay kullanır.
- Report/export akışı anonim metadata-only'dir.
- Yetkilendirme hataları (401/403) sadece whitelisted metadata dondürür; şifre veya hassas veri sızdırmaz.
- Face recognition ve identity tracking kapsam dışıdır.

## Test strategy

- Unit testler: servis, yardımcı fonksiyon ve `DashboardAuthService` rol davranışları
- API testleri: route response contract, control protection (401/403) ve privacy sözleşmesi
- Static testler: dashboard UI elements, role headers ve js accessor güvenlik kontrolleri
- Final regression: tüm testleri tek adımda koşturan otomasyon betiği (`run_final_regression.py`)
