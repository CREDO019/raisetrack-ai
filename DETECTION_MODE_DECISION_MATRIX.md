# Detection Mode Decision Matrix - SözSıra AI / RaiseTrack AI

Bu belge, SözSıra AI sisteminin el ve kişi boyutlarına göre en uygun algılama modunu nasıl seçtiğini gösteren kural ve karar matrisini içerir.

---

## 1. Karar Matrisi Tablosu

Sistem, kamera görüntüsünün çözünürlüğüne ve içindeki kişi/el piksel boyutlarına göre dinamik olarak en kararlı modu önerir:

| Kullanım Senaryosu | Kişi Boyutu (px) | El Boyutu (px) | Önerilen Algılama Modu | Öneri Nedeni | MVP Uygunluğu |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Masa Başı / Yakın Demo** | > 300px | > 50px | `near_hand_mode` | El ve parmak landmark'ları net seçilebilir durumdadır. | **Tam Uyumlu** (MediaPipe Hands) |
| **Sınıf Ön Sıra / Yakın Alan** | > 300px | 30px - 50px | `near_hand_mode` | Parmaklar sınırlı da olsa MediaPipe Hands için yeterli piksele sahiptir. | **Uyumlu** (MediaPipe Hands) |
| **Sınıf Arka / Küçük Salon** | 100px - 300px | 20px - 30px | `mid_pose_mode` | El landmark'ları gürültülüdür. Bilek-omuz iskelet ilişkisi daha kararlıdır. | **Plan Aşamasında** (Pose Estimation) |
| **Büyük Salon Orta/Arka Sıra** | < 100px | < 20px | `far_raised_hand_mode` | El landmark'ı çıkarılamaz. Doğrudan YOLO Raised Hand nesne tespiti gerekir. | **Plan Aşamasında** (YOLO Raised Hand) |
| **Kamera Bağlantı Yok / Test** | Belirsiz | Belirsiz | `zone_only_mode` | Görüntü kaynağı yok veya manuel/mock mod devrede. | **Tam Uyumlu** (Mock/Fallback) |

---

## 2. Karar Algoritması Mantığı

`DetectionModeService` bu karar matrisini aşağıdaki öncelik sırasına göre işletir:

1. **El Piksel Boyutu Önceliği:**
   - Eğer `hand_size_px` parametresi verilmişse ve **30 pikselden küçükse**, el landmark tespiti kesinlikle başarısız olacağı için doğrudan `far_raised_hand_mode` önerilir.
   - Eğer `hand_size_px` **50 pikselden büyükse** veya `person_height_px` **300 pikselden büyükse**, en hassas el algılamayı sağlayan `near_hand_mode` önerilir.

2. **Kişi Piksel Boyutu Önceliği:**
   - Eğer `person_height_px` **100 ile 300 piksel arasında** ise, el küçük ama vücut yapısı net olduğu için `mid_pose_mode` (iskelet tabanlı) önerilir.

3. **Mekân Tipi (Venue Type) & Uzaklık Fallback:**
   - Eğer piksel boyutları belirsizse ama `camera_distance_level` "far" veya `venue_type` "hall" (salon) ise sistem otomatik olarak uzak mesafe stratejisini (`far_raised_hand_mode`) önerir.
