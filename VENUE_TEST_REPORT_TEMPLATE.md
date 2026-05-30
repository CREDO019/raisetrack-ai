# Venue Test Report Template - SözSıra AI / RaiseTrack AI

Bu rapor şablonu, gerçekleştirilen saha testleri sonrasında operatör tarafından doldurulacak anonim belgedir. Kesinlikle kişisel veri, yüz biyometrisi veya katılımcı kimliği içermez.

---

## 1. Genel Kurulum Bilgileri
- **Mekân Adı / Venue Name:** [Örn: Konferans Salonu A / Sınıf 102]
- **Test Tarihi / Date:** [YYYY-MM-DD]
- **Kamera Cihazı / Camera Device:** [Örn: iPhone 14 Pro continuity camera / Logi C920]
- **Çözünürlük ve FPS / Resolution/FPS:** [Örn: 1280x720 @ 30 FPS]
- **Işık Durumu / Lighting Condition:** [Örn: Homojen üst aydınlatma / Kısmi backlight / Loş ışık]

---

## 2. Mesafe Ölçüm ve Tespit Verileri

Her test noktası için yapılan piksel ve algılama sonuçlarını aşağıya kaydedin:

| Test Noktası | Mesafe (m) | Tahmini Kişi Boyutu (px) | Tahmini El Boyutu (px) | Önerilen Algılama Modu | Canlı Algılama Başarısı (Evet/Hayır) | Queue Yansıması (Başarılı/Hatalı) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **P1: Yakın** | | | | | | |
| **P2: Orta** | | | | | | |
| **P3: Uzak** | | | | | | |

---

## 3. Saha Karar ve Uygunluk Durumu
- **Önerilen Algılama Modu:** [near_hand_mode / mid_pose_mode / far_raised_hand_mode]
- **Saha Uygunluk Skoru:** [0 - 100 arası]
- **Saha Uygunluk Seviyesi:** [READY_FOR_MVP_DEMO / PARTIAL_READY / NOT_READY]

---

## 4. Tespit ve Sınırlılıklar
- **Fiziksel Sınırlılıklar:** [Örn: Arka sıralarda el < 25px kaldığı için MediaPipe Hands landmark algılayamadı.]
- **Gizlilik Beyanı / Privacy Confirmation:**
  - [ ] Testler sırasında hiçbir yüz tanıma, kişi kimliği veya kişisel veri toplanmamıştır.
  - [ ] Hiçbir görüntü ya da video diske veya buluta kaydedilmemiştir.
- **Sonraki Adımlar / Next Action:** [Örn: Kamera açısı eğilerek ön sıralardaki el pikselleri büyütülecek / Arka sıralar için YOLO planı devreye alınacak.]

---

## 5. Otomatik Raporlama ve Karar Paketi

Saha ölçümleri tamamlandıktan sonra, bu şablonu manuel doldurmak yerine **[Örnek Test Raporu Yapılandırmasını](file:///Users/credo/Desktop/ai_driven_spatial_visual_systems/raisetrack-ai/configs/venue_test_report.example.json)** kullanarak verileri kaydedip otomatik rapor üretebilirsiniz:
- Markdown ve JSON rapor üretmek için: `export_field_pilot_report.py`
- Raporu güvenlik ve Go/No-Go kriterlerine göre denetlemek için: `check_field_pilot_report.py`
- Daha detaylı bilgi için: `FIELD_PILOT_REPORT_GUIDE.md`

