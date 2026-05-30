# Field Validation Guide - SözSıra AI / RaiseTrack AI

Bu kılavuz, SözSıra AI sisteminin gerçek salon veya sınıf ortamına kurulmadan önce operatörün kamera yerleşimi, algılama ölçeği, zone kalibrasyonu ve demo uygunluğunu fiziksel olarak ölçebilmesi ve test edebilmesi için hazırlanmıştır.

---

## 1. Gizlilik Güvenceleri ve Sınırları

Saha testleri yürütülürken aşağıdaki güvenlik kuralları eksiksiz uygulanmalıdır:
- **Görüntü/Video Kaydı Yapılmaz:** Testler sırasında hiçbir kamera karesi diske kaydedilmez veya harici sunuculara aktarılmaz.
- **Yüz Tanıma ve Kişisel Veri Toplama Yoktur:** Katılımcıların yüzleri biyometrik olarak işlenmez ve kişisel kimlik tespiti yapılmaz.
- **Anonim Metadata Çalışması:** Test süreci yalnızca sayısal koordinat haritalamaları, piksel boyutlandırmaları ve operatörün gözlemleri üzerinden yürütülür.

---

## 2. Test Öncesi Kurulum ve Hazırlık

Saha testlerine başlamadan önce aşağıdaki adımları tamamlayın:
1. **Kamera Montajı:** Kamerayı sahneyi görecek şekilde 3-4 metre yükseklikte konumlandırın.
2. **Kablo & Bağlantı Kontrolü:** Gecikmeyi minimize etmek amacıyla iPhone Continuity Camera veya USB webcam bağlantısını kablolu olarak yapın.
3. **Çözünürlük Seti:** Kamera çözünürlüğünü **720p (1280x720) @ 30 FPS** olarak ayarlayın.

---

## 3. Doğrulama Akışları

### A. Işık ve Kontrast Kontrolü
- Katılımcıların arkasından gelen doğrudan güneş ışığı veya spot lambası (backlight) el detaylarını karartır. Işığın izleyici alanına homojen ve ön-üst açılardan gelmesini sağlayın.

### B. Yakın/Orta/Uzak Test Noktaları
- Salon içinde ön sıra (yakın), orta sıra (orta) ve arka sıra (uzak) olacak şekilde en az 3 adet test noktası belirleyin.
- Her noktada el kaldırma simülasyonu yaparak elin görüntüdeki yaklaşık piksel boyutunu (`estimate_detection_scale.py` yardımıyla) hesaplayın.

### C. Zone Hit ve Queue Doğrulama
- Canlı demo döngüsünü başlatın.
- Test noktalarında el kaldırıldığında dashboard üzerindeki **Bölge Haritası**'nda doğru zone hücresinin yandığını (hit-test) doğrulayın.
- Söz Sırası paneline (`queue`) ilgili talebin düştüğünü ve operatörün `assign` / `served` akışının eksiksiz çalıştığını gözlemleyin.

---

## 4. Başarı Kriterleri ve Başarısızlık Durumları

### Başarı Kriterleri (Pass Criteria):
- Yakın ve orta mesafedeki el pikselleri **>= 30px** seviyesindedir.
- El kaldırıldığında zone hit başarısı %90'ın üzerindedir.
- Söz sırası akışı gecikmesiz çalışmaktadır.
- Tüm raw legacy endpoints (`/camera/frame` vb.) strictly 404 dönmektedir.

### Başarısızlık Durumları (Fail Criteria):
- Uzak mesafede el boyutunun **< 30px** kalması ve MediaPipe landmark tespiti yapamaması.
- Zone poligon hizalamalarının kayması.
- Önizleme FPS değerinin 10'un altına düşmesi.
- Işık yetersizliğinden ötürü parmakların ayırt edilememesi.

*Büyük salon başarısızlık durumunda YOLO Raised Hand veya Pose Estimation modelleri plan seviyesinde alternatif olarak önerilir.*
