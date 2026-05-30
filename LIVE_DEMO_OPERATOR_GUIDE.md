# RaiseTrack AI - Canlı Demo Operatör Rehberi

Bu rehber, Türkçe dashboard ile canlı el kaldırma demosunu güvenli ve tekrarlanabilir şekilde çalıştırmak içindir.

## Amaç

Canlı demo sırasında kamera yalnızca input source olarak kullanılır. Sistem görüntü göstermez, frame kaydetmez, snapshot/stream endpoint'i sağlamaz ve sadece anonim zone/event/queue metadatası üretir.

## Ön Hazırlık

- MediaPipe model dosyası beklenen yerde olmalı: `models/mediapipe/hand_landmarker.task`
- Canlı test zone dosyası hazır olmalı: `app/data/zones.live_test.example.json`
- Dashboard adresi: `http://127.0.0.1:8000/dashboard/`
- Kamera izni Terminal, VS Code veya kullanılan uygulama için açık olmalı.

## iPhone Arka Kamera Önerisi

iPhone 14 Pro Max arka kamerası demo için tercih edilebilir. macOS bunu Continuity Camera olarak gösterebilir ve OpenCV tarafında `source=0` olarak gelebilir.

Kontrol notları:

- iPhone ve Mac aynı Apple ID ile bağlı olmalı.
- Bluetooth ve Wi-Fi açık olmalı.
- iPhone'da Süreklilik Kamerası açık olmalı.
- Telefon sabit durmalı ve arka kamera demo alanına bakmalı.
- Source kesin cihaz adı vermez; `camera_source_diagnostics.py` ile çözünürlük/fps/backend metadatasını kontrol edin.

## Kolay Başlatma

Önce canlı zone dosyasını ve çalıştırma komutunu doğrulayın:

```bash
python3.11 scripts/start_live_demo.py --create-zone --print-command
```

Sunucuyu doğrudan başlatmak için:

```bash
python3.11 scripts/start_live_demo.py --create-zone --run-server
```

Sunucu açıkken operatör checklist'i:

```bash
python3.11 scripts/operator_checklist.py \
  --base-url http://127.0.0.1:8000 \
  --source 0
```

Beklenen sonuç:

```text
OPERATÖR CHECKLIST PASS
```

## Dashboard Akışı

1. Dashboard'u açın: `http://127.0.0.1:8000/dashboard/`
2. Kamera kaynağını `0` olarak bırakın veya test edilen source değerini yazın.
3. `Kamerayı Başlat` düğmesine basın.
4. Algılama motoru olarak `mediapipe` seçili olsun.
5. `Canlı Döngüyü Başlat` düğmesine basın.
6. Elinizi 2-3 saniye kameranın gördüğü alanda sabit tutun.
7. `Canlı Söz Sırası` panelinde `live-test-zone` görünmesini bekleyin.
8. Moderatör akışı için `Ata` ve `Tamamlandı` düğmelerini deneyin.
9. Demo sonunda `Canlı Döngüyü Durdur` ve `Kamerayı Durdur` düğmelerine basın.

## Queue'ya Düşmezse

- Kamera `running` durumda mı kontrol edin.
- `RAISETRACK_MEDIAPIPE_HAND_MODEL_PATH` doğru model dosyasını gösteriyor mu kontrol edin.
- El kamera görüşünde ve yeterince aydınlık mı kontrol edin.
- `live-test-zone` yüklü mü kontrol edin.
- El merkezi geniş live zone dışına düşüyorsa `create_live_test_zone.py` ile zone sınırlarını genişletin.
- 1.5 saniyelik state machine doğrulaması için eli kısa değil, 2-3 saniye sabit tutun.

## Kapatma

Dashboard üzerinden:

1. `Canlı Döngüyü Durdur`
2. `Kamerayı Durdur`
3. Gerekirse terminalde `Ctrl+C`

## Gizlilik Sınırları

- Canlı video gösterilmez.
- Frame, fotoğraf veya video diske yazılmaz.
- API response içinde frame/image/video/base64 yoktur.
- `/camera/frame`, `/camera/snapshot`, `/camera/stream`, `/loop/frame`, `/loop/snapshot`, `/loop/stream` endpointleri yoktur.
- Yüz tanıma ve kişi kimliği takibi yapılmaz.

## Görüntü Önizleme Kapısı

Evre 9A ile yalnızca policy kapısı hazırlanmıştır. Görüntü önizleme varsayılan olarak kapalıdır ve dashboard metadata-only kalır.

Policy durumunu görmek için:

```bash
curl http://127.0.0.1:8000/media-preview/status
```

### Evre 9A.1 – Preview Güvenlik Sözleşmesi

Preview özelliğini etkinleştirmeden önce aşağıdaki belgeler okunmalıdır:

- [PREVIEW_THREAT_MODEL.md](./PREVIEW_THREAT_MODEL.md) — Tehdit modeli
- [PREVIEW_OPERATOR_CONSENT.md](./PREVIEW_OPERATOR_CONSENT.md) — Operatör onay checklist'i
- [PREVIEW_AUDIT_POLICY.md](./PREVIEW_AUDIT_POLICY.md) — Audit sözleşmesi

Policy doğrulama:

```bash
python3.11 scripts/check_preview_policy.py
```

Beklenen çıktı: `PREVIEW POLICY CHECK PASS`

Önizleme ileride ayrı bir faz kararıyla değerlendirilirse yalnızca local istemci, token doğrulaması ve açık operatör izni ile açılabilir. Snapshot, stream ve recording bu evrede kapalıdır.

### Evre 9B.1 – Dashboard Handshake Sorgulama Adımları

1. **Dashboard'u Açın:** Tarayıcıdan `http://127.0.0.1:8000/dashboard/` adresine gidin.
2. **Görüntü Önizleme Yetkisi Panelini Bulun:** "Söz Sırası" listesinin hemen üzerinde yeni entegre edilmiş yetki süzgeci durumunu göreceksiniz.
3. **Yetki Sorgusunu Test Edin:**
   - Şifreli / Gizli token değerini **Önizleme Token** alanına girin.
   - `PREVIEW_OPERATOR_CONSENT.md` kurallarını kabul ettiğinizi teyit etmek için **Operatör Onayı** kutusunu işaretleyin.
   - **Önizleme Yetkisini Test Et** butonuna basın.
4. **Sonuçları İnceleyin:**
   - Panel üzerindeki durum alanlarında `Hazır` (yeşil) veya `Reddedildi` (kırmızı) durumunu ve Türkçe detaylı ret gerekçesini gözlemleyin.
   - **Gizlilik Notu:** Yapılan bu sorgulama tamamen **metadata-only**'dir; asla görüntüyü ekrana yansıtmaz veya diske kaydetmez. Girilen token şifresi Event Log'da asla loglanmaz.

---

## Evre 9D – Yerel Önizleme Görüntüleyicisi (Session Ticket)

### Ön Koşullar

Aşağıdaki ortam değişkenlerinin ayarlanmış olması gerekir:

```bash
export RAISETRACK_MEDIA_PREVIEW_ENABLED=true
export RAISETRACK_MEDIA_PREVIEW_ALLOW_STREAM=true
export RAISETRACK_PREVIEW_TOKEN="dev-local-preview-token"
```

### Adım Adım Kullanım

1. Dashboard'u açın: `http://127.0.0.1:8000/dashboard/`
2. **"Görüntü Önizleme Yetkisi"** bölümünde token girin ve operatör onayını işaretleyin.
3. **"Yerel Önizleme Görüntüleyicisi"** bölümüne geçin.
4. **"Önizleme Oturumu Oluştur"** butonuna basın.
   - Başarıyla: Session durumu `Oturum hazır · 120s · ID: xxxxxxxx…` gösterir.
   - Başarısız: Ret gerekçesi Türkçe olarak görüntülenir.
5. **"Önizlemeyi Başlat"** butonuna basın → Canlı MJPEG görüntü panelde görünür.
6. Kalibrasyon/demo işlemi bitince **"Önizlemeyi Durdur"** butonuna basın.
   - img.src temizlenir, session belleekten silinir.

### Güvenlik Notları

- **Token URL'ye yazılmaz** — sadece `X-RaiseTrack-Preview-Token` header olarak gönderilir.
- **session_id** gerçek token değildir; 120 saniye sonra otomatik geçersiz olur.
- Session farklı IP'den kullanılamaz.
- **Recording yoktur** — görüntü sadece ekranda gösterilir, kaydedilmez.
- Snapshot, base64, yüz tanıma, kişi kimliği yoktur.

### Sorun Giderme

| Sorun | Olası Neden | Çözüm |
|-------|-------------|--------|
| "Önizleme etkin değil" | `RAISETRACK_MEDIA_PREVIEW_ENABLED` kapalı | Env değişkenini `true` yapın |
| "Stream izni yok" | `RAISETRACK_MEDIA_PREVIEW_ALLOW_STREAM` kapalı | Env değişkenini `true` yapın |
| "Token hatalı" | Yanlış token girildi | Doğru token değerini girin |
| "Operatör onayı gerekli" | Checkbox işaretlenmedi | Onay kutusunu işaretleyin |
| Session oluştu ama görüntü gelmedi | Kamera başlatılmadı | `/camera/start` çağırın veya dashboard'dan kamerayı başlatın |
| Session süresi doldu | 120 saniye geçti | Yeni session oluşturun |

## Evre 9E – Önizleme Oturum Yönetimi & Denetim Logları (Refresh & Revoke)

Evre 9E ile gelen gelişmiş oturum kontrol butonları ve canlı geri sayım (TTL countdown) sayacı ile önizleme süreci daha esnek hale getirilmiştir:

### Oturum Süresini Uzatma (Refresh)

1. Bir önizleme oturumu oluşturup canlı önizlemeyi başlattığınızda, oturum durumunda kalan süreyi saniye bazında `⏱` işaretiyle görebilirsiniz.
2. Oturum süresinin dolmasına az kaldığında (varsayılan 120s sürenin bitimine doğru), **"Oturumu Yenile"** butonuna basarak süreyi yeniden tam (120s) haline getirebilirsiniz.
3. Bu işlem sırasında sisteme tekrar token girmenize gerek yoktur. Sunucu, aktif istemci IP'sini ve geçerli `session_id`'yi doğrulayarak oturumu güvenle uzatır.

### Oturumu Manuel Sonlandırma (Revoke)

1. Kalibrasyon veya demo çalışması tamamlandığında, oturum süresinin kendiliğinden bitmesini beklemek yerine **"Oturumu İptal Et"** butonuna basarak oturumu sunucu belleğinden hemen silebilirsiniz.
2. Bu işlem hem önizleme akışını sonlandırır, hem de oluşturulan `session_id` biletini anında geçersiz kılarak gelecekteki erişim isteklerini engeller.

### Otomatik Süre Aşımı Koruması

- Eğer oturum yenilenmezse ve süre `0s` değerine ulaşırsa, tarayıcı arka planda MJPEG akış bağlantısını keser, `img.src` değerini temizler ve arayüzü "Oturum süresi doldu" şeklinde günceller.
- Bu sayede kameranın açık unutulması riski engellenmiş olur.

### Denetim Günlüğü (Audit Logs) İzleme

- Sunucuda tutulan en son 20 denetim kaydını tarayıcı üzerinden `GET /media-preview/audit/recent` adresine istek atarak inceleyebilirsiniz.
- Bu loglarda oturum oluşturma, yenileme ve iptal isteklerinin yanı sıra MJPEG akış denetimlerinin Türkçe durum raporları maskeli olarak (`session_id_masked` ve normalized `client_host_masked` formatında) gösterilmektedir.

