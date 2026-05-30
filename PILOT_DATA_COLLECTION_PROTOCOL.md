# RaiseTrack AI – Pilot Veri Toplama Protokolü (Evre 7C)

Bu doküman, YOLO eğitimine geçmeden önce izinli pilot veri toplama sürecini tanımlar.

## Amaç

İzinli test ortamlarında el kaldırma davranışına ait örnek görüntüler toplayarak:

- etiketleme kalitesini artırmak,
- sınıf dengesini görmek,
- zor durumları erken yakalamak,
- model eğitimine geçişte veri risklerini azaltmak.

## Kullanım Alanları

- Küçük sınıf ortamı
- Toplantı odası
- Konferans salonu simülasyonu

## Gizlilik Kuralları

- Açık izin olmadan gerçek kişi görüntüsü kullanılmaz.
- Yüz tanıma yapılmaz.
- Kişi adı/numara/kimlik bilgisi tutulmaz.
- Mümkünse uzak çekim veya yüz bulanıklaştırma tercih edilir.
- Ham video dosyaları repo'ya eklenmez.
- Paylaşılan örnekler anonimleştirilmiş olmalıdır.

## Çekim Senaryoları

- Tek kişinin el kaldırması
- İki kişinin aynı anda el kaldırması
- Arka sıra / uzak hedef
- Düşük ışık
- Kısmi oklüzyon
- Ambiguous hareketler: saç düzeltme, baş kaşıma, telefon tutma
- El kaldırmayan kişiler

## Minimum Pilot Hedefi

- Başlangıç hedefi: 50-100 frame
- Sınıf dengesi izlenecek (`person`, `raised_hand`, `ambiguous`)

## Dosya Adlandırma

Dosya adları anonim ve operasyonel olmalıdır:

- `venue_session_camera_frame` benzeri şablon kullan
- kişi adı, kurum numarası, öğrenci numarası gibi alanlar kullanma

Örnek:

- `room01_s01_cam01_f000123.jpg`
- `hall02_s03_cam02_f000456.jpg`

## Intake ve Privacy Review Kapisi

Toplanan veri dogrudan training pipeline'ina alinmaz. Once Evre 7E intake surecinden gecer:

1. Annotated staging klasoru hazirlanir (`data/annotated/images`, `data/annotated/labels`).
2. `create_intake_manifest.py` ile metadata-only intake manifest uretilir.
3. Privacy review checklist tamamlanir.
4. `validate_intake_manifest.py` ve `check_privacy_review.py` sonucuna bakilir.
5. Privacy review olmadan ve `privacy_reviewed=true` manifest olmadan training'e gecilmez.

Ham video yerine mumkunse secilmis ve anonimlestirilmis frame kullanilir. Ham video repo'ya eklenmez.

## Faz Sınırı Notu

Bu evrede:

- YOLO eğitimi yapılmaz
- model inference yapılmaz
- uygulama içinde video/frame kaydı yapılmaz
