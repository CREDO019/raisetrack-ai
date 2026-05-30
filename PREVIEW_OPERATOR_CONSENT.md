# RaiseTrack AI – Görüntü Önizleme Operatör Onayı

**Sürüm:** v0.7-preview-policy  
**Tarih:** 2026-05-30  
**Durum:** Sözleşme — Önizleme özelliği bu evrede açılmamıştır.

---

## Bu Belgenin Amacı

Bu belge, RaiseTrack AI sisteminde görüntü önizleme özelliğini etkinleştirmek isteyen operatörün kabul etmesi gereken koşulları ve sorumluluklarını tanımlar.

> **Önemli:** Görüntü önizleme varsayılan olarak kapalıdır (`RAISETRACK_MEDIA_PREVIEW_ENABLED=false`). Bu belge, önizlemenin yalnızca yerel demo/kalibrasyon amacıyla geçici olarak açılması durumunda geçerlidir.

---

## Kullanım Amacı

Görüntü önizleme yalnızca aşağıdaki amaçlar için kullanılabilir:

- **Yerel kalibrasyon:** Kamera açısını ve zone sınırlarını hizalamak.
- **Geliştirme ve test:** MediaPipe el algılama heuristiklerini doğrulamak.
- **Demo hazırlığı:** Canlı demo öncesinde sistemin çalıştığını görsel olarak onaylamak.

Bu amaçlar dışında önizleme açılmamalıdır.

---

## Operatör Sorumlulukları

### 1. Yalnızca Yerel Demo Ortamı

Preview yalnızca `127.0.0.1` (localhost) üzerinden erişilebilir. Uzak ağ, üretim sunucusu veya harici erişime açık herhangi bir ortamda preview açılmaz.

### 2. Görüntü Kaydedilmez

- Frame, fotoğraf veya video diske yazılmaz.
- API response'unda `frame`, `image`, `video`, `base64`, `snapshot` alanı döndürülmez.
- `allow_recording=false` ve `allow_snapshot=false` varsayılan değerleri korunur.

### 3. Yayın / Ekran Paylaşımı Uyarısı

Önizleme açıkken ekran paylaşımı yapılmamalıdır. Sunum, eğitim veya ekran kaydı sırasında katılımcı görüntüsünün üçüncü taraflara iletilmesi riski bulunmaktadır. Bu durumda preview önceden kapatılmalıdır.

### 4. Katılımcı Bilgilendirmesi

Önizlemenin açılacağı ortamda bulunan kişilere, kamera görüntüsünün geçici olarak yerel bir sistemde işlendiği bildirilmelidir. Katılımcıların bu işlemden habersiz olması kabul edilemez.

### 5. Yüz Tanıma ve Kişi Kimliği Yasağı

- Sistem hiçbir yüz tanıma işlemi yapmaz ve yapılmamalıdır.
- Bireysel kişi kimliği takibi yapılmaz ve yapılmamalıdır.
- Preview görüntüsü yalnızca zone hizalama ve el algılama kalibrasyonu içindir.
- Bu amaçlar dışında görüntü kullanılması bu sözleşmenin ihlalidir.

### 6. Test Bitince Kapatma Zorunluluğu

Önizleme, kalibrasyon veya test oturumu tamamlandıktan hemen sonra kapatılmalıdır. Önizlemenin açık unutulması kabul edilemez. Operatör kapatmadan çalışma ortamını bırakamaz.

---

## Onay Checklist'i

Aşağıdaki onay kutularının tamamını işaretlemeden önizleme açılmamalıdır:

- [ ] **Yerel demo ortamı:** Sistem yalnızca `localhost` üzerinde çalışmaktadır ve dış ağa açık değildir.
- [ ] **Katılımcı bilgilendirmesi yapıldı:** Ortamda bulunan tüm kişiler kamera kullanımından haberdar edildi.
- [ ] **Kayıt yapılmayacak:** `allow_recording=false`, `allow_snapshot=false` doğrulandı; görüntü diske yazılmayacak.
- [ ] **Token paylaşılmayacak:** `RAISETRACK_PREVIEW_TOKEN` değeri yalnızca yetkili kişilerle bilinmektedir ve paylaşılmayacak.
- [ ] **Test bitince kapatılacak:** Operatör kalibrasyon/test tamamlandıktan hemen sonra preview'i kapatmayı taahhüt eder.

---

## Operatör Beyanı

Bu belgeyi okuyan ve yukarıdaki checklist'i tamamlayan operatör aşağıdakileri kabul eder:

1. Görüntü önizleme yalnızca yerel kalibrasyon/test amacıyla kullanılacaktır.
2. Katılımcıların mahremiyeti korunacaktır.
3. Görüntü kaydedilmeyecek, paylaşılmayacak veya işlenip saklanmayacaktır.
4. Yüz tanıma, kimlik takibi veya kişi profili oluşturma yapılmayacaktır.
5. Test bittiğinde preview derhal kapatılacaktır.
6. Herhangi bir ihlal durumunda sistem sorumlusuna bildirim yapılacaktır.

---

## İlgili Belgeler

- [PREVIEW_THREAT_MODEL.md](./PREVIEW_THREAT_MODEL.md)
- [PREVIEW_AUDIT_POLICY.md](./PREVIEW_AUDIT_POLICY.md)
- [MEDIA_PREVIEW_POLICY.md](./MEDIA_PREVIEW_POLICY.md)
- [PRIVACY_CHECKLIST.md](./PRIVACY_CHECKLIST.md)
