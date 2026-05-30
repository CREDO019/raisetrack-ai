# RaiseTrack AI – Release Notes

## v0.6-dashboard-mvp

**Tarih:** 2026-05-24  
**Durum:** Stabil MVP Checkpoint  
**Evre Kapsamı:** Evre 0 – Evre 6

---

## Özet

Metadata-only anonim söz hakkı yönetim sistemi MVP'sinin ilk stabil checkpoint'i.  
Gerçek kamera, AI algılama veya video içermeksizin uçtan uca çalışan bir FastAPI backend,
moderatör dashboard'u ve smoke test paketi içerir.

---

## Bu Sürümdeki Bileşenler

### Evre 0 – Proje İskeleti
- FastAPI uygulaması (`app/main.py`)
- Pydantic şemaları (`app/models/schemas.py`)
- SQLite depolama servisi (`app/services/storage_service.py`)
- `GET /health` endpoint'i
- Temel pytest altyapısı

### Evre 1 – Kamera Servis Altyapısı
- `CameraService` güvenli yaşam döngüsü: `configure / start / stop / status`
- Uygulama açılışında kamera otomatik başlatılmaz
- `GET /camera/status`, `POST /camera/configure`, `POST /camera/start`, `POST /camera/stop`
- **Frame/snapshot/stream endpoint'i yoktur.**

### Evre 2 – Zone / Polygon Sistemi
- JSON tabanlı zone tanımı (`venue_id`, `camera_id`, `coordinate_space`, `zones`)
- Ray-casting polygon hit-test
- Çoklu eşleşmede deterministik öncelik: `seat > row > block > aisle > ignore`
- `GET /zones`, `GET /zones/{zone_id}`, `POST /zones/hit-test`, `POST /zones/reload`

### Evre 3 – Event State Machine
- Zone bazlı temporal state machine
- `IDLE → CANDIDATE → ACTIVE_REQUEST → ASSIGNED → SERVED → COOLDOWN`
- 1.5 saniyelik el kaldırma doğrulama eşiği (yapılandırılabilir)
- `POST /events/observations`, `GET /events/active`, `GET /events/summary`
- `POST /events/{zone_id}/assign`, `POST /events/{zone_id}/served`
- `POST /events/reset` (**development-only**)

### Evre 4 – Mock Detection
- `POST /events/mock-detection` — zone_id veya x/y nokta tabanlı
- `POST /events/mock-sequence` — zamana yayılmış observation dizisi (**development-only**)
- WebSocket `event_update` yayını — metadata-only
- `WS /ws/events`

### Evre 5A – Detection Adapter Arayüzü
- `DetectionAdapter` sözleşmesi
- `FakeDetectionAdapter` — seed observation ile çalışır
- `GET /detection/status`, `POST /detection/fake-run`

### Evre 5B – MediaPipe El Algılama Shell
- `MediaPipeHandAdapter` — availability kontrollü import
- Yalnızca metadata-only `point observation` üretir
- Hiçbir frame/image/video dönmez, diske yazmaz

### Evre 5C – Tek Kare Detection Pipeline
- `DetectionPipeline` — bellek-içi tek kare işleme
- `POST /detection/run-once`
- Kamera yoksa veya frame alınamazsa kontrollü sonuç döner

### Evre 5D – Local Demo Smoke Script
- `scripts/demo_smoke.py` — 10 adımlı uçtan uca API doğrulama
- Saf `urllib` — yeni bağımlılık yok
- `DEMO PASS` / `DEMO FAIL` + exit code

### Evre 6 – Moderatör Dashboard
- `app/dashboard/index.html / app.js / styles.css`
- Sistem durumu bar, zone haritası, canlı sıra paneli, event log
- Assign / Served butonları, Mock Demo, State Reset
- WebSocket + 2 saniyelik polling fallback
- Premium dark-mode tasarım

---

## Test Durumu

```
194 passed, 1 skipped
```

- 1 skip: MediaPipe synthetic frame testi (ortama bağlı, bilinçli)
- Tüm API, zone, event, queue, dashboard ve WS payload testleri yeşil
- `scripts/demo_smoke.py` → **DEMO PASS**

---

## Bilinçli Olarak Yapılmayanlar

| Özellik | Durum | Açıklama |
|---|---|---|
| YOLO / object detection | ❌ Yok | Evre 7+ |
| ByteTrack | ❌ Yok | Evre 7+ |
| Homografi / perspektif | ❌ Yok | Evre 7+ |
| Çoklu kamera | ❌ Yok | Evre 8+ |
| Canlı video stream | ❌ Yok | Privacy ilkesi |
| `/camera/frame` endpoint | ❌ Yok | Privacy ilkesi |
| `/camera/snapshot` endpoint | ❌ Yok | Privacy ilkesi |
| `/camera/stream` endpoint | ❌ Yok | Privacy ilkesi |
| Ham görüntü / video kaydı | ❌ Yok | Privacy ilkesi |
| Yüz tanıma | ❌ Yok | Privacy ilkesi |
| Kişi kimliği takibi | ❌ Yok | Privacy ilkesi |
| Dashboard auth | ❌ Yok | Evre 7+ |
| Production deploy | ❌ Yok | Evre 7+ |

---

## Bilinen Sınırlamalar

- **MediaPipe availability:** Gerçek kamera inference ortama bağlı; CI'da mock/fake adapter kullanılır.
- **Gerçek salon algılama yok:** Mock sequence ile el kaldırma simüle edilir; gerçek kamera frame'i henüz işlenmiyor.
- **Dashboard auth yok:** `/dashboard/` şu an herkese açık; production öncesi token/BasicAuth eklenmeli.
- **Development-only endpoint'ler:**
  - `POST /events/reset`
  - `POST /events/mock-detection`
  - `POST /events/mock-sequence`
  - `POST /detection/fake-run`
  - `POST /detection/run-once`
- **SQLite:** Tek node için yeterli; yüksek yük / çoklu node için PostgreSQL gerekir.

---

## Bir Sonraki Adım — Evre 7

YOLO veri seti derleme ve model eğitimi:
- `data/raw_labels/` — ham annotation çerçevesi
- `scripts/prepare_dataset.py` — YOLO format dönüştürücü
- `models/yolo/` — eğitim konfigürasyonları
- Zone hit-test pipeline'a YOLO observation entegrasyonu

---

## v1.0.0-rc1

**Tarih:** 2026-05-30  
**Durum:** Final MVP Release Candidate  
**Evre Kapsamı:** Evre 11A/11B/11C + Evre 12A/12B/12C

### Öne Çıkanlar

- Türkçe dashboard + final demo panel polish
- Canlı demo ve metadata-only queue/moderator flow
- MediaPipe hand detection shell + homography-aware mapping
- Local-only preview session akışı
- Demo report service + `/demo/*` endpoint seti
- Final demo checklist, final project audit
- Release candidate build/check/export scriptleri

### Explicit Exclusions

- Face recognition yok
- Identity tracking yok
- ByteTrack yok
- YOLO training/inference yok
- Multi-camera yok
- Raw frame/snapshot endpoint yok
- Recording yok
- Production deploy yok

---

## v1.0.0-rc2

**Tarih:** 2026-05-30  
**Durum:** Final MVP Release Candidate Refresh & Redesign  
**Evre Kapsamı:** Evre 13D + Evre 14A/14B/14C/14D + Evre 15A/15B + Evre 16A/16B/16C/16D + Evre 17A/17B + Evre 18A/18B/18C + Evre 19A

### Öne Çıkanlar

- **Saha Pilot Raporu Dashboard Entegrasyonu (Evre 19A):** Saha testlerinden elde edilen Go/No-Go kararlarının, puanların ve test detaylarının moderatör panelinde ("Saha Pilot Kararı" paneli) canlı olarak asenkron şekilde görüntülenmesi ve yenilenebilmesi.
- **Güvenli ve Kontrollü Fallback:** Rapor dosyası bulunmadığında sistemin çökmesini engelleyen `available: false` fallback yapısı.
- **Sızıntısız Rapor API'leri:** `base64`, `token`, `session_id`, `ip_address` gibi hassas verilerin sızmasını statik ve dinamik denetimlerle engelleyen API ve temizlik yapısı.
- **Gelişmiş Paketleme ve Denetim (Final Binder):** Saha kılavuzlarının, checklist'lerin ve anonim raporların `build_release_candidate.py` ve `export_presentation_package.py` ile otomatik paketlenmesi; `final_project_audit.py` ile sızıntı/privacy denetimi yapılması.
- **Anti-AI-Look Dashboard Temizliği (Evre 16D):** "AI ile yapılmış gibi" duran abartılı cam efektleri (glassmorphism), neon parlamalar, parlak gradient renk geçişleri ve aşırı gölgeler tamamen arayüzden kaldırıldı. Panel, kurumsal, ciddi ve sade bir operatör arayüzüne dönüştürüldü.
- **Açık Tema Varsayılan (Default Light Theme - Evre 16D):** Moderatör panelini modern, göz yormayan, profesyonel açık gri arka plan (`#f6f7f9`) ve temiz beyaz kartlar ile açık tema default haline getiren sade tasarım sistemi.
- **Gösterişsiz Koyu Tema (Operatör Gece Modu - Evre 16D):** Tek tıkla geçilebilen ve seçimi `localStorage` üzerinde saklayan, siyah/neon yerine ciddi koyu gri/lacivert (`#121824`) okunaklı operatör modu.
- **Split-Screen Operatör Yerleşimi (Layout - Evre 16D):** Solda Canlı Önizleme/Overlay/Hizalama, sağda Sıra/Kontroller/Yetkilendirme, altta Harita/Raporlar/Log olacak şekilde son derece düzenli, hizalı ve okunaklı üç sütunlu operatör paneli.
- **Emojilerin ve Jargonların Temizlenmesi (Evre 16D):** Tema butonlarından ve başlıklardan gereksiz emojiler temizlendi; karmaşık jargon içeren metinler yerini sade, doğrudan operatör yönergelerine bıraktı.
- **Frontend-only Canlı Görüntü Üst Katmanı (Canvas Overlay):** Canlı MJPEG akışı üzerine bounding box, merkez noktası, zone polygonu ve mapping çizim desteği.
- **Canlı Hizalama Paneli (Guided Calibration UI):** Hizalama doğrulamalarını anlık olarak operatöre sunan, numeric whitelisted koordinat verilerini kopyalamayı sağlayan panel.
- **Önizleme UX Geliştirmeleri:** Pixel-perfect pencere boyutlandırma (HiDPI/Retina uyumlu), stale data algılama ("Veri eski" uyarısı), canvas overlay'i anlık temizleyebilme ve son gözlemleri ekranda sabitleyebilme (pinning).
- **Dashboard Auth & Erişim Koruma:** Timing side-channel saldırılarına karşı `secrets.compare_digest` kullanan token tabanlı dashboard giriş kapısı.
- **Kritik Kontrol Endpoint Koruması:** Kamera, Loop, Events ve Preview Session yönetimine ait POST durum değiştiren tüm API uçlarının token/rol korumasına tabi tutulması.
- **Hafif Operatör Rol Yetkilendirmesi (Operator Roles Lite):** HTTP header üzerinden `X-RaiseTrack-Dashboard-Role: operator` doğrulaması ve unverified durumlarda kontrol butonlarının gated devre dışı kalması.
- **Tek Tuşla Final Regresyon Zinciri:** Tüm sistem regresyonlarını tek bir otomasyon betiğiyle koşturan `scripts/run_final_regression.py`.

### Explicit Exclusions (Kesinlikle Yasaklılar)

- Face recognition (Yüz tanıma) yok
- Identity tracking (Kişi kimliği takibi) yok
- Re-identification yok
- ByteTrack yok
- YOLO training/inference yok
- Multi-camera yok
- Raw frame/snapshot endpoint yok
- Recording yok
- Production deploy yok

