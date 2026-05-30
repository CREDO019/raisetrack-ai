# Field Pilot Report Guide - SözSıra AI / RaiseTrack AI

Bu kılavuz, saha doğrulama testi sonrası toplanan verilerin pilot raporuna dönüştürülme sürecini açıklar.

---

## 1. Rapor Yapılandırması (JSON) Nasıl Doldurulur?

Saha testi bitiminde `configs/venue_test_report.example.json` dosyası kopyalanarak gerçek test verileriyle doldurulur.

### Toplanması Zorunlu Alanlar:
- `venue_type`: Mekân türü (`classroom_or_small_hall` vb.)
- `test_date`: YYYY-MM-DD formatında test tarihi.
- `camera_device`: Kullanılan kamera modeli ve OpenCV index'i.
- `measured_preview_fps`: Ölçülen gerçek önizleme FPS hızı.
- `privacy_confirmed`: `true` (Gizlilik doğrulandı).
- `no_recording_confirmed`: `true` (Görüntü kaydı yok).
- `no_identity_tracking_confirmed`: `true` (Kişi/yüz takibi yok).
- `test_points`: Her test noktası (`P1_near`, `P2_mid`, `P3_far`) için mesafe, kişi/el piksel yükseklikleri, zone ve queue hit durumları.

### Kesinlikle Toplanmayacak Yasaklı Alanlar:
- Gerçek kişi adları, unvanlar veya koltuk-isim eşleşmeleri.
- Kamera kareleri (frame), resim yolları veya base64 görüntü verileri.
- Token şifreleri, session ID'ler veya IP adresleri.

---

## 2. Rapor Üretimi ve Doğrulama

Saha raporunu dışa aktarmak ve doğruluk/güvenlik kontrollerinden geçirmek için aşağıdaki komutlar kullanılır:

### Markdown Rapor Üretimi:
```bash
python3.11 scripts/export_field_pilot_report.py \
  --input configs/venue_test_report.example.json \
  --output reports/field/field_pilot_report.md \
  --format markdown
```

### JSON Rapor Üretimi:
```bash
python3.11 scripts/export_field_pilot_report.py \
  --input configs/venue_test_report.example.json \
  --output reports/field/field_pilot_report.json \
  --format json
```

### Rapor Güvenlik ve Go/No-Go Denetimi:
```bash
python3.11 scripts/check_field_pilot_report.py --path reports/field/field_pilot_report.md
```
Bu araç, raporda sızıntı yapabilecek yasaklı kelime ya da kişisel veri bulunup bulunmadığını kontrol eder.

---

## 3. Dashboard / Panel Entegrasyonu

Evre 19A ile birlikte, üretilen pilot raporları moderatör panelinde canlı olarak görüntülenebilir hale getirilmiştir.
- **Saha Pilot Kararı Kartı:** Dashboard'un sağ panelinde yer alır. Rapor yüklendiğinde otomatik olarak kararı, puanı ve kritik uyarıları gösterir.
- **Canlı Güncelleme:** Operatör, paneldeki "Yenile" butonuna tıklayarak en son rapor durumunu çeker.
- **Özet JSON Görünümü:** "Rapor Özetini Göster" butonu ile sızıntısız şekilde temizlenmiş özet verileri tarayıcıda görüntülenebilir.
- **Controlled Fallback:** Eğer rapor dosyası mevcut değilse sistem çökmez, bunun yerine panel üzerinde "Saha pilot raporu bulunamadı" uyarısı verilir.

