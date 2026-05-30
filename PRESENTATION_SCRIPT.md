# PRESENTATION SCRIPT (Türkçe)

## 30 saniyelik proje özeti

Merhaba, bu projede sınıf veya salon ortamında söz hakkı isteyen kişileri anonim şekilde sıraya alan bir sistem geliştirdik. Sistem kamera görüntüsünü depolamıyor; sadece bölge bazlı metadata ile çalışıyor. Amaç, moderatörün söz sırasını adil ve izlenebilir şekilde yönetebilmesi.

## Problem tanımı

Kalabalık ortamlarda aynı anda birden fazla kişi söz istediğinde moderatörün bunu takip etmesi zorlaşıyor. Elle takip, özellikle yoğun toplantılarda hataya açık oluyor. Ayrıca gizlilik nedeniyle yüz tanıma veya kimlik takibi istemeyen kurumlar için daha güvenli bir yaklaşım gerekiyor.

## Çözüm

RaiseTrack AI, el kaldırma gözlemini zone bazlı state machine ile sıraya dönüştürüyor. Moderatör panelinde canlı sıra, event durumu ve sistem sağlığı izleniyor. Bu akışta kişi adı veya kimliği yok; sadece anonim zone bilgisi var.

## Mimari

Backend FastAPI üzerinde servis tabanlı kuruldu. Kamera, algılama, zone hit-test, event state machine, queue, calibration/homography ve preview policy modülleri ayrık çalışıyor. Dashboard sadece metadata tüketiyor ve raw görüntü render etmiyor.

## Gizlilik yaklaşımı

Bu sistemde yüz tanıma yok, kişi kimliği yok, snapshot yok, recording yok. Raw frame endpointleri kapalı. Preview tarafı local-only ve policy kontrollü. Demo raporu da aynı çizgide sadece anonim metadata içeriyor. Dashboard üzerinde kamera, canlı döngü ve söz sırası gibi kritik kontroller, istenirse token ve operatör rolü ile korunabilecek şekilde tasarlanmıştır. Bu özellik varsayılan olarak demo kolaylığı için kapalıdır, ancak güvenli operatör kullanımına hazırdır.

## Canlı demo akışı

Önce sistem ve policy check komutlarını çalıştırıyoruz. Sonra dashboard üzerinden kamera ve canlı loop başlatılıyor. El kaldırma olayı zone üzerinde ACTIVE_REQUEST durumuna geçiyor ve queue'da görülüyor. Demo sonunda status ve report endpointleriyle çıktıyı doğruluyoruz.

## Teknik kazanımlar

- Modüler servis mimarisi
- Homography-aware mapping zinciri
- Dashboard + API + script tabanlı doğrulama
- Metadata-only privacy contract ve test güvencesi
- Release candidate paketleme ve final audit zinciri

## Kapsam dışı bırakılanlar

Bu sürümde yüz tanıma, kişi kimliği izlemesi, ByteTrack, YOLO production inference, çoklu kamera ve production deployment yok. Bu tercih, MVP kapsamını kontrollü tutmak ve gizlilik riskini azaltmak için bilinçli olarak yapıldı.

## Gelecek çalışmalar

Zone editor arayüzü, guided calibration UI, production auth, role-based access, gerçek mekan pilotu ve performans profiling adımları bir sonraki fazın doğal devamı.

## Kapanış cümlesi

Özetle, RaiseTrack AI teknik olarak çalışan, gizlilik çizgisi net, canlı demo yapılabilir bir metadata-only söz sırası yönetim prototipi sunuyor.
