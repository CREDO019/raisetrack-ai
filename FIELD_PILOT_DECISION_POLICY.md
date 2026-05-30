# Go/No-Go Decision Policy - SözSıra AI / RaiseTrack AI

Bu belge, saha testlerinde elde edilen sayısal ölçümler üzerinden sistemin "Saha Hazırlık Durumu" ve "Go/No-Go" kararını nasıl belirlediğini açıklar.

---

## 1. Karar Seviyeleri (Readiness Levels)

Sistem, saha uygunluğunu üç seviyede derecelendirir:

1. **`READY_FOR_MVP_DEMO` (Go):**
   - Sistem, MVP demo sunumu için fiziksel olarak tamamen uygundur.
   - MediaPipe Hands yakın ve orta mesafede kararlı el tespiti yapabilir.

2. **`PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT` (Kısıtlı Go):**
   - Bazı test noktalarında el boyutu sınırda veya FPS düşüktür.
   - Kameranın fiziksel olarak zone alanlarına yaklaştırılması veya eğim açısının optimize edilmesi gerekir.

3. **`NOT_READY_USE_POSE_OR_YOLO_PLAN` (No-Go):**
   - Saha el boyutları (<30px) veya isabet oranları çok düşüktür.
   - Mevcut el dedektörüyle otomatik algılama kararsız kalacaktır. İkinci evre (YOLO / Pose) planları uygulanmalıdır.

---

## 2. Karar Kriterleri ve Kuralları

Karar motoru (`field_readiness_score.py` ve `export_field_pilot_report.py`), sayısal metrikleri aşağıdaki kurallarla değerlendirir:

- **MVP Hazırlık Koşulu:**
  - Yakın (`P1`) ve Orta (`P2`) test noktalarındaki el kaldırıldığında sıraya düşme başarısı (`queue_hit`) `true` ise sistem otomatik olarak en az `PARTIAL_READY` durumundadır.
  - Eğer `P1` ve `P2` noktalarında `queue_hit` ve `zone_hit` tamamen `true` ise ve el boyutu `>= 50px` ise `READY_FOR_MVP_DEMO` kararı verilir.

- **Uzak Mesafe Sınırı (MediaPipe Limit):**
  - Uzak test noktasında (`P3`) el boyutu **< 30px** ise bu durum raporda otomatik olarak **"MediaPipe Sınır Engeli"** şeklinde etiketlenir ve YOLO/Pose alternatifleri tavsiye edilir.

- **Kamera / Akıcılık Performansı:**
  - Ölçülen canlı önizleme hızı **< 10 FPS** ise sistemde ağır gecikme yaşanacağından durum `NOT_READY` seviyesine çekilebilir veya ciddi performans uyarısı basılır.

- **Gizlilik Engeli (Absolute Blocker):**
  - Aşağıdaki gizlilik alanlarından herhangi biri `false` veya eksik ise, rapor üretimi anında **FAIL** (Hata) verir ve kurulum **No-Go** olarak kilitlenir:
    - `privacy_confirmed`
    - `no_recording_confirmed`
    - `no_identity_tracking_confirmed`
