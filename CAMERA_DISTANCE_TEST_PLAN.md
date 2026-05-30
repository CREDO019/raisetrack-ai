# Camera Distance Test Plan - SözSıra AI / RaiseTrack AI

Bu mesafe test planı, kameranın fiziksel uzaklığına bağlı olarak el ve vücut piksel boyutlarının nasıl değiştiğini ve bu değişimlere göre sistemin el algılama sınırlarının nasıl test edileceğini tanımlar.

---

## 1. Mesafe Test Noktaları ve Kriterleri

Saha testi esnasında operatörün aşağıdaki uzaklık değerleri için kişi ve el piksel boyutlarını tahmin etmesi ve kaydetmesi gerekir:

| Test Noktası | Mesafe (m) | Tahmini Kişi Boyutu (px) | Tahmini El Boyutu (px) | Önerilen Algılama Modu | Beklenen MVP Davranışı | Başarı/Hata Kriteri (Pass/Fail) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **P1: Kürsü / Ön Sıra** | 1m - 2m | > 400px | > 50px | `near_hand_mode` | MediaPipe Hands el landmark'larını ve parmak eklemlerini kesintisiz algılar. | **Pass:** Parmak bbox stabil çizilir.<br>**Fail:** Görüntüde aşırı parlama veya kontrast kaybı. |
| **P2: Sınıf Orta Sıra** | 3m | ~300px | 30px - 50px | `near_hand_mode` | MediaPipe Hands el kutusunu algılar ama parmak eklemlerinde titreşim olabilir. | **Pass:** El kalktığında queue'ya düşer.<br>**Fail:** El kutusunun sık sık kaybolması. |
| **P3: Küçük Salon Arka** | 5m | ~200px | 20px - 30px | `mid_pose_mode` | El landmark'ları kararsızdır. Vücut omuz-bilek (Pose) analizi daha kararlıdır. | **Pass:** (MVP Fallback) Manuel veya mock tetikleyici stabil çalışır. |
| **P4: Büyük Salon Orta** | 8m | 100px - 150px | 15px - 20px | `mid_pose_mode` / `far_raised_hand_mode` | MediaPipe Hands kesinlikle landmark çıkartamaz. YOLO Raised Hand gerekir. | **Pass:** Karar servisi far/mid önerileri sunar. |
| **P5: Büyük Salon Arka** | 10m+ | < 100px | < 15px | `far_raised_hand_mode` | El landmark'ı imkansızdır. Doğrudan YOLO Raised Hand nesne tespiti gerekir. | **Pass:** Karar servisi far_raised_hand önerir. |

---

## 2. Test Noktası Ölçüm Metodu

Operatör fiziksel mesafede el tespiti yaparken şu adımları izler:
1. İlgili mesafedeki koltuğa geçip elini kaldırır.
2. Dashboard'un Canlı Hizalama Paneli'ndeki `Original Center` ve `Bbox` piksel sınırlarını izler.
3. Elin ve kişinin kapladığı tahmini piksel değerlerini test raporuna kaydeder.
4. `estimate_detection_scale.py` veya `field_readiness_score.py` araçlarını kullanarak mesafe puanlamasını gerçekleştirir.
