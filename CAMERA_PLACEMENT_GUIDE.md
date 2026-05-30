# Camera Placement Guide - SözSıra AI / RaiseTrack AI

Bu rehber, SözSıra AI sisteminin tiyatro, konferans salonu ve geniş salonlarda en yüksek algılama başarısını elde edebilmesi için kamera yerleşim, yükseklik, açı, ışık ve kalibrasyon kriterlerini açıklar.

---

## 1. Kamera Konumlandırma Stratejileri

### A. Tek Kamera Sınırları ve Çözümü (Single Wide Camera Limits)
Tek geniş açılı bir kamera tüm salonu görse bile, arka sıralardaki katılımcıların elleri görüntüde çok küçük (örneğin 10-15 piksel) kalacağı için otomatik algılama güvenilmez hale gelir. Bu durumun çözümü için şu yaklaşımlar önerilir:
- **Bölgesel (Zoning) Kamera Dağılımı:** Büyük salonlarda tek bir kamera yerine, salonu 2 veya 4 alt bölgeye bölüp her bölge için bir adet bölgesel kamera konumlandırmak.
- **iPhone / Continuity Camera Kullanımı:** Canlı demolar veya hızlı pilot kurulumlar için, yüksek kaliteli optiğe ve stabil otomatik odaklamaya sahip modern bir akıllı telefon (iPhone Continuity Camera) mükemmel bir demo aracıdır.

---

## 2. Fiziksel Kurulum Parametreleri

Kameranın fiziksel olarak konumlandırılacağı yer, algılama kalitesini doğrudan etkiler:

```
                  [Kamera] 3-4 metre yükseklik
                     / \
                    /   \  15° - 30° Eğim Açısı
                   /     \
                  /       \
  [Arka Sıra]    [Orta]   [Ön Sıra]  -->  (İzleyici Alanı)
```

1. **Yükseklik (Height):**
   - Kameranın katılımcıların kafa hizasından daha yukarıda, yaklaşık **3-4 metre** yükseklikte konumlandırılması önerilir.
   - Bu sayede ön sırada oturan kişilerin arka sıradakileri tamamen kapatması (occlusion/perdeleme) engellenir.

2. **Açı (Angle):**
   - Yatay düzleme göre **15° ila 30°** arasında aşağı doğru eğim (downward tilt) verilmelidir.
   - Çok dik açılar el kaldırma hareketinin dikey yönünü kaybettirirken, çok dar açılar perdeleme sorununa yol açar.

3. **Işıklandırma (Lighting):**
   - Katılımcıların arkasından gelen güçlü ışık kaynakları (backlight) kameranın el detaylarını kontrast farkından dolayı görememesine neden olur. Işığın izleyicilerin önünden veya üst-önünden gelmesi tercih edilmelidir.

---

## 3. Zone Kalibrasyonu ve Homografi Kuralları

- **Çözünürlük Standartı:** Canlı demo ve kalibrasyon için **720p (1280x720) @ 30 FPS** optimum akıcılık ve işlemci yükü dengesini sunar.
- **Homografi Eşleştirmesi:** Kalibrasyon noktaları seçilirken salondaki en uç 4 köşe (Sol-Ön, Sağ-Ön, Sol-Arka, Sağ-Arka) referans alınmalıdır.
- **Perspektif Düzeltme:** Homografi sayesinde kamera açılı dursa dahi, el koordinatları salonun 2D düzlemsel haritasına hatasız şekilde projekte edilir.

---

## 4. Saha Testi ve Pilot Hazırlığı

Kamera yerleşimi tamamlandıktan sonra, fiziksel kurulumun el algılama başarısını doğrulamak amacıyla mutlaka **[Saha Doğrulama Kılavuzu](file:///Users/credo/Desktop/ai_driven_spatial_visual_systems/raisetrack-ai/FIELD_VALIDATION_GUIDE.md)** kurallarını uygulayın:
- `field_validation_plan.py` ile mekân tipi test planını oluşturun.
- `field_readiness_score.py` ile farklı mesafelerdeki piksel ölçümlerini puanlayarak saha uygunluk durumunu kilit altına alın.

