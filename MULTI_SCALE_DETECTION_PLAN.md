# Multi-Scale Detection Plan - SözSıra AI / RaiseTrack AI

Bu plan, SözSıra AI sisteminin el kaldırma eylemlerini farklı uzaklıklardan ve fiziksel çözünürlüklerden algılayabilmesini sağlayacak hibrit tespit mimarisinin detaylarını tanımlar.

---

## 1. Algılama Modları Karşılaştırma Matrisi

Aşağıdaki tablo, çok ölçekli mimaride tasarlanan modların teknik detaylarını ve MVP/Production durumlarını karşılaştırmaktadır:

| Mod Adı | Hedef Mesafe | Avantajları | Dezavantajları | Gerekli Veri Seti | Gizlilik (Privacy) Riski | MVP Durumu |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **near_hand_mode** (MediaPipe Hands) | 0.5 - 3 metre | - Milimetrik parmak takibi<br>- Yüksek doğruluk<br>- Sıfır model eğitim maliyeti | - Uzak mesafede çalışmaz<br>- El küçük kaldığında landmark çıkaramaz | Gerek yok (Hazır model) | Düşük (Yalnızca el iskeleti tespiti) | **Aktif (Mevcut)** |
| **mid_pose_mode** (Pose Estimation) | 3 - 8 metre | - El detayına gerek duymaz<br>- Vücut omuz/eklem noktalarıyla çalışır | - Kişinin vücudunun büyük kısmının görünmesi gerekir | Gerek yok (Standard pose modelleri COCO) | Düşük (Anonim iskelet koordinatı) | **Plan Aşamasında** |
| **far_raised_hand_mode** (YOLO Raised Hand) | 8 - 25 metre | - Çok uzak mesafelerden tespit<br>- Düşük çözünürlüklü el tespiti | - Özel eğitim gerektirir<br>- Parmak detaylarını ayırt edemez | ~1000+ el kaldırma görüntüsü (etiketli) | Düşük (Yalnızca bbox koordinatı) | **Plan Aşamasında** |
| **zone_only_mode** (Manuel/Mock Fallback) | Herhangi | - Sıfır işlemci/kamera yükü<br>- Hatasız kararlılık | - Canlı video tabanlı otomatik algılama yapmaz | Gerek yok | Yok (Sadece zone_id metadata) | **Aktif (Mevcut)** |
| **multi_camera_mode** (Çoklu Kamera) | Geniş Salonlar | - Kör nokta kalmaz<br>- Her bölge yakın mesafeden görülür | - Yüksek donanım maliyeti<br>- Senkronizasyon yükü | Kalibrasyon ve koordinat haritalama | Düşük (Metadata birleştirme) | **İlerideki Plan** |

---

## 2. Mimari Entegrasyon Arayüzü (Adapter Pattern)

Mevcut `DetectionAdapter` arayüzümüz, yeni modların gelecekte sisteme kolayca entegre edilmesini sağlayacak şekilde tasarlanmıştır. `DetectionModeService` bu modların hangisinin kullanılacağını dinamik olarak önermekle yükümlüdür.

Gelecekte Pose veya YOLO tabanlı bir adaptör eklendiğinde, `app/services/detection_adapter.py` altındaki abstract base class'ı extend etmesi yeterli olacaktır:

```python
# Gelecekteki Pose/YOLO adaptör yapısı taslağı:
class PoseDetectionAdapter(DetectionAdapter):
    def process_frame(self, frame, observed_at=None):
        # 1. Run pose inference
        # 2. Extract wrist & shoulder coordinates
        # 3. Apply wrist-over-shoulder heuristic
        # 4. Return DetectionObservation objects
        pass
```

Bu sayede, `app/services/detection_pipeline.py` üzerindeki ana iş akışı ve dashboard'a gönderilen JSON yapısı değişmeden korunacaktır.
