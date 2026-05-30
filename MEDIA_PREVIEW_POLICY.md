# RaiseTrack AI - Güvenli Görüntü Önizleme Politikası

## Amaç

RaiseTrack AI anonim zone/seat/event metadata ile çalışır. Evre 9A, ileride gerekebilecek yerel görüntü önizleme özelliği için güvenlik kapısını tanımlar; canlı görüntü özelliğini açmaz.

## Neden Varsayılan Kapalı?

Canlı kamera görüntüsü kişisel veri riski taşır. Moderatörün temel işi için görüntü zorunlu değildir: sistem anonim bölge bazlı söz sırası üretir. Bu nedenle önizleme varsayılan olarak kapalıdır.

## Feature Flag Kapısı

Varsayılan değerler:

```text
RAISETRACK_MEDIA_PREVIEW_ENABLED=false
RAISETRACK_MEDIA_PREVIEW_LOCAL_ONLY=true
RAISETRACK_MEDIA_PREVIEW_REQUIRE_TOKEN=true
RAISETRACK_MEDIA_PREVIEW_ALLOW_SNAPSHOT=false
RAISETRACK_MEDIA_PREVIEW_ALLOW_STREAM=false
RAISETRACK_MEDIA_PREVIEW_ALLOW_RECORDING=false
```

Token gerektiğinde değer ayrı env değişkeninden okunur:

```text
RAISETRACK_PREVIEW_TOKEN
```

Feature flag açılsa bile bu evrede görüntü endpoint'i yoktur. `/media-preview/status` yalnızca policy metadatası döndürür.

## İleride Önizleme Ne Zaman Açılabilir?

Önizleme ancak ayrı bir faz kararıyla ve aşağıdaki koşullarla değerlendirilebilir:

- Yalnızca local istemci erişimi.
- Token doğrulaması.
- Açık operatör onayı.
- Kayıt özelliği kapalı.
- Snapshot özelliği kapalı.
- Production ortamında varsayılan kapalı.
- Privacy ve güvenlik testleri PASS.

## Yasaklar

- Görüntü kaydı yok.
- Screenshot yok.
- Snapshot yok.
- Stream yok.
- Base64 image response yok.
- Yüz tanıma yok.
- Kişi kimliği tutma veya takip yok.

## Mevcut API Sınırı

Hazır metadata endpoint'i:

```text
GET /media-preview/status
```

Olmayan endpoint'ler:

```text
/camera/frame
/camera/snapshot
/camera/stream
/loop/frame
/loop/snapshot
/loop/stream
```

Bu endpoint'ler default durumda `404` döner.

## Evre 9A.1 – Güvenlik Sözleşmesi Belgeleri

Aşağıdaki belgeler görüntü önizlemenin güvenlik, gizlilik ve operatör onayı çerçevesini tanımlar:

- 🔍 [PREVIEW_THREAT_MODEL.md](./PREVIEW_THREAT_MODEL.md) — Tehdit modeli ve azaltım stratejileri
- ✅ [PREVIEW_OPERATOR_CONSENT.md](./PREVIEW_OPERATOR_CONSENT.md) — Operatör onayı ve sorumluluk checklist'i
- 📋 [PREVIEW_AUDIT_POLICY.md](./PREVIEW_AUDIT_POLICY.md) — Metadata-only audit sözleşmesi
- ⚙️ [configs/media_preview.example.json](./configs/media_preview.example.json) — Örnek güvenli config

Policy doğrulama komutu:

```bash
python3.11 scripts/check_preview_policy.py
```

Beklenen çıktı:

```text
PREVIEW POLICY CHECK PASS
```

## Evre 9B.1 – Dashboard Handshake Yetkilendirme Testi ve Log Güvenliği

Moderatör dashboard'una eklenen "Önizleme Yetkisini Test Et" butonunun güvenlik ve gizlilik güvenceleri aşağıda listelenmiştir:

- **Metadata-only Arama:** Dashboard yetki testi butonu yalnızca `/media-preview/handshake` el sıkışma endpoint'ini tetikler; istemci tarafına hiçbir canlı görüntü, video akışı veya base64 resim verisi getirilmez ve render edilmez.
- **Sızıntısız Token Güvenliği:** 
  - Token giriş alanı `type="password"` (maskeli) olarak tasarlanmıştır.
  - İstemci tarafında çalışan `app.js`, girilen token değerini tarayıcı loglarına (`console.log`) ya da Event Log (moderatör işlem günlüğü) paneline asla yazmaz.
  - Loglara sadece testin Türkçe sonucu yazdırılır (örn. *"Önizleme yetki testi: Token hatalı"*).
  - Token değeri HTTP istek başlığında (`X-RaiseTrack-Preview-Token`) güvenli şekilde taşınır ve bellek düzeyinde doğrulanarak imha edilir.
- **Raw Endpoint Koruması:** El sıkışma testinin başarılı olması (allowed=true) raw-media endpoint'lerini (`/camera/snapshot` vb.) açmaz. Bu endpoint'ler varsayılan olarak `404` dönmeye devam eder.

---

## Evre 9D – Dashboard Local Preview Viewer with Safe Session Ticket

Dashboard içinde canlı önizlemeyi kontrollü şekilde göstermek için session ticket yaklaşımı kullanılır.

### Temel Güvenlik Kararı: Token Asla URL'ye Yazılmaz

Dashboard önizleme akışı şu adımlarla çalışır:

1. Kullanıcı token'ı `type="password"` input'a girer.
2. Operatör onayı checkbox işaretlenir.
3. `POST /media-preview/session` isteği gönderilir — **token sadece header olarak**.
4. Tüm 5 kapı geçilirse sunucu kısa ömürlü `session_id` üretir ve yanıtta döndürür.
5. Dashboard `session_id`'yi JS belleğinde saklar (`_previewSessionId`).
6. "Önizlemeyi Başlat" butonuna basıldığında `img.src = /media-preview/mjpeg?session_id=<id>` ayarlanır.
7. "Önizlemeyi Durdur" butonuna basıldığında `img.src = ""` ile bağlantı kesilir.

### Session Ticket Özellikleri

| Özellik | Değer |
|---------|-------|
| Session TTL | 120 saniye (varsayılan) |
| Storage | Memory-only (disk yazımı yok) |
| Üretim | `secrets.token_urlsafe(32)` — 256-bit rastgele |
| Client binding | Client IP'ye bağlı (farklı IP → geçersiz) |
| Token içeriyor mu? | Hayır — ayrı, kısa ömürlü bilet |
| URL'de token? | Asla — sadece session_id query param |
| Log'da session_id? | Sadece ilk 8 karakter maskeli |

### Token Güvenliği Sözleşmesi (Evre 9D)

- `POST /media-preview/session` — Token: sadece `X-RaiseTrack-Preview-Token` header.
- Response'da token değeri yoktur — yalnızca `session_id`, TTL, `privacy_mode`.
- `GET /media-preview/mjpeg?session_id=<id>` — `session_id` gerçek token değildir.
- Dashboard `app.js` hiçbir `log*()` çağrısında token variable'ını geçirmez.
- `?token=` veya `&token=` URL pattern'i kullanılmaz.

### Kısıtlamalar (Evre 9D'de de değişmeyen)

- Recording, snapshot, base64, yüz tanıma ve kişi kimliği yoktur.
- Raw legacy endpoint'ler (`/camera/frame` vb.) hâlâ `404` döner.
- Production preview kapalıdır.
- Dashboard `<video>` tag kullanmaz; MJPEG `<img>` tag ile gösterilir.

## Evre 9E – Preview Session Lifecycle, Refresh, Revoke & Audit Metadata

Oturum yönetimini ve güvenlik takibini artırmak üzere eklenen yaşam döngüsü (lifecycle) ve dairesel denetim günlüğü (audit logs) özellikleri:

### Oturum Yaşam Döngüsü (Lifecycle Management)

- **Oturum Yenileme (Refresh):** Aktif ve geçerli bir oturum, `/media-preview/session/refresh` endpoint'i aracılığıyla, gerçek token bilgisine ihtiyaç duymadan, yalnızca sahip olduğu `session_id` referansı ile yenilenerek süresi (TTL) uzatılabilir.
- **Oturum İptali (Revoke):** Oturum, istemci veya operatör tarafından `/media-preview/session/revoke` ile sunucu belleğinden anında silinebilir.
- **Kalan Süre (TTL) Countdown:** Dashboard üzerinde bir zamanlayıcı (countdown) aktif oturum süresini saniye saniye takip eder. Süre dolduğunda tarayıcı otomatik olarak `handleStopPreview` tetikleyerek akışı sonlandırır.

### Denetim Günlüğü (Audit Policy & Metadata)

- **Sıfır Görüntü & Sıfır Token Depolama:** Denetim günlüğünde (audit logs) hiçbir frame, resim, video, base64 veya token değeri depolanmaz.
- **Güvenli Maskeleme:** 
  - `session_id` değerleri denetim loglarında yalnızca ilk 8 karakteri ve üç nokta (`session_id[:8] + "…"`) şeklinde saklanır.
  - İstemci IP adresleri tam olarak loglanmaz, sadece `'local'` veya `'non-local'` şeklinde normalize edilir.
- **Bellek İçi Dairesel Arabellek (Circular Buffer):** Denetim kayıtları bellek-içidir (memory-only), hiçbir veritabanı veya diske yazılmaz. Maksimum 200 adet en son olay sınırıyla circular buffer yapısında tutulur.

## Evre 13A – Web Preview Overlay & Hand Bounding Box

Canlı önizleme üst katmanı yalnızca frontend canvas üzerinde çizilir. Backend görüntüyü annotate etmez, yeni annotated video stream üretmez, görüntü kaydetmez ve base64 image response döndürmez.

### Overlay Canvas Sözleşmesi

- Overlay canvas recording/screenshot/export yapmaz.
- Canvas yalnızca transient çizim katmanıdır; kalıcı veri üretmez.
- `toDataURL` ve `getImageData` kullanılmaz.
- El kutusu, merkez noktası ve zone polygonu `/loop/status` içindeki numeric/anonim metadata ile çizilir.
- Token URL query'ye yazılmaz; canlı önizleme hâlâ kısa ömürlü `session_id` ticket ile açılır.
- Raw legacy endpoint'ler (`/camera/frame`, `/camera/snapshot`, `/camera/stream`, `/loop/frame`, `/loop/snapshot`, `/loop/stream`) 404 kalır.

### Overlay Metadata Sınırı

- `bbox`, `center`, `mapped_center`, `confidence` ve `mapping_method` görüntü değildir; numeric detection metadata'dır.
- `zone_id` anonim alan kimliğidir; kişi kimliği değildir.
- Overlay yüz tanıma, kişi takibi, re-id, ByteTrack, YOLO inference/train veya çoklu kamera kapsamı içermez.

## Evre 13B/13C – Guided Calibration UI & Zone Editor Preview

Canlı Hizalama Paneli ve zone editor preview katmanı frontend-only çalışır. Bu katman production zone editor değildir; drag-drop, auto-calibration veya kalıcı zone yazımı yapmaz.

### Hizalama Metadata Copy

- `Hizalama metadatasını kopyala` sadece numeric/anonim JSON metadata üretir.
- Clipboard çıktısı görüntü, canvas export, screenshot veya snapshot değildir.
- Clipboard'a token, session id, full IP, frame, image, video veya base64 yazılmaz.
- Overlay toggle kontrolleri raw endpoint çağırmaz; mevcut `/zones` ve `/loop/status` metadata yanıtları kullanılır.
- Mapping çizgisi sadece frontend canvas üzerinde çizilir; backend annotated stream üretmez.

## Evre 13D – Overlay Demo Stabilization & UX Polish

Bu evrede canlı demo sırasında operatörün overlay ve kalibrasyon durumunu daha stabil, güvenli ve anlaşılır şekilde takip etmesi için frontend-only iyileştirmeler yapılmıştır:

- **Stabil Çizim Katmanı:** Resim tamamen yüklenmeden canvas overlay çizilmez. Pencere boyutu değiştiğinde overlay, HiDPI / `devicePixelRatio` uyumlu şekilde yeniden ölçeklendirilir.
- **Sarı/Turuncu Bölge Dışı Uyarısı:** El tanımlı bölge dışındayken bounding box sarı/turuncu (`#fbbf24` / `#f97316`) renkle çizilir ve operatörün elini bölgeye getirmesi için net bir görsel uyarı verilir.
- **Veri Stale Kontrolü:** Son başarılı el algılama verisi 3 saniyeden eskiyse durum "Veri eski"ye geçer ve canvas üzerinde görsel bir uyarı çizilir.
- **Duplicate Log Filtresi:** WebSocket üzerinden ardışık gelen aynı `no_observations` güncellemelerinin işlem günlüğünü (event log) spam'lemesi frontend'de filtrelenir.
- **Demo Kontrolleri (Frontend-only):** Overlay'i temizleme, son veriyi sabitleme (freeze), zone dışı durum simülasyonu ve debug metadata görünümünü değiştirme özellikleri backend endpoint çağırmadan, tamamen tarayıcı belleğinde çalışır.
- **Güvenli Metadata Kopyalama:** Whitelist alanları (`timestamp`, `overlay_status`, `hand_detected`, `bbox`, vb.) clipboard'a sızıntısız bir şekilde kopyalanır.

## Evre 17A/17B – Camera FPS & Preview Performance Optimization

Canlı kamera önizleme (MJPEG), algılama döngüsü (loop) ve arayüz rendering aşamalarında yapılan hız/akıcılık optimizasyonları ve ölçümleri de politikalara tam uyum gösterir:

- **Configurable Preview FPS & Quality Throttle:** Önizleme FPS limiti (`RAISETRACK_PREVIEW_MAX_FPS`) ve JPEG sıkıştırma kalitesi (`RAISETRACK_PREVIEW_JPEG_QUALITY`) dinamik olarak ortam değişkenleri ile ayarlanabilir hale getirilmiştir. Bu sınırlar min/max değerlerle kelepçelenmiştir (FPS: 1-60, JPEG: 40-95).
- **Controlled Skip Generator:** MJPEG stream üreticisi, kamera frame okuma sorunlarında veya gecikmelerinde yayını kesmek yerine kontrollü atlama (`asyncio.sleep(0.03)`) yaparak stabil bir stream yayını sağlar.
- **Diagnostics Probes Security:** 
  - `camera_performance_probe.py` aracı görüntü kaydı ve `cv2.imshow` yapmaz; sadece latency, frame standard deviation ve measured FPS değerlerini ölçer.
  - `preview_fps_probe.py` aracı token değerini maskeli tutar ve console loglarına asla açık kimlik yazmaz.
- **Raw Media Yasakları Korunur:** FPS optimizasyonunun hiçbir aşaması raw frame kaydı, snapshot endpoint, base64 data transferi veya video dosyası kaydı oluşturmaz.

