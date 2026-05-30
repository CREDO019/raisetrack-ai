# PROJECT FINAL SUMMARY (v1.0.0-rc2)

## Proje amacı

RaiseTrack AI, toplu konuşma ortamlarında söz isteme akışını anonim ve izlenebilir biçimde yönetmek için geliştirilen metadata-only bir MVP sistemidir.

## Hedef kullanım alanları

- Sınıf içi söz hakkı yönetimi
- Konferans ve seminer moderasyonu
- Belediye meclisi benzeri sıralı konuşma akışları
- Eğitim ve demo ortamları

## Ana modüller

- CameraService
- DetectionPipeline
- ZoneService
- EventStateMachine
- QueueService
- CalibrationService
- HomographyService
- PreviewSessionService
- PreviewAuditService
- DemoReportService
- DashboardAuthService

## Backend mimarisi

FastAPI tabanlı servis mimarisi kullanılır. Her modül ayrı sorumluluğa sahiptir ve uygulama state üzerinden birbirine bağlanır. API katmanı metadata-only sözleşmeyi koruyacak şekilde tasarlanmıştır.

## Dashboard

Türkçe dashboard; sistem durumu, queue, zone haritası, işlem günlüğü, kalibrasyon/homografi paneli, Canlı Hizalama Paneli, Dashboard Auth erişim durumu paneli ve demo report paneli içerir. Canlı MJPEG önizlemesi canvas overlay ile transient çizim sunar; diske/API yanıtlarına ham görüntü kaydedilmez veya taşınmaz.

## Detection pipeline

Pipeline, observation verisini zone hit-test ve state machine akışına taşır. Sonuçta queue item'ları oluşturulur ve moderatör aksiyonları (assign/served) desteklenir.

## Calibration / homography

Homography ile farklı coordinate-space geçişi desteklenir. Zincir: `original -> scale -> homography -> zone hit-test -> event/queue`. Homography hazır değilse kontrollü fallback davranışı korunur.

## Privacy / security

- Yüz tanıma yok, kişi kimliği takibi yok.
- Raw frame/snapshot/stream endpointleri yok.
- Recording/video kaydı yok.
- Demo raporları anonim metadata-only.
- Preview erişimi kısa ömürlü session ticket'lar ile local-only çalışır.
- Dashboard kontrol endpointleri token yetkilendirmesi (`DashboardAuthService`) ve hafif operatör rol denetimi (Operator Roles Lite) ile isteğe bağlı korunur.
- Şifre ve hassas kimlik bilgileri API yanıtlarına veya günlüklere asla yazılmaz (Leak prevention).

## Test güvencesi

Pytest regresyon seti, statik dashboard kontrolleri, otomatik test araçları (`check_dashboard_auth.py` vb.) ve tek zincir regresyon betiği (`run_final_regression.py`) ile release candidate sözleşmesi doğrulanır.

## Sonuç

Proje, sunum ve teslimat için `v1.0.0-rc2` release candidate seviyesine ulaşmış; teknik olarak çalışan, test ile doğrulanan ve gizlilik çizgisi açık bir MVP ortaya koymuştur.
