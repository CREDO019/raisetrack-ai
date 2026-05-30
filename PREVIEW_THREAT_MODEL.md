# RaiseTrack AI – Görüntü Önizleme Tehdit Modeli

**Sürüm:** v0.7-preview-policy  
**Tarih:** 2026-05-30  
**Durum:** Sözleşme — Önizleme özelliği bu evrede açılmamıştır.

---

## Kapsam

Bu tehdit modeli, RaiseTrack AI sistemine ileride eklenebilecek **yerel görüntü önizleme** özelliğine yönelik olası güvenlik ve gizlilik tehditlerini belgeler.

**Kapsam Dahilindekiler:**
- Yerel kamera görüntüsüne geçici erişim (local-only, token korumalı)
- Preview policy flag'i ve metadata endpoint'i (`/media-preview/status`)
- Operatör tarafından tetiklenen kalibrasyona yönelik önizleme

**Kapsam Dışındakiler:**
- MJPEG stream, snapshot, recording, frame endpoint'i
- YOLO, ByteTrack, homografi, çoklu kamera
- Yüz tanıma veya kişi kimliği takibi
- Production deployment'ta preview
- Uzaktan ağ üzerinden görüntü erişimi

---

## Varlıklar / Korunacak Şeyler

| Varlık | Açıklama | Koruma Gerekliliği |
|--------|----------|-------------------|
| **Kamera görüntüsü** | Kameradan okunan ham frame verisi | Bellek-içi kalmalı; API, log veya diske yazılmamalı |
| **Katılımcı mahremiyeti** | Salon/toplantı katılımcılarının görüntülenmeme hakkı | Yüz tanıma ve kimlik takibi yapılmamalı |
| **Canlı demo ortamı** | Local test/kalibrasyon için çalışan geliştirme ortamı | Production'dan izole tutulmalı |
| **Token / env secret** | `RAISETRACK_PREVIEW_TOKEN` değeri | Log, response veya ekrana yazılmamalı |
| **Event/queue metadata** | Anonim zone_id, state, raise_count bilgileri | Kişisel veriyle ilişkilendirilmemeli |

---

## Tehditler

### T-01 — Yanlışlıkla Görüntü Kaydı

**Açıklama:** Geliştirici hatası veya yanlış config ile kamera frame'lerinin diske, log dosyasına veya API response'una yazılması.

**Etki:** Katılımcı gizliliğinin ihlali, KVKK/GDPR riskleri.

**Olasılık:** Orta — özellikle hata ayıklama sırasında.

---

### T-02 — Yetkisiz Preview Erişimi

**Açıklama:** Geçerli token olmadan `/media-preview/status` veya gelecekteki bir preview endpoint'ine erişim.

**Etki:** Yetkisiz tarafın görüntüye erişmesi.

**Olasılık:** Orta — token doğrulaması atlanırsa.

---

### T-03 — Remote Network Üzerinden Görüntü Erişimi

**Açıklama:** Preview özelliği yanlışlıkla `0.0.0.0` veya dış ağa bağlanırsa görüntüye uzaktan erişilebilmesi.

**Etki:** Yerel ağdaki veya internetteki yabancıların görüntü alması.

**Olasılık:** Düşük-Orta — local-only kontrolü atlanırsa.

---

### T-04 — Loglara Frame / Base64 Sızması

**Açıklama:** Debug log, exception trace veya stdout'a frame/base64 içeriğinin yazılması.

**Etki:** Log erişimi olan herkesin görüntü verisine ulaşması.

**Olasılık:** Orta — hata yönetimi dikkatsizse.

---

### T-05 — Production'da Preview Açık Unutulması

**Açıklama:** Geliştirme ortamında açılan preview flag'inin production deploy öncesinde kapatılmaması.

**Etki:** Canlı ortamda izin verilmemiş görüntü erişimi.

**Olasılık:** Orta — otomatik kontrol yoksa.

---

### T-06 — Kişiyi Tanıma Amaçlı Kullanım

**Açıklama:** Preview görüntüsünün yüz tanıma, kimlik takibi veya kişi profili oluşturmak amacıyla kullanılması.

**Etki:** Sistem amacının tamamen dışına çıkma; ağır hukuki ve etik ihlaller.

**Olasılık:** Düşük (sistemde bu altyapı yoktur) — kötüye kullanım için harici araç gerekir.

---

### T-07 — Ekran Paylaşımında Hassas Görüntü Görünmesi

**Açıklama:** Geliştirici demo/sunum sırasında preview açıkken ekran paylaşımı yapması ve katılımcı görüntüsünün yayılması.

**Etki:** İzin alınmamış katılımcı görüntüsünün üçüncü taraflara iletilmesi.

**Olasılık:** Orta — operatör farkında olmazsa.

---

## Azaltımlar

| Tehdit | Azaltım Mekanizmaları |
|--------|----------------------|
| **T-01** | `allow_recording=false` (default), `allow_snapshot=false` (default), raw API endpoint 404, `read_frame()` yalnızca bellek-içi |
| **T-02** | Token zorunlu (`require_token=true`), token doğrulaması policy katmanında, preview default kapalı |
| **T-03** | `local_only=true` (default), istemci IP doğrulaması, `127.0.0.1` ve `::1` dışı istekler reddedilir |
| **T-04** | Log'larda frame/base64 yok; privacy checklist ile doğrulanır; `test_release_contract.py` denetler |
| **T-05** | `production_allowed=false` (config sözleşmesi), `check_preview_policy.py` kontrolü, release gate |
| **T-06** | Kapsam belgesi; yüz tanıma altyapısı mevcut değil; `MEDIA_PREVIEW_POLICY.md` "Yasaklar" maddesi |
| **T-07** | Operatör onayı (`PREVIEW_OPERATOR_CONSENT.md`), ekran paylaşımı uyarısı, preview default kapalı |

### Ek Azaltımlar

- **Default kapalı:** `RAISETRACK_MEDIA_PREVIEW_ENABLED=false` — her ortamda varsayılan.
- **Privacy checklist:** `PRIVACY_CHECKLIST.md` her release öncesinde gözden geçirilir.
- **Operator consent:** `PREVIEW_OPERATOR_CONSENT.md` imzalanmadan preview açılmaz.
- **Audit policy:** `PREVIEW_AUDIT_POLICY.md` metadata-only audit sözleşmesi.
- **Release gate:** `check_preview_policy.py` ile policy belgelerinin varlığı ve güvenli varsayılanlar doğrulanır.
- **Test güvenceleri:** `tests/test_preview_policy_docs.py`, `tests/test_check_preview_policy.py` zorunlu ifadeleri test eder.

---

## Kalan Riskler

| Risk | Açıklama | Durum |
|------|----------|-------|
| **Harici araç kötüye kullanımı** | Geliştirici harici bir tool ile frame'i yakalayabilir | Kabul edildi — sistem önlemi değil, insan prosedürü gerekir |
| **Continuity Camera görünürlüğü** | macOS ekranında kamera preview OS seviyesinde görünebilir | Kabul edildi — uygulama dışı |
| **Audit storage yok** | Bu evrede audit depolama implementasyonu yapılmamıştır | Gelecek evre — sözleşme hazır |
| **Token brute-force** | Token kısa veya tahmin edilebilirse kırılabilir | Azaltıldı — token değeri operatör kontrolünde |

---

## Kabul Koşulları

Görüntü önizleme özelliği ancak aşağıdaki koşulların tamamı sağlandığında açılabilir:

- [ ] Bu tehdit modeli operatör tarafından okunmuş ve onaylanmıştır.
- [ ] `PREVIEW_OPERATOR_CONSENT.md` checklist tamamlanmıştır.
- [ ] `check_preview_policy.py` → `PREVIEW POLICY CHECK PASS`
- [ ] Raw endpoint'ler (frame/snapshot/stream) 404 döner.
- [ ] `allow_recording=false` doğrulanmıştır.
- [ ] `production_allowed=false` doğrulanmıştır.
- [ ] Katılımcılara bilgilendirme yapılmıştır.
- [ ] Operatör test sonunda preview'i kapatmayı taahhüt etmiştir.

---

## İlgili Belgeler

- [MEDIA_PREVIEW_POLICY.md](./MEDIA_PREVIEW_POLICY.md)
- [PREVIEW_OPERATOR_CONSENT.md](./PREVIEW_OPERATOR_CONSENT.md)
- [PREVIEW_AUDIT_POLICY.md](./PREVIEW_AUDIT_POLICY.md)
- [PRIVACY_CHECKLIST.md](./PRIVACY_CHECKLIST.md)
- [configs/media_preview.example.json](./configs/media_preview.example.json)
