# Large Hall Detection Strategy - SözSıra AI / RaiseTrack AI

Bu belge, büyük tiyatro, konferans salonu ve geniş sınıf senaryolarında el kaldırma (hand raised) algılamasının saha gerçekliklerini, teknik sınırlarını ve çözüm stratejilerini detaylandırmaktadır.

---

## 1. Fiziksel ve Teknik Saha Gerçeklikleri

Mevcut MVP sürümünde kullanılan **MediaPipe Hands** kütüphanesi yakın mesafe algılamalarda yüksek başarı ve düşük gecikme sağlarken, geniş konferans salonlarında tek geniş açı kamera kullanıldığında ciddi sınırlılıklarla karşılaşmaktadır:

1. **Piksel Çözünürlüğü Yetersizliği:**
   - MediaPipe Hands'in el landmark'larını sağlıklı çıkartabilmesi için el bölgesinin görüntü içinde en az **30x30 piksel ila 50x50 piksel** genişliğinde yer kaplaması gerekir.
   - 1080p (1920x1080) çözünürlükte, 15-20 metre uzaklıktaki bir kişinin eli genellikle **10-15 piksel** boyutuna düşer. Bu seviyede landmark çıkarımı tamamen başarısız olmaktadır.

2. **Geniş Açı Distorsiyonu:**
   - Tek bir kamera ile tüm salonu geniş açı (ultra-wide) görmek, kenarlardaki kişilerin el görüntülerinin bozulmasına (fisheye/perspective distortion) sebep olur. Bu durum algılama doğruluğunu daha da düşürür.

3. **Gürültü (Noise) ve Işık Değişimleri:**
   - Sahne ışıklandırmaları, izleyici alanının loş olması ve arka plandaki diğer hareketli nesneler el tespiti kalitesini düşürür.

---

## 2. Çok Ölçekli Algılama Stratejisi (Multi-Scale Strategy)

Büyük salonlarda güvenilir bir el kaldırma tespiti için tek bir el-landmark dedektörü yerine, mesafeye ve görsel ölçeğe göre dinamik geçiş yapan hibrit bir mimari planlanmaktadır:

```mermaid
graph TD
    A[Giriş Görüntüsü / Çözünürlük] --> B{Ölçek Değerlendirmesi}
    B -- El boyutu > 50px --> C[Near Mode: MediaPipe Hands]
    B -- Kişi boyutu 100-300px --> D[Mid Mode: Pose Wrist-over-Shoulder]
    B -- El boyutu < 30px veya Uzak --> E[Far Mode: YOLO Raised Hand]
    B -- Kamera/Veri yok --> F[Fallback Mode: Zone Only / Mock]
```

1. **Yakın Mesafe (Near Scale):**
   - *Teknoloji:* MediaPipe Hands.
   - *Kriter:* El boyutu > 50px.
   - *Uygulanabilirlik:* Konuşmacı kürsüsü, sınıf ön sıraları, yakın mesafe operatör alanı.

2. **Orta Mesafe (Mid Scale):**
   - *Teknoloji:* Pose Estimation (MediaPipe Pose / YOLO Pose).
   - *Algoritma:* Bilek noktasının omuz çizgisinin üzerine çıkıp çıkmadığının tespiti (wrist-over-shoulder heuristic). El detaylarına ihtiyaç duyulmaz.
   - *Kriter:* Kişi boyutu 100-300px.

3. **Uzak Mesafe (Far Scale):**
   - *Teknoloji:* Özel YOLO Raised Hand / Person Object Detector.
   - *Algoritma:* El ve kolun açık bir şekilde havada olduğunu doğrudan nesne tespitiyle (bounding box classification) bulan derin öğrenme modeli. El landmark'ları aranmaz.
   - *Kriter:* El boyutu < 30px.

---

## 3. Gizlilik ve Güvenlik Sınırları

Büyük salon ölçeğindeki bu yeni strateji tasarlanırken, projenin en temel direği olan **"Gizlilik Güvenceleri"** eksiksiz korunacaktır:

- **Yüz Tanıma Kesinlikle Yoktur:** Gelişmiş mesafe tespitlerinde de yüz biyometrisi asla işlenmeyecektir.
- **Kişi Kimliği (Re-Identification) Yoktur:** Salon içindeki kişilerin kimlikleri (Ad-Soyad, koltuk-kişi eşleştirmesi vb.) sistem tarafından takip edilmez. Sadece "hangi zone alanında el kaldırıldığı" bilgisi anonim koordinat mapping ile tespit edilir.
- **Raw Frame Depolanmaz:** Görüntüler yalnızca bellek üzerinde (RAM) anlık işlenir ve hemen atılır. Disk üzerine görüntü kaydı, video kaydı veya base64 iletimi yapılmaz.
- **Metadata-Only Çalışma İlkesi:** Algılama karar servisleri tamamen sayısal boyutlar (frame genişlik, yükseklik, piksel değerleri) üzerinden öneriler sunar.
