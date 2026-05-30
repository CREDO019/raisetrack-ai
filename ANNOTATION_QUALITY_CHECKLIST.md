# RaiseTrack AI – Annotation Quality Checklist (Evre 7C)

Etiketleme teslimi öncesi bu kontrol listesi doldurulmalıdır.

- [ ] `class_id` doğru mu?
- [ ] BBox değerleri 0-1 aralığında mı?
- [ ] `raised_hand` kutuları tutarlı mı?
- [ ] `person` kutuları gereksiz geniş değil mi?
- [ ] `ambiguous` sınıfı doğru kullanılmış mı?
- [ ] Zor görüntüler (oklüzyon, düşük ışık, uzak hedef) işaretlenmiş mi?
- [ ] Dosya adlarında yüz/kimlik bilgisi riski yok mu?
- [ ] Image-label eşleşmesi tam mı?
- [ ] Boş label dosyaları bilinçli mi?
- [ ] Train/val/test leakage kontrol edildi mi?

## Notlar

- Her image için eş isimli label dosyası beklenir.
- Boş label dosyası, görüntüde nesne yoksa geçerlidir.
- Kişisel veri şüphesi olan dosya adları yeniden adlandırılmalıdır.

