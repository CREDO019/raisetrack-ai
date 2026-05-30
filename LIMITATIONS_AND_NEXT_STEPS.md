# LIMITATIONS AND NEXT STEPS (v1.0.0-rc2)

## Bilinçli kapsam dışılar (Kesinlikle Yasaklılar)

- Bu sistem yüz tanıma yapmaz.
- Bu sistem kişi kimliği izlemez.
- Re-identification yoktur.
- Çoklu kamera desteği yoktur.
- ByteTrack entegrasyonu yoktur.
- YOLO training ve production inference yoktur.
- Production deployment bu sürümde yoktur.
- Snapshot/raw frame endpointleri yoktur.
- Base64 image response yoktur.
- Recording ve görüntü kaydı yoktur.
- Backend annotated video stream üretilmez.

## Hukuki not

Gerçek saha kullanımından önce kurumun hukuki süreci kapsamında KVKK/GDPR değerlendirmesi yapılmalıdır.

## Evre 13/14 İle Tamamlananlar

- **Guided Calibration UI:** Canlı Hizalama Paneli ve frontend canvas overlay yetenekleri başarıyla sisteme kazandırılmıştır.
- **Operator Roles Lite:** Hafif yetkilendirme ve token tabanlı kontrol korumaları tamamlanmıştır.

## Sonraki önerilen çalışmalar (Gelecek Yol Haritası)

- **Production Auth:** Veritabanlı gerçek kullanıcı yönetimi ve OAuth/OIDC entegrasyonu.
- **Zone Editor:** Harita üzerinde bölgelerin drag-and-drop / interaktif picker yöntemiyle çizilmesini sağlayan editör.
- **Real Venue Pilot:** Gerçek salon veya sınıflarda pilot kurulum ve uzun vadeli saha testleri.
- **Performance Profiling:** Jetson / JetPack ortamlarında CPU/GPU ve FPS performans metriklerinin optimize edilmesi.
