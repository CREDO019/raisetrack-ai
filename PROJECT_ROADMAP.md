# Project Roadmap

## Evre 0: Temel İskelet

- FastAPI uygulama iskeleti.
- Modüler servis katmanları.
- JSON tabanlı örnek zone tanımı.
- Metadata-only storage ve health endpoint.
- Gerçek kamera açmadan çalışan güvenli servis sınırları.

## Evre 1: Kamera Servisinin Güvenli Eklenmesi

- Kamera servisinde kontrollü başlatma/durdurma akışı.
- Kamera yokken çökmeden durum döndürme.
- Frame işleme için sadece bellek içi akış politikası.

## Evre 2: Zone / Polygon Sistemi

- Venue ve camera bazlı zone dosyası.
- Polygon doğrulama ve hit-test servisleri.
- Zone endpointlerinin test kapsamı.

## Evre 3: Event State Machine

- CANDIDATE -> ACTIVE_REQUEST zaman doğrulaması.
- Zone bazlı bağımsız sayaç ve cooldown davranışı.
- Deterministik state snapshot üretimi.

## Evre 4: Mock Detection ile Uçtan Uca Test

- Kamera olmadan detection simülasyonu.
- API üzerinden temporal event akış doğrulaması.
- Queue ve state summary entegrasyon testleri.

## Evre 5: MediaPipe Tabanlı İlk El Algılama

- Tek kamera üzerinde ilk hand candidate üretimi.
- Candidate confidence ve frame stabilitesi ölçümü.
- Yanlış pozitif azaltımı için temel filtreler.

## Evre 6: Dashboard Canlı Sıra Paneli

- Moderatör için canlı active queue görünümü.
- Zone sayaçları ve event geçmişi.
- WebSocket tabanlı metadata-only güncellemeler.

## Evre 7: YOLO Veri Seti ve Model Eğitimi

- Domain veri seti hazırlığı.
- Eğitim/validasyon pipeline kurulumu.
- El/koltuk etkileşimi için model kalite ölçümü.

## Evre 8: YOLO + ByteTrack Ciddi MVP

- Detection + tracking entegrasyonu.
- Kalabalık sahnelerde süreklilik ve ID stabilitesi.
- Performans/doğruluk dengesi optimizasyonu.

## Evre 9: Homografi ve Koltuk Eşleme

- Kamera görüntüsünden ortak plan eşlemesi.
- Zone/seat koordinat dönüşümleri.
- Farklı açı farklarında doğrulama testleri.

## Evre 10: Çoklu Kamera ve Deduplication

- Çoklu kamera event birleştirme.
- Aynı el kaldırmanın tekrar sayılmasını önleme.
- Kamera bazlı hata toleransı.

## Evre 11: Edge Deployment

- Edge cihazlarda servis paketleme.
- Kaynak yönetimi ve watchdog senaryoları.
- Saha için operasyonel izlenebilirlik.

## Evre 12: Saha Testi ve Ürünleşme

- Pilot kurulumlar ve kullanıcı geri bildirimi.
- Operasyon runbook ve destek süreçleri.
- Ürün seviyesinde sürümleme ve rollout planı.

## Sürekli İlkeler

- Yüz tanıma yok.
- Kişi kimliği yok.
- Video kaydı yok.
- Ham görüntü diske yazılmaz.
- Sadece anonim zone/seat event metadata.
