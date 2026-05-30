# RaiseTrack AI – Privacy Checklist

**Sürüm:** v0.6-dashboard-mvp  
**Son güncelleme:** 2026-05-24  
**Referans:** [PRIVACY_PRINCIPLES.md](./PRIVACY_PRINCIPLES.md)

Bu checklist, her release öncesinde gözden geçirilmeli ve işaretlenmelidir.

---

## Kamera & Görüntü

- [x] **Yüz tanıma yoktur** — sistem hiçbir biyometrik tanımlama yapmaz
- [x] **Kişi kimliği takibi yoktur** — bireyler arası ilişkilendirme yapılmaz
- [x] **Video kaydı yoktur** — kamera frame'leri diske yazılmaz
- [x] **Frame API endpoint'i yoktur** — `/camera/frame` 404 döner
- [x] **Snapshot API endpoint'i yoktur** — `/camera/snapshot` 404 döner
- [x] **Stream API endpoint'i yoktur** — `/camera/stream` 404 döner
- [x] **`read_frame()` yalnızca bellek-içidir** — API response'larında frame dönülmez
- [x] **Camera smoke script raw media beklemez** — `frame`, `image`, `video`, `base64` alanı görürse FAIL verir
- [x] **Camera smoke script raw endpoint çağırmaz** — `/camera/frame`, `/camera/snapshot`, `/camera/stream` kullanılmaz
- [x] **Camera loop response metadata-only'dir** — loop status/tick response'ları frame/image/video/base64 üretmez
- [x] **Loop raw endpoint sağlamaz** — `/loop/frame`, `/loop/snapshot`, `/loop/stream` endpointleri yoktur
- [x] **Loop WebSocket payload metadata-only'dir** — `loop_update` yalnızca loop/event/queue metadata taşır
- [x] **Local camera probe görüntü kaydetmez/göstermez** — OpenCV probe sadece source/open/read/size metadata yazdırır
- [x] **Camera source diagnostics görüntü kaydetmez/göstermez** — yalnızca source, read timing, brightness/variance ve heuristic metadata raporlar
- [x] **MediaPipe hand debug görüntü kaydetmez/göstermez** — yalnızca sample, observation count, reason, confidence ve x/y metadata raporlar
- [x] **Debug scriptleri raw media üretmez** — frame/image/video/base64/screenshot çıktısı yoktur
- [x] **Coordinate mapping raw frame gerektirmez** — yalnızca numeric point ve coordinate-space metadata kullanır
- [x] **Zone alignment debug görüntü kaydetmez/göstermez** — mapped point ve opsiyonel hit-test metadata raporlar
- [x] **Live test zone yalnızca geometry JSON üretir** — görüntü, video veya kişi verisi içermez
- [x] **Türkçe dashboard görüntü/video göstermez** — canlı demo paneli yalnızca kontrol ve metadata sunar
- [x] **iPhone kamera sadece input source olarak kullanılır** — iPhone görüntüsü kaydedilmez veya gösterilmez
- [x] **Stabil live demo zone yalnızca geometry metadata JSON üretir**
- [x] **Dashboard raw frame/snapshot/stream endpoint çağırmaz**
- [x] **Live test checklist raw endpointleri yalnızca 404 doğrulamak için çağırır**
- [x] **Live test sırasında dashboard metadata-only kalır** — görüntü/video render edilmez
- [x] **Canlı demo başlatıcı görüntü kaydetmez** — `start_live_demo.py` yalnızca env/config/zone hazırlığı yapar
- [x] **Operatör checklist raw endpointleri yalnızca 404 doğrulamak için kontrol eder**
- [x] **Canlı demo başlatıcı metadata-only akışı hazırlar** — frame okumaz, görüntü göstermez, video kaydetmez
- [x] **Media preview varsayılan kapalıdır** — `RAISETRACK_MEDIA_PREVIEW_ENABLED=false`
- [x] **Recording varsayılan yasaktır** — preview policy kayıt izni vermez
- [x] **Snapshot varsayılan yasaktır** — `/camera/snapshot` hâlâ 404 döner
- [x] **Stream varsayılan yasaktır** — `/camera/stream` hâlâ 404 döner
- [x] **Raw kamera endpointleri varsayılan 404'tür**
- [x] **Yüz tanıma ve kişi kimliği media preview kapsamı dışındadır**
- [x] **Preview threat model hazır** — `PREVIEW_THREAT_MODEL.md` tehdit modeli ve azaltımları belgeler
- [x] **Operatör onayı hazır** — `PREVIEW_OPERATOR_CONSENT.md` operatör sorumluluk checklist'ini tanımlar
- [x] **Audit policy frame/base64 loglamaz** — `PREVIEW_AUDIT_POLICY.md` metadata-only audit sözleşmesi
- [x] **Preview config default kapalı** — `configs/media_preview.example.json` tüm alanlar güvenli varsayılan
- [x] **Production preview default yasak** — `production_allowed=false` config sözleşmesinde

## Dashboard & Frontend

- [x] **Dashboard raw medya göstermez** — `<video>` veya base64 blob kullanılmaz; local-only preview yalnızca session ticket ile MJPEG `<img>` kullanır
- [x] **`app.js` frame/image/video/base64 response alanı erişmez**
- [x] **`app.js` yasak endpoint çağırmaz** (`/camera/frame`, `/camera/snapshot`, `/camera/stream`)
- [x] **Dashboard metadata-only çalışır** — yalnızca `zone_id`, `state`, `event_type`, `confidence` gibi anonim alanlar gösterilir
- [x] **Dashboard preview handshake token değerini loglamaz** — console veya Event Log'a token şifresi yazılmaz
- [x] **Dashboard handshake testi görüntü açmaz** — `/media-preview/handshake` araması görüntüsüz çalışır
- [x] **Preview handshake sonucu metadata-only gösterilir** — Türkçe reason mapper ile yalnızca durum döner

## WebSocket

- [x] **WebSocket payload metadata-only'dir** — `{type, source, event, queue}` formatında
- [x] **Payload'da `frame`, `image`, `video`, `base64`, `snapshot`, `stream` alanı yoktur**
- [x] **`connected` mesajında `privacy_mode: metadata_only` belirtilir**

## Event & Queue Verisi

- [x] **Event payload zone_id bazlıdır** — bireysel kişi bilgisi içermez
- [x] **Queue item'ları anonim** — `zone_id`, `state`, `raise_count`, `duration_ms`, `confidence` — kişi adı / ID yok
- [x] **SQLite'a yalnızca event metadata yazılır** — görüntü, ses veya biyometrik veri kaydedilmez

## Development-Only Endpoint'ler

- [x] **`POST /events/reset`** development-only olarak işaretli — production'da kaldırılmalı
- [x] **`POST /events/mock-detection`** development-only — gerçek salon kullanımında devre dışı bırakılmalı
- [x] **`POST /events/mock-sequence`** development-only — gerçek salon kullanımında devre dışı bırakılmalı
- [x] **`POST /detection/fake-run`** development-only
- [x] **`POST /detection/run-once`** MVP test amaçlı — continuous pipeline değil

## Test Güvenceleri

- [x] **`test_dashboard_static.py`** — JS ve HTML'de yasak endpoint referansı olmadığını doğrular
- [x] **`test_websocket_payload.py`** — WS payload'ında yasak alanların bulunmadığını doğrular
- [x] **`test_release_contract.py`** — release dosyalarında privacy beyanlarının varlığını doğrular

---

## Gelecek Sürümler İçin Açık Kalemler

- [x] **Dashboard auth** — Evre 14A/14B kapsamında token ve local-only tabanlı erişim koruması eklendi
- [ ] **Rate limiting** — mock/reset endpoint'lerinde production'da rate limit uygulanmalı
- [ ] **Audit log** — kim hangi zaman assign/served yaptı kaydı (anonim session bazlı, kişi kimliği olmadan)
- [ ] **GDPR/KVKK uyumluluk değerlendirmesi** — gerçek salon kullanımı öncesinde hukuki inceleme
- [ ] **Security headers** — `Content-Security-Policy`, `X-Frame-Options`, `Referrer-Policy`

---

## Evre 9D – Dashboard Local Preview Viewer (Session Ticket)

- [x] **Preview token URL query'ye yazılmaz** — token asla `?token=` veya `&token=` URL parametresi olarak kullanılmaz
- [x] **Dashboard preview session kısa ömürlüdür** — `PreviewSessionService` varsayılan TTL 120 saniye; sadece local kalibrasyon için
- [x] **Preview session memory-only tutulur** — `PreviewSessionService` disk yazımı yapmaz, veritabanı kaydı yoktur
- [x] **Önizleme durdurulunca img src temizlenir** — `handleStopPreview()` `previewLiveImg.src = ""` çağırır ve browser bağlantıyı keser
- [x] **Recording/snapshot/base64 önizleme akışında yoktur** — MJPEG generator sadece memory-içi JPEG byte'ları üretir
- [x] **session_id gerçek preview token değildir** — `secrets.token_urlsafe(32)` ile üretilen ayrı bir bilet
- [x] **session_id log'a maskeli yazılır** — sadece ilk 8 karakter `maskeli…` olarak event log'a gönderilir
- [x] **Token response'a asla yazılmaz** — `POST /media-preview/session` yanıtı sadece `session_id`, TTL ve privacy_mode içerir
- [x] **session_id client_host'a bağlıdır** — farklı IP'den aynı session_id geçersiz sayılır
- [x] **Dashboard video tag kullanmaz** — `<img>` tag ile MJPEG stream gösterilir; `<video>` tag yoktur

## Evre 9E – Preview Session Lifecycle, Refresh, Revoke & Audit Metadata

- [x] **Session token değeri loglanmaz** — denetim loglarında veya API yanıtlarında asla gerçek token bulunmaz
- [x] **Session ID maskeli tutulur** — denetim loglarında ve listelerde session_id ilk 8 karakter + "…" olarak maskelenir
- [x] **İstemci IP normalizasyonu** — istemci IP'leri denetim loglarında 'local' veya 'non-local' olarak normalize edilir, tam IP saklanmaz
- [x] **Circular buffer sınırı** — denetim logları bellek-içidir (memory-only) ve maksimum 200 event ile sınırlı dairesel tamponda tutulur
- [x] **Oturum verisi ve log disk yazımı yoktur** — audit logları ve oturum durumları diske veya veritabanına yazılmaz, memory-only çalışır
- [x] **Facial recognition / re-id yoktur** — oturum veya denetim loglarında hiçbir biyometrik, yüz tanıma veya kişi kimliği verisi işlenmez

## Evre 10A – Calibration Metadata Katmanı

- [x] **Kalibrasyon noktaları kişi/kimlik/yüz içermez**
- [x] **Kalibrasyon debug görüntü döndürmez**
- [x] **Homografi bu evrede aktif değildir**
- [x] **Raw media endpointleri kapalıdır**

## Evre 10B/10C – Homography Matrix Computation

- [x] **Homografi yalnızca numeric point mapping içindir.**
- [x] **Homografi kişi/yüz/kimlik takibi yapmaz.**
- [x] **Homografi scriptleri görüntü/frame/base64 üretmez.**
- [x] **Homografi matrix numeric metadata’dır.**
- [x] **Production homografi default kapalıdır.**

## Evre 10D/10E – Homography-Aware Detection Pipeline

- [x] **Detection pipeline homografi mapping yalnızca numeric point metadata kullanır.**
- [x] **Pipeline homografi kişi takibi yapmaz.**
- [x] **Mapping chain frame/image/video/base64 içermez.**
- [x] **Homography pipeline smoke script raw endpoint çağırmaz.**
- [x] **Zone hit-test homography mapped veya kontrollü fallback point ile anonim zone_id üretir.**

## Evre 11A/11B/11C – Final Demo Stabilization & Report Export

- [x] **Demo report frame/image/video/base64 içermez.**
- [x] **Demo report raw credential/tam session id/tam IP içermez.**
- [x] **Final project audit forbidden artifact kontrolü yapar.**
- [x] **Final dashboard demo report metadata-only çalışır.**
- [x] **Demo status akışı raw media endpoint çağırmaz.**

## Evre 12A/12B/12C - Release Candidate Privacy

- [x] Release candidate forbidden artifact icermez.
- [x] Presentation package raw media icermez.
- [x] Final docs yuz tanima / kisi kimligi olmadigini acikca belirtir.
- [x] Release manifest explicit exclusions icerir.

## Evre 13A – Web Preview Overlay & Hand Bounding Box

- [x] **Overlay bbox numeric metadata’dır.**
- [x] **Overlay canvas `toDataURL`/`getImageData` kullanmaz.**
- [x] **Overlay görüntü kaydı veya snapshot üretmez.**
- [x] **Overlay yüz/kimlik bilgisi işlemez.**
- [x] **Overlay token/session bilgisi göstermez.**
- [x] **Overlay backend annotated stream üretmez; çizim frontend canvas üzerinde kalır.**

## Evre 13B/13C – Guided Calibration UI & Zone Editor Preview

- [x] **Hizalama paneli yalnızca numeric metadata gösterir.**
- [x] **Metadata copy görüntü/base64 içermez.**
- [x] **Overlay toggle kontrolleri raw endpoint çağırmaz.**
- [x] **Mapping çizgisi frontend-only çizilir.**
- [x] **Token/session bilgisi clipboard’a kopyalanmaz.**
- [x] **Production zone editor, drag-drop editor ve auto-calibration yoktur.**

## Evre 13D – Overlay Demo Stabilization & UX Polish

- [x] **Overlay label sistemi frontend-only çalışır.**
- [x] **Overlay metadata copy token/session/ip içermez.**
- [x] **Overlay stale data uyarısı raw media gerektirmez.**
- [x] **Overlay clear/pin kontrolleri backend raw endpoint çağırmaz.**

## Evre 14A/14B – Dashboard Auth & Demo Access Hardening

- [x] **Kullanıcı Hesabı / DB Login Yok** — veritabanı logins veya session saklama mekanizması yer almaz.
- [x] **Şifre / Token Sızıntısı Yok** — token değerleri API yanıtlarında, loglarda veya tarayıcı konsolunda asla loglanmaz.
- [x] **Sadece Yerel Erişim (Local-only)** — dış ağlardan gelen tüm istekler engellenerek yalnızca loopback istemcilere izin verilir.
- [x] **Header Tabanlı İletişim** — token asla URL query parametrelerine yazılmaz; strictly HTTP header (`X-RaiseTrack-Dashboard-Token`) üzerinden taşınır.
- [x] **Gated Controls Entegrasyonu** — auth unverified iken demo kontrollerinin tetiklenmesi önlenerek moderatör erişimi kısıtlanır.
- [x] **Güvenli Token Karşılaştırma** — timing side-channel saldırılarını önlemek için `secrets.compare_digest` (constant-time comparison) kullanılır.

## Evre 14C/14D – Control Endpoint Protection & Operator Roles Lite

- [x] **Kritik POST Kontrolleri Korumalı** — Kamera, Loop, Events ve Preview Session yönetimine ait tüm durum değiştiren POST endpointleri token doğrulamasına tabi tutulur.
- [x] **Metadata-Only Hata Yanıtları** — Hata durumlarında (401/403) sadece whitelist edilmiş metadata JSON detayları (`allowed`, `reason`, `message`) döner; sistem/şifre sızıntısı engellenir.
- [x] **Hafif Operatör Rol Kontrolü** — İzin verilen roller (`operator`) ortam değişkeni üzerinden liste halinde yönetilir ve veritabanı/kullanıcı ilişkisi kurulmadan doğrulanır.
- [x] **Güvenli Rol Başlığı Enjeksiyonu** — Rol bilgisi HTTP header alanında (`X-RaiseTrack-Dashboard-Role`) taşınır; tarayıcı işlem günlüğüne veya Event Log'a şifre ya da hassas veri basılmaz.
- [x] **Default Kapalı Korunuyor** — Yeni auth ve rol koruma katmanları varsayılan olarak kapalı gelir; mevcut TestClient entegrasyon testlerinin ve demo kullanım akışlarının stabilitesi korunur.

## Evre 15A/15B – Release Candidate Refresh v1.0.0-rc2 & Final Regression Lock

- [x] **Dashboard auth token URL’ye yazılmaz.**
- [x] **Control endpoint auth token response’a yazılmaz.**
- [x] **Operator role-lite kişi kimliği değildir.**
- [x] **Control protection default kapalıdır.**
- [x] **Release candidate rc2 explicit exclusions içerir.**
- [x] **Final regression raw endpoint 404 doğrular.**

## Evre 17A/17B – Camera FPS & Preview Performance Optimization

- [x] **FPS optimizasyonu görüntü kaydı eklemez** — daha yüksek FPS hedeflenirken hiçbir kamera karesi diske yazılmaz.
- [x] **Performance probe görüntü dosyası yazmaz** — `camera_performance_probe.py` aracı `cv2.imshow` veya `cv2.imwrite` çağırmaz; sadece latency ve standard deviation metriklerini ölçer.
- [x] **Preview FPS probe token sızdırmaz** — `preview_fps_probe.py` aracı token değerini maskeler ve console loglarına asla açık şifre yazmaz.
- [x] **Camera config metadata-only çalışır** — Çözünürlük, FPS, backend_name ve actual configurations tamamen sayısal ve metinsel metadata verisidir; kişi kimliği veya yüz biyometrisi içermez.
- [x] **Canlı algılama döngü intervali anonimdir** — `loop_interval` ve `fluidity-mode` ayarları yalnızca detection ticks sıklığını belirler; raw frame iletimi yapmaz.

## Evre 18A – Large Hall Detection Strategy & Multi-Scale Detection Architecture

- [x] **Büyük salon stratejisi kişi kimliği/yüz tanıma önermez** — Gelişmiş mesafe tespitlerinde de yüz biyometrisi veya kişi takip numarası kesinlikle kullanılmaz; sadece zone koordinat mapping yapılır.
- [x] **Detection mode service yalnızca numeric metadata kullanır** — `DetectionModeService` tamamen frame çözünürlük pikselleri ve el/kişi simüle piksel boyutları üzerinden çalışır; görüntü okumaz ve işlemez.
- [x] **Multi-camera bu evrede production olarak eklenmez** — Strateji belgelerinde ve planlarda çoklu kamera mimarisi ele alınmış olup, pilot ortamı bozmamak adına production entegrasyonu yapılmamıştır.
- [x] **YOLO/Pose bu evrede yalnızca plan seviyesindedir** — Geniş salon alternatif modelleri mimari ve adapter planlarında sınırlandırılmış olup, sisteme herhangi bir YOLO/Pose inference veya model eğitimi dahil edilmemiştir.
- [x] **CLI ölçek tahmin aracı görüntü işlemez** — `estimate_detection_scale.py` aracı girdilerini terminal parametrelerinden sayısal olarak alır; görüntü dosyası okumaz veya çıktı olarak resim kaydetmez.
- [x] **Algılama Modu kartı metadata-only çalışır** — Dashboard paneli yalnızca aktif ve önerilen mod isimlerini gösterir; raw video/görüntü göstermez veya kaydetmez.

## Evre 18B – Field Validation Pack & Hall Pilot Readiness

- [x] **Saha doğrulama paketi görüntü kaydı yapmaz** — `FIELD_VALIDATION_GUIDE.md` ve mesafe test planları kesinlikle görüntü kaydı, video kaydı veya base64 iletimi yapmaz.
- [x] **Field readiness ve validation plan numeric metadata ile çalışır** — CLI scriptleri (`field_validation_plan.py`, `field_readiness_score.py`) yalnızca sayısal değerleri, çözünürlükleri ve isabet Boolean durumlarını işler.
- [x] **Venue report kişisel kimlik alanı içermez** — Doldurulacak saha test rapor şablonu (`VENUE_TEST_REPORT_TEMPLATE.md`) katılımcı adları, yüz biyometrisi veya koltuk eşleşmesi gibi kişisel veri alanlarından tamamen yoksundur.
- [x] **Saha pilotu yüz tanıma önermez** — Test rehberi, checklist ve planlama belgeleri kesinlikle yüz tanıma veya re-id yapmaz.
- [x] **Büyük salon başarısızlık durumunda YOLO/Pose sadece plan seviyesinde önerilir** — Kurulum başarısızlıklarında derin öğrenme modelleri yalnızca plan ve strateji düzeyinde öneri olarak sunulur, pilot MVP kod tabanına entegre edilmez.

## Evre 18C – Field Pilot Report Export & Go/No-Go Decision Pack

- [x] **Field pilot report kişisel kimlik alanı içermez** — Raporlama yapılandırmaları ve üretilen Markdown/JSON raporları kesinlikle ad-soyad, koltuk-kişi eşleştirmesi veya katılımcı tanımlayıcıları barındırmaz.
- [x] **Field pilot report görüntü/video yolu içermez** — Rapor içeriğinde hiçbir raw frame, resim dosyası, video dosyası ya da media dosya yollarına yer verilmez.
- [x] **Field pilot report base64/token/session/ip içermez** — Rapor dışa aktarılırken ve denetlenirken `base64`, `token`, `session_id`, `ip_address` gibi hassas veya yetkilendirme parametrelerinin sızması `check_field_pilot_report.py` ve `export_field_pilot_report.py` ile engellenir.
- [x] **Go/No-Go kararı numeric metadata üzerinden verilir** — MVP uygunluk değerlendirmesi (`READY_FOR_MVP_DEMO`, `PARTIAL_READY_NEEDS_CAMERA_ADJUSTMENT` vb.) tamamen sayısal test noktaları mesafeleri, el boyutu piksel değerleri ve hit durumları üzerinden otomatik hesaplanır.
- [x] **Privacy confirmation false ise rapor üretimi fail olur** — Config dosyasındaki gizlilik, kayıt yapmama ve takip yapmama onaylarından herhangi biri `false` ise sistem rapor üretimini keser ve Go/No-Go kararı No-Go olarak kilitlenir.

## Evre 19A – Field Pilot Dashboard Integration & Final Binder

- [x] **Saha pilot kararı ve skor kartı verileri dashboard üzerinde kesinlikle hiçbir görüntü/video/raw frame/base64 içermez** — Sadece sayısal ve mantıksal metadata gösterilir.
- [x] **Rapor okunurken veya API endpointlerinden sunulurken leak taraması yapılır** — `base64`, `token`, `session_id`, `ip_address` gibi hassas parametreler filtrelenerek sızıntı engellenir.
- [x] **Rapor dosyası bulunmadığında sistem çökmez** — APIRouter, kontrollü fallback yanıtı döner (`available: false`).
- [x] **Saha pilot belgeleri final release ve sunum paketlerine sızıntısız şekilde kopyalanır** — `final_project_audit.py` ile static sızıntı denetimi yapılır.








