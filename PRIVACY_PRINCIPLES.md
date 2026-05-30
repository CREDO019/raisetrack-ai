# Privacy Principles

RaiseTrack AI, söz hakkı yönetimi için anonim koltuk/bölge olayları üretir. Sistem kişi tanıma veya kişi takibi ürünü değildir.

## Kesin Sınırlar

- Yüz tanıma yapılmayacak.
- Kişi kimliği tutulmayacak.
- Video kaydı alınmayacak.
- Ham görüntüler diske yazılmayacak.
- Biyometrik profil oluşturulmayacak.
- Görüntü üzerinden isim, öğrenci numarası, vatandaş kimliği veya benzeri kişisel veri eşleştirmesi yapılmayacak.

## Metadata Only Yaklaşımı

Saklanabilecek veri alanları yalnızca anonim operasyonel metadata ile sınırlıdır:

- `event_id`
- `zone_id` veya ileride `seat_id`
- `event_type`
- `observed_at`
- `raise_count`
- `source`

Bu alanlar, moderatörün sırayı yönetebilmesi ve sistemin teknik olarak denetlenebilmesi için tutulur.

## Ham Görüntü Politikası

Kamera frame'leri yalnızca bellek içinde işlenir. MVP ve sonraki fazlarda varsayılan davranış şudur:

- Ham görüntü diske yazılamaz.
- Video dosyası oluşturulmaz.
- Debug amacıyla otomatik ekran görüntüsü kaydedilmez.
- Dashboard'a ham kamera görüntüsü göndermek varsayılan özellik değildir.

Debug görüntü kaydı varsayılan olarak kapalıdır. İleride kalite kontrol için gerekli olursa, ayrı bir gizlilik izni ve ayrı bir config anahtarı ile açılabilir.

## Anonim Zone Modeli

Sistem koltuk veya bölgeyi `zone_id` / `seat_id` gibi teknik tanımlayıcılarla işler. Bu tanımlayıcılar doğrudan kişiye bağlanmaz.

Örnek:

```json
{
  "zone_id": "seat-a1",
  "event_type": "raise_confirmed",
  "observed_at": "2026-05-23T10:00:00Z"
}
```

## Tasarım Kontrolleri

- Servisler raw görüntü değil, event metadata alışverişi yapacak şekilde ayrılır.
- Storage katmanı sadece metadata tabloları oluşturur.
- API ve WebSocket çıktıları kişi kimliği içermez.
- Sistem kişi tanıma sistemi değildir; zone/seat event yönetim sistemidir.
- Uygulama loglarında kişisel veri bulunmamalıdır.
- Gelecekte eklenecek algılama modülleri bu sınırları değiştiremez.

Bu ilkeler proje gereksinimi olarak kabul edilir; opsiyonel özellik veya daha sonra açılacak ayar değildir.
