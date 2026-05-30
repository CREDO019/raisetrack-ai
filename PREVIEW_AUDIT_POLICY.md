# RaiseTrack AI – Görüntü Önizleme Audit Politikası

**Sürüm:** v0.8-preview-audit-implemented  
**Tarih:** 2026-05-30  
**Durum:** Uygulandı — Dairesel arabellek (circular buffer) tabanlı bellek-içi denetim sistemi aktiftir.

---

## Amaç

Bu belge, görüntü önizleme özelliğine erişim girişimlerinin nasıl denetleneceğini tanımlar. Audit mekanizması, gizlilik ihlali riskini minimize ederken operatör sorumluluk zincirini destekler.

---

## Temel İlke: Metadata-Only Audit

**Görüntü ve frame verisi hiçbir zaman audit log'una yazılmaz.**

Audit yalnızca erişim kararlarına ilişkin anonim metadata içerir. Log kaydı görüntü içeriği, base64 veri, ham frame veya biyometrik bilgi taşımaz.

---

## Audit Kapsamı

### Loglanacak Metadata Alanları

Her önizleme erişim girişimi (izin verilen veya reddedilen) için yalnızca aşağıdaki alanlar kaydedilebilir:

| Alan | Tip | Açıklama |
|------|-----|----------|
| `preview_requested_at` | ISO 8601 timestamp | Erişim girişiminin zamanı |
| `client_host` | string (kısmi) | İstek yapan istemci host bilgisi — minimum düzeyde tutulur |
| `preview_enabled` | boolean | O an preview feature flag durumu |
| `token_present` | boolean | Token sağlandı mı? (Değer loglanmaz, yalnızca varlık/yokluk) |
| `allow_snapshot` | boolean | Snapshot izninin anlık değeri |
| `allow_stream` | boolean | Stream izninin anlık değeri |
| `allow_recording` | boolean | Recording izninin anlık değeri |
| `decision` | `"allow"` \| `"deny"` | Erişim kararı |
| `reason` | string | Reddetme veya izin verme gerekçesi |

### Kesinlikle Loglanmayacak Alanlar

- **Token değeri** (`RAISETRACK_PREVIEW_TOKEN` içeriği)
- **Frame, görüntü veya video verisi**
- **Base64 kodlanmış görüntü**
- **Yüz veya biyometrik bilgi**
- **Tam IP adresi** (yalnızca `127.0.0.1` / `::1` gibi localhost teyidi)
- **Kişisel kullanıcı kimliği**

---

## Token Gizliliği

Token değeri hiçbir koşulda log'a yazılmaz. Audit kaydı yalnızca `token_present: true` veya `token_present: false` bilgisini içerir.

Token değerinin log, stdout, stderr, exception traceback veya API response'unda görünmesi bu politikanın açık ihlalidir.

---

## IP / Host Politikası

İstemci host bilgisi minimum düzeyde tutulur:

- Yalnızca `localhost` (`127.0.0.1`, `::1`) veya `non-local` ayrımı yapılır.
- Tam IP adresi loglanmaz.
- Host bilgisi sadece local-only kontrolü için kullanılır.

---

## Audit Retention (Saklama Süresi)

- Bu evrede audit storage implementasyonu yapılmamıştır. Sözleşme olarak bu politika geçerlidir.
- Gelecekte implementasyon yapılırsa saklama süresi kısa tutulmalıdır (önerilen: 24 saat veya tek oturum).
- Audit log yalnızca local development ortamında saklanmalıdır.
- Production ortamında audit depolama ayrıca değerlendirilmelidir.

---

## Audit Kapsamı Dışındakiler

Aşağıdaki senaryolar bu politika kapsamında değildir:

- Görüntü içerik analizi veya frame işleme logları
- YOLO, ByteTrack veya homografi inference logları (bu evrede bu özellikler yoktur)
- Uzak ağ veya production erişim denetimleri

---

## Bu Evredeki Sınır

Bu evrede:

- Denetim günlüğü sistemi **`PreviewAuditService` ile bellek-içinde dairesel arabellek olarak tamamen implemente edilmiştir**.
- `GET /media-preview/audit/recent` rotası üzerinden en son 20 denetim kaydı maskelenmiş ve güvenli şekilde sorgulanabilir.
- `check_preview_policy.py` çalıştırıldığında bu belgenin varlığı ve gizlilik doğrulamaları eksiksiz PASS alır.

---

## İhlal Durumunda

Audit log'unda aşağıdakilerden herhangi biri tespit edilirse politika ihlali sayılır:

- Frame, base64 veya görüntü verisi
- Token değeri
- Tam IP adresi
- Kişisel kimlik bilgisi

İhlal durumunda sistem sorumlusuna derhal bildirim yapılmalı ve log kaydı silinmelidir.

---

## İlgili Belgeler

- [PREVIEW_THREAT_MODEL.md](./PREVIEW_THREAT_MODEL.md)
- [PREVIEW_OPERATOR_CONSENT.md](./PREVIEW_OPERATOR_CONSENT.md)
- [MEDIA_PREVIEW_POLICY.md](./MEDIA_PREVIEW_POLICY.md)
- [PRIVACY_CHECKLIST.md](./PRIVACY_CHECKLIST.md)

---

## Evre 9D – Session Ticket Audit Notları

Evre 9D'de kısa ömürlü preview session ticket mekanizması eklendi. Audit açısından:

### Session Ticket Audit Kuralları

- **session_id asla tam haliyle loglanmaz** — dashboard log'a sadece ilk 8 karakter maskeli yazılır.
- **Token değeri session service'de saklanmaz** — `PreviewSessionService` sadece `session_id`, `client_host`, `created_at`, `expires_at`, `revoked` saklar.
- **Session oluşturma audit'e dahildir** — `POST /media-preview/session` başarılı veya başarısız yanıtları audit kapsamındadır.
- **Session erişim kararı loggable** — `session_valid: true/false` (session_id değeri loglanmaz).
- **TTL dolumunda otomatik geçersiz** — 120 saniye sonra session geçersiz sayılır; cleanup komutu ile temizlenir.
- **Farklı client_host reddi audit'e dahildir** — `session_invalid` reason kodu loglanabilir.

### Kesinlikle Loglanmayacak Alanlar (9D eklentisi)

- Tam `session_id` değeri
- Herhangi bir frame, görüntü veya video içeriği
- Token değeri (önceki kurallarla aynı)
