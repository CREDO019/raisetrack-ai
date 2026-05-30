# FINAL DEMO GUIDE (Evre 11A / 11B / 11C)

Bu rehber, sunum/juri öncesi RaiseTrack AI demosunu metadata-only guvenlik cizgisini bozmadan stabil sekilde calistirmak icindir.

## 1) Kurulum

```bash
cd raisetrack-ai
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2) Sunucuyu Baslatma

```bash
RAISETRACK_HOMOGRAPHY_ENABLED=true \
RAISETRACK_CALIBRATION_PATH="$PWD/configs/calibration.homography.example.json" \
python3.11 -m uvicorn app.main:app --reload
```

Dashboard:

- [http://127.0.0.1:8000/dashboard/](http://127.0.0.1:8000/dashboard/)

## 3) Sunum Oncesi Hazirlik

```bash
python3.11 scripts/start_live_demo.py --dry-run
python3.11 scripts/operator_checklist.py --base-url http://127.0.0.1:8000 --source 0
python3.11 scripts/final_demo_checklist.py --base-url http://127.0.0.1:8000
python3.11 scripts/final_project_audit.py
```

## 4) Kalibrasyon / Homografi Dogrulama

```bash
python3.11 scripts/validate_calibration.py --path configs/calibration.homography.example.json --require-homography-ready
python3.11 scripts/compute_homography.py --path configs/calibration.homography.example.json
python3.11 scripts/homography_debug.py --path configs/calibration.homography.example.json --x 1343 --y 449
python3.11 scripts/live_homography_probe.py \
  --calibration configs/calibration.homography.example.json \
  --zones app/data/zones.live_test.example.json \
  --x 1343 --y 449 --enable-homography
```

## 5) Dashboard Demo Akisi

1. **Açık/Koyu Tema Seçimi (Evre 16D):** Dashboard varsayılan olarak modern, kurumsal, göz yormayan **Açık Tema (Light Theme)** ile açılır. Görsel şov ve yapay neon parlamalardan arındırılmış bu temiz tema, gerçek salon ve okul operatör kullanımı için en yüksek okunabilirliği sunar. İhtiyaç durumunda sağ üstteki **"Koyu Tema"** veya **"Açık Tema"** butonuna basarak flat koyu operatör moduna da geçebilirsiniz.
2. **Split-Screen İki Kolonlu Operatör Yerleşimi (Evre 16E):** Dashboard artık tamamen yatay kaydırmadan arındırılmış, dikey sınırlandırılmış ve temiz bir hiyerarşik grid sistemine kavuşmuştur:
   - **Sol Kolon (Geniş Alan):** **Canlı Önizleme** (ve onun hemen altındaki **Overlay Kontrolleri**), **Canlı Hizalama Paneli** ve **Kamera Performansı** kartlarını bir araya toplar.
   - **Sağ Kolon (Dar Sabit Alan):** **Canlı Söz Sırası**, **Canlı Demo Kontrolleri**, **Güvenlik ve Yetki** (dashboard auth ve image preview policy tek kart altında birleştirilmiştir), **Algılama Modu** ve **Saha Pilot Kararı** kartlarını dikeyde hizalı sunar.
   - **Alt Bölüm:** **Bölge Haritası**, **Demo Raporu** ve **İşlem Günlüğü** (260px limitli scroll alanı) yan yana konumlanarak kusursuz bir operasyonel takip alanı sunar.
3. Kamera kaynagini dogrula (`source=0` veya uygun kaynak).
4. Onizleme tokenini gir, operator onayini isaretle ve kisa omurlu onizleme oturumu baslat.
5. `Canli Onizleme Ust Katmani` alaninda `Overlay Aktif` durumunu dogrula.
6. `Canli Hizalama Paneli` uzerinden mapping method, coordinate mismatch ve zone hit bilgisini kontrol et.
7. Elini zone icinde ve zone disinda test et; el kutusu, merkez noktasi, zone label ve mapping cizgisini izle.
8. `Hizalama metadatasini kopyala` ile yalnizca numeric/anonim debug bilgisini al.
9. Canli donguyu baslat ve `live-test-zone` icin queue'ya dususu goster.
10. Queue ve event durumunu metadata-only panelden takip et.
11. `Demo Durumu` bolumunden readiness bilgisini guncelle.
12. `Demo Raporunu Olustur` ve `Markdown Raporu Kopyala/Goruntule` adimlarini goster.

## 5A) Overlay Demo Provası (Evre 13D)

Canlı demo rehearsals (provalar) veya jüri sunumu sırasında stabiliteyi doğrulamak için aşağıdaki adımları sırayla icra edin:

1. **Önizleme Oturumu Hazırlığı:**
   - [http://127.0.0.1:8000/dashboard/](http://127.0.0.1:8000/dashboard/) adresini açın.
   - Görüntü Önizleme Yetkisi alanına şifreli token'ı girin ve "Önizleme Oturumu Oluştur" butonuna basarak yeşil `Bağlantı Aktif` durumunu görün.
   - "Önizlemeyi Başlat" butonuna tıklayarak canlı MJPEG akışının canvas overlay ile beraber yüklenmesini sağlayın.

2. **Çizim Katmanı Stabilizasyonu & HiDPI Kontrolü:**
   - Tarayıcı penceresinin boyutlarını değiştirin (resize yapın). Overlay canvas sınırlarının ve el kutusu/çizgilerin pixel-perfect olarak görüntüyle beraber ölçeklendiğini, HiDPI/Retina ekranlarda hiçbir sapma (mismatch) olmadığını doğrulayın.

3. **Zone Dışı Simülasyon Provası:**
   - Elinizi kameranın gördüğü ancak hiçbir zone geometrisinin (poligonun) olmadığı boş bir alana getirin.
   - Canvas üzerindeki el kutusunun otomatik olarak **sarı/turuncu** (`#fbbf24` / `#f97316`) renge döndüğünü ve label etiketinde "Zone dışında" ibaresinin belirdiğini gözlemleyin.
   - Eğer elinizi fiziksel olarak oynatamıyorsanız, yeni demo kontrollerinden **"Zone dışı uyarısını göster"** checkbox'ını işaretleyerek bu durumu frontend-only olarak simüle edin.

4. **Son Başarılı Veriyi Sabitleme (Pinning):**
   - Elinizi zone içindeyken (yeşil bbox) tutun ve **"Son veriyi sabitle"** checkbox'ını işaretleyin.
   - Elinizi kameradan çekin. Canvas overlay'in son algılanan el kutusunu, merkez noktasını ve yeşil renk durumunu dondurarak sabitlediğini doğrulayın.
   - Checkbox işaretini kaldırarak akışı canlı hale geri döndürün.

5. **Zaman Aşımı & Stale Data Uyarısı ("Veri Eski"):**
   - Canlı döngüyü veya kamerayı kapatarak yeni gözlem akışını durdurun.
   - 3 saniye geçtikten sonra canvas üst katmanının sol-alt köşesinde kırmızı renkli **"⚠️ Veri eski / Bağlantı zaman aşımı"** uyarısının çıktığını ve overlay status panelinde overlay durumunun **"Veri eski"** olarak güncellendiğini doğrulayın.

6. **Overlay Canvas'ı Temizleme (Hiding):**
   - Canlı sunum sırasında kafa karışıklığını gidermek veya sadece raw görüntüyü görmek için **"Overlay'i Temizle"** butonuna basın. Canvas'ın anında temizlendiğini gözlemleyin. Aynı butona tekrar basarak overlay'i geri getirin.

7. **Güvenli Metadata Kopyalama:**
   - Canlı Hizalama Paneli'nin altındaki **"Hizalama metadatası kopyala"** butonuna basın.
   - Panoda oluşan JSON metnini bir metin editörüne yapıştırıp denetleyin:
     - `timestamp`, `overlay_status`, `bbox`, `original_center`, `mapped_center` alanlarının doluluğunu doğrulayın.
     - `token`, `session_id`, `ip_address` like sensitive data are never clipboarded (whitelist protection).

## 5B) Dashboard Erişim Yetkilendirmesi & Güvenlik Provası (Evre 14A/14B)

Sunum sırasında moderatör panelini ve kontrol endpoints'ini yetkisiz erişime karşı koruyan token tabanlı dashboard auth sistemini doğrulamak için aşağıdaki adımları icra edin:

1. **Auth Sistemini Aktif Etme:**
   - Sunucuyu auth parametreleriyle başlatın:
     ```bash
     RAISETRACK_DASHBOARD_AUTH_ENABLED=true \
     RAISETRACK_DASHBOARD_TOKEN="demo-mod-sifre" \
     python3.11 -m uvicorn app.main:app --reload
     ```

2. **Panel Erişim Durumu Kontrolü:**
   - [http://127.0.0.1:8000/dashboard/](http://127.0.0.1:8000/dashboard/) adresini açın.
   - En üstteki **Dashboard Erişim Durumu** panelini inceleyin:
     - Yetkilendirme (Auth): `Açık`
     - Sadece Yerel (Local-only): `Aktif`
     - Token Gerekli: `Evet`
     - Son Doğrulama: `Doğrulanmadı`
     - Erişim İzni: `Kısıtlı` (Kırmızı)
   - Badge alanında kırmızı renkli `🔒 Korumalı` ibaresinin çıktığını doğrulayın.

3. **Gated Features Kontrolü:**
   - Doğrulama yapmadan önce demo ve kontrol butonlarının (Kamerayı Başlat, Canlı Döngüyü Başlat, Rapor Oluştur, Önizleme Oturumu Oluştur vb.) **disabled** (devre dışı) olduğunu doğrulayın.

4. **Hatalı Token Denemesi:**
   - "Dashboard Token" şifre giriş alanına yanlış bir şifre girin ve "Dashboard Erişimini Doğrula" butonuna basın.
   - Son Doğrulama alanının kırmızı renkli `Reddedildi`, Erişim İzni alanının `Kısıtlı` olarak güncellendiğini doğrulayın.
   - İşlem günlüğüne (event log) `Dashboard erişim yetkilendirmesi başarısız: Yetkisiz şifre.` uyarısının şifre değeri sızdırılmadan basıldığını teyit edin.

5. **Başarılı Doğrulama:**
   - Şifre alanına doğru şifreyi (`demo-mod-sifre`) girip "Dashboard Erişimini Doğrula" butonuna basın.
   - Son Doğrulama alanının `Başarılı`, Erişim İzni alanının yeşil renkli `İzin Verildi` olarak güncellendiğini görün.
   - Gated demo kontrollerinin (Kamerayı Başlat vb.) anında aktif hale gelerek (**enabled**) kullanıma açıldığını doğrulayın.
   - İşlem günlüğüne `Dashboard erişim yetkilendirmesi başarılı.` bilgisinin eklendiğini görün.

6. **Güvenlik Doğrulama Aracı:**
   - Sunucunun tüm auth, local-only ve sızıntısız dönüt politikalarını tam uyumlulukla test etmek için doğrulama aracını çalıştırın:
     ```bash
     python3.11 scripts/check_dashboard_auth.py
     ```
   - Çıktının `DASHBOARD AUTH CHECK PASS` verdiğini doğrulayın.

## 5C) Kontrol Endpoint Koruması & Operatör Rolleri Doğrulaması (Evre 14C/14D)

Hassas moderatör kontrol endpoint'lerini (Kamera, Loop, Event ve Preview Session yönetimi) ve operatör rollerini koruyan gelişmiş güvenlik katmanını doğrulamak için aşağıdaki adımları icra edin:

1. **Gelişmiş Auth ve Rol Korumasını Aktif Etme:**
   - Sunucuyu kontrol endpoint koruması ve rol kontrolü aktif olacak şekilde başlatın:
     ```bash
     RAISETRACK_DASHBOARD_AUTH_ENABLED=true \
     RAISETRACK_DASHBOARD_TOKEN="demo-mod-sifre" \
     RAISETRACK_DASHBOARD_AUTH_PROTECT_CONTROL_ENDPOINTS=true \
     RAISETRACK_DASHBOARD_AUTH_OPERATOR_ROLE_ENABLED=true \
     RAISETRACK_DASHBOARD_AUTH_ALLOWED_ROLES="operator" \
     python3.11 -m uvicorn app.main:app --reload
     ```

2. **Otomatik Yetki Başlıkları Denetimi:**
   - [http://127.0.0.1:8000/dashboard/](http://127.0.0.1:8000/dashboard/) adresini açın, doğru şifreyle giriş yapın.
   - Tarayıcının Network (Ağ) sekmesinden atılan API isteklerini (örn: POST `/camera/start` veya `/loop/start`) inceleyin:
     - İstek başlığında `X-RaiseTrack-Dashboard-Token: demo-mod-sifre` ve `X-RaiseTrack-Dashboard-Role: operator` başlıklarının otomatik olarak gönderildiğini ve isteğin başarıyla `200 OK` ile döndüğünü gözlemleyin.

3. **Yetkisiz/Rol Eksik İstekleri Simüle Etme (CLI ile):**
   - Sunucuya doğrudan şifresiz veya yanlış rol ile istek gönderildiğinde dönen sızıntısız hata yanıtlarını doğrulama aracını kullanarak test edin:
     ```bash
     python3.11 scripts/check_dashboard_auth.py --base-url http://127.0.0.1:8000 --token "demo-mod-sifre" --expect-enabled --expect-control-protection
     ```
   - Bu araç hem yerel TestClient hem de canlı sunucu düzeyinde korumanın eksiksiz olduğunu ve token sızıntısının engellendiğini onaylayarak `DASHBOARD AUTH CHECK PASS` vermelidir.

## 6) Demo Raporu Export

```bash
python3.11 scripts/export_demo_report.py \
  --base-url http://127.0.0.1:8000 \
  --format json \
  --output reports/demo/demo_report.json

python3.11 scripts/export_demo_report.py \
  --base-url http://127.0.0.1:8000 \
  --format markdown \
  --output reports/demo/demo_report.md
```

## 7) Preview Guvenligi

- Preview varsayilan kontrollu/local politika ile calisir.
- Overlay canvas sadece transient cizim yapar; recording/screenshot/export yoktur.
- El bbox ve merkez bilgisi numeric/anonim metadata'dir.
- Hizalama metadata copy goruntu, token, session id, full IP, frame veya base64 icermez.
- Overlay toggle kontrolleri frontend-only calisir ve raw endpoint cagirm dez.
- Raw endpointler (`/camera/frame`, `/camera/snapshot`, `/camera/stream`, `/loop/frame`, `/loop/snapshot`, `/loop/stream`) 404 kalmalidir.
- Raporlar goruntu/video/base64 veya kisi kimligi verisi icermez.

## 5D) Kamera Performansı & Önizleme Akıcılık Provası (Evre 17A/17B)

Demo veya jüri sunumu sırasında en yüksek kamera çözünürlüğü ve en akıcı FPS oranını yakalamak için aşağıdaki adımları sırayla icra edin:

1. **Kamera Donanım Performansını Ölçün:**
   - Sunumu yapacağınız bilgisayar ve kamerayı (Örn: iPhone Continuity Camera) bağlayın.
   - Terminalde performans ölçüm aracını çalıştırarak en kararlı preset değerini belirleyin:
     ```bash
     python3.11 scripts/camera_performance_probe.py --source 0 --presets 1920x1080@30,1280x720@30 --samples 60
     ```
   - Çıktıdaki `RECOMMENDED_PRESET` değerini not edin. Wi-Fi Continuity Camera için genellikle `1280x720@30` preset'i en akıcı ve düşük gecikmeli demoyu sunacaktır (1080p kablosuzda 15 FPS'e düşebilir).

2. **Dashboard Gelişmiş Ayarlarını Yapılandırın:**
   - Dashboard sol menüsündeki **Canlı Kamera Kaynağı** alanına gidin.
   - Önerilen çözünürlük ve FPS değerlerini girin (Genişlik: `1280`, Yükseklik: `720`, Kamera FPS: `30`).
   - Önizleme FPS değerini `30` (veya sistem performansına göre `15`) seçin.
   - Akıcılık Modunu **"Akıcı Demo (333ms)"** veya **"Hızlı Demo (250ms)"** olarak ayarlayın. Bu ayar, el algılama döngü sıklığını 250-333ms aralığına çekerek el bbox overlay akışını mükemmel derecede hızlandıracaktır.
   - **"Kamera Ayarlarını Uygula"** butonuna basarak ayarları kilitleyin.

3. **Kamera Performansı Panelinden Doğrulayın:**
   - "Kamerayı Başlat" butonuna basın ve canlandırmayı açın.
   - Hemen altındaki **Kamera Performansı** bilgi panelini denetleyin:
     - Kaynak: `webcam:0`
     - Backend: `AVFOUNDATION` (macOS üzerinde)
     - İstenen Çözünürlük: `1280x720` | Gerçek Çözünürlük: `1280x720`
     - İstenen FPS: `30` | Gerçek FPS: `30` (kablolu bağlantıda 30 FPS, zayıf kablosuzda 15 FPS görünebilir)
     - Önizleme FPS Limiti: `30 FPS` (veya `15 FPS`)
     - Canlı Döngü Aralığı: `250ms` (veya `333ms`)
     - Akıcılık Modu: `Hızlı Demo` veya `Akıcı Demo`
     - Continuity Camera: `Evet` (eğer AVFoundation ve webcam0 kullanılıyorsa)

4. **Önizleme FPS Verim Testi:**
   - Canlı önizleme akışının ağ / HTTP verimini ve FPS oranını ölçmek için backend çalışırken aşağıdaki komutu çalıştırın:
     ```bash
     python3.11 scripts/preview_fps_probe.py --base-url http://127.0.0.1:8000 --token dev-local-preview-token --seconds 5
     ```
   - Çıktıda `measured_fps: ...` değerinin önizleme FPS limitine yakın olduğunu ve `PREVIEW FPS PROBE PASS` verdiğini doğrulayın.

5. **Akıcılık Deneyimi:**
   - Kameranın karşısında elinizi hareket ettirin. Canlı döngü aralığı 250ms'ye ve önizleme FPS'i 30'a yükseltildiğinde, el kutusunun ve bölge (zone) mapping çizgilerinin kameradaki hareketinizle ne kadar akıcı ve anlık senkronize olduğunu jüriye gösterin.

## 8) Kapatma

Demo sonrasi:

```bash
python3.11 scripts/operator_checklist.py --base-url http://127.0.0.1:8000 --source 0
```

Ardindan sunucuyu durdurun.

## 9) Troubleshooting

- `camera_not_running`: kamera/start adimini tekrar calistirin.
- `model_asset_missing`: MediaPipe model yolunu kontrol edin.
- `homography_ready=false`: kalibrasyon dosyasini ve reprojection hatasini kontrol edin.
- `demo/status` hazir degil: `final_demo_checklist.py` ciktisindaki FAIL adimini duzeltin.

## 9A) Arayüz Teması Doğrulama & Sorun Giderme (Evre 16C)

Dashboard Açık/Koyu tema durumunu tarayıcı geliştirici konsolundan manuel doğrulamak için:

1. **Aktif Tema Durumu Sorgulama:**
   Tarayıcı konsolunda aşağıdaki komutu çalıştırın:
   ```javascript
   document.documentElement.getAttribute("data-theme")
   ```
   *Beklenen Çıktı:* `light` (Açık temadayken) veya `dark` (Koyu temadayken).

2. **Kalıcı Tema Hafıza (localStorage) Kontrolü:**
   Tarayıcı konsolunda aşağıdaki komutu çalıştırın:
   ```javascript
   localStorage.getItem("raisetrack-theme")
   ```
   *Beklenen Çıktı:* `light` veya `dark`. Sayfa yenilendiğinde bu değer okunarak tema durumu korunur.

## 9A) Büyük Salon Algılama Stratejisi Provası (Evre 18A)

Büyük salon, tiyatro ve geniş sunum alanları için tasarlanan ölçek analizini ve mod öneri mekanizmasını doğrulamak için aşağıdaki adımları icra edin:

1. **Önizleme / Canlı Demo Sınırları:**
   - Mevcut canlı demo ve yakın mesafe el algılama (MediaPipe Hands), kameranın gördüğü **yakın/orta alan** için uygundur.
   - Büyük salon senaryosunda (kameraların 15-20 metre uzağında elin 30px'ten küçük kalması halinde) daha güvenilir tespitler için bölgesel (zone-based) 2-4 kamera konumlandırması veya kol tespiti için YOLO / Pose Estimation modelleri önerilir.
   - Bu MVP ve pilot sistem kesinlikle yüz tanıma, kişi kimliği takibi veya re-identification yapmaz.

2. **Dashboard Algılama Modu Kartının İncelenmesi:**
   - Dashboard sağ panelinde yer alan **"Algılama Modu"** kartını bulun.
   - Kart içeriğindeki **Aktif Algılama Modu**, **Geniş Salon Önerisi** ve **Gizlilik Modu** değerlerinin doğru yansıdığını ve yeşil `aktif` badge'inin bulunduğunu doğrulayın.
   - Kartın en altındaki gizlilik uyarısının ("🔒 Bu sistemde yüz tanıma, kişi kimliği takibi yapılmaz") açık ve net şekilde yazıldığını teyit edin.

3. **CLI Teşhis Aracı ile Ölçek Tahmini (Scale Estimation):**
   - Terminalde aşağıdaki komutu çalıştırarak uzaktaki bir elin (20px) ve bir salon senaryosunun analizini simüle edin:
     ```bash
     python3.11 scripts/estimate_detection_scale.py --frame-width 1280 --frame-height 720 --hand-size-px 20 --venue-type hall
     ```
   - *Beklenen Çıktı:* `RECOMMENDED MODE: far_raised_hand_mode` ve son satırda `ESTIMATE DETECTION SCALE COMPLETE`.
   - Benzer şekilde yakın mesafe masa başı senaryosunu doğrulamak için çalıştırın:
     ```bash
     python3.11 scripts/estimate_detection_scale.py --frame-width 1280 --frame-height 720 --hand-size-px 60 --venue-type desk
     ```
   - *Beklenen Çıktı:* `RECOMMENDED MODE: near_hand_mode` and `ESTIMATE DETECTION SCALE COMPLETE`.

## 9B) Saha Doğrulama Paketi & Pilot Hazırlığı Provası (Evre 18B)

Gerçek salon veya sınıf kurulumuna çıkmadan önce, operatörün kamera yerleşimi ve el algılama başarısını ölçmek amacıyla şu adımları izleyin:

1. **Saha Planı Hazırlama (Validation Plan):**
   - Aşağıdaki komutla yapılandırma dosyasından saha test planını üretin:
     ```bash
     python3.11 scripts/field_validation_plan.py --config configs/field_validation.example.json
     ```
   - *Beklenen Çıktı:* Çözünürlük, test mesafeleri, başarı sınırları ve son satırda `FIELD VALIDATION PLAN READY`.
   - JSON çıktısı için `--json` parametresini ekleyebilirsiniz.

2. **Uygunluk Skoru Hesaplama (Readiness Score):**
   - Saha testleri esnasında ölçülen piksel değerleri ve isabet durumlarına göre uygunluk derecesini belirleyin:
     ```bash
     python3.11 scripts/field_readiness_score.py --frame-width 1280 --frame-height 720 --person-height-px 220 --hand-size-px 35 --zone-hit true --queue-hit true --preview-fps 25
     ```
   - *Beklenen Çıktı:* `Readiness Score`, `Readiness Level` (Örn: `READY_FOR_MVP_DEMO` veya `PARTIAL_READY`) ve son satırda `FIELD READINESS SCORE COMPLETE`.
   - Bu araçlar tamamen anonim metadata ile çalışır; hiçbir görüntü kaydetmez veya sızdırmaz.

## 9C) Saha Pilot Raporu Dışa Aktarma ve Go/No-Go Denetimi (Evre 18C)

Saha doğrulama testlerinin sayısal metadatayı içeren raporunu üretmek ve güvenlik ile Go/No-Go karar doğruluğunu denetlemek için aşağıdaki adımları icra edin:

1. **Örnek Yapılandırma Dosyası Doldurma:**
   - Saha testleri bittiğinde toplanan ölçümler (mesafe, piksel yükseklikleri, zone ve queue başarı durumları) `configs/venue_test_report.example.json` şablonuna girilir.

2. **Raporu Markdown Formatında Dışa Aktarın:**
   ```bash
   python3.11 scripts/export_field_pilot_report.py \
     --input configs/venue_test_report.example.json \
     --output reports/field/field_pilot_report.md \
     --format markdown
   ```
   - Çıktının sonunda `FIELD PILOT REPORT EXPORT COMPLETE` yazısının çıktığını doğrulayın.

3. **Raporu JSON Formatında Dışa Aktarın:**
   ```bash
   python3.11 scripts/export_field_pilot_report.py \
     --input configs/venue_test_report.example.json \
     --output reports/field/field_pilot_report.json \
     --format json
   ```
   - JSON formatında da `overall_score` ve `decision` alanlarının doğru hesaplandığını ve en sonda `FIELD PILOT REPORT EXPORT COMPLETE` basıldığını teyit edin.

4. **Raporun Güvenlik ve Go/No-Go Kararını Denetleyin:**
   ```bash
   python3.11 scripts/check_field_pilot_report.py --path reports/field/field_pilot_report.md
   ```
   - Bu denetim, üretilen raporda `base64`, `token`, `session_id`, `ip_address`, `image_path` gibi yasaklı kişisel veri ya da güvenlik açığı sızıntısı olmadığını ve geçerli bir Go/No-Go kararının yer aldığını kontrol eder.
   - Başarılı durumda `FIELD PILOT REPORT CHECK PASS` basıldığını teyit edin.

## 9D) Saha Pilot Raporu Dashboard Entegrasyonu Provası (Evre 19A)

Moderatör panelinin sağ sütununa eklenen "Saha Pilot Kararı" panelinin işlevlerini ve Go/No-Go karar mekanizmasını jüriye/kullanıcılara şu adımlarla sunun:

1. **Dashboard Erişimini Açın ve Doğrulayın:**
   - [http://127.0.0.1:8000/dashboard/](http://127.0.0.1:8000/dashboard/) adresine gidin.
   - Sağ panelin altındaki **Saha Pilot Kararı** kartını bulun.

2. **Dinamik Veri ve Go/No-Go Durumunun İncelenmesi:**
   - Kart üzerinde aşağıdaki alanların asenkron olarak doğru yüklenip güncellendiğini doğrulayın:
     - **Karar:** `KISMEN HAZIR` (veya rapor skoru durumuna göre `HAZIR` / `HAZIR DEĞİL`)
     - **Skor:** `63 / 100` (veya raporun ortalama skoru)
     - **Mekân Türü:** `Sınıf / Küçük Salon` (classroom_or_small_hall)
     - **Gizlilik Beyanları:** `Onaylandı` (`privacy_confirmed`), `Yok (Kayıtsız)` (`no_recording_confirmed`) ve `Yok (Anonim)` (`no_identity_tracking_confirmed`)
     - **Önerilen Sonraki Aksiyon:** Karar seviyesine göre üretilen otomatik aksiyon açıklaması (Örn: *Kamerayı zone alanlarına daha da yaklaştırın...*)

3. **Saha Raporunu Yenileme:**
   - **"Saha Raporunu Yenile"** butonuna basın.
   - Sol alttaki İşlem Günlüğüne `Saha pilot raporu yenileniyor...` ve ardından `Saha pilot raporu başarıyla yenilendi.` loglarının sızıntısız şekilde düştüğünü görün.

4. **Ham Rapor Özetini Görüntüleme:**
   - **"Rapor Özetini Göster"** butonuna basın.
   - Butonun altında, veritabanı veya şifre sızıntısından tamamen arındırılmış ham JSON özet metninin (`reports/field/field_pilot_report.json` veya fallback `venue_test_report.example.json` içeriği) açıldığını doğrulayın.
   - **"Rapor Özetini Gizle"** butonuna basarak bu önizlemeyi kapatın.

## 10) Release Candidate Paketleme & Regresyon

```bash
# Tek komutla tüm sistem regresyonunun doğrulanması
python3.11 scripts/run_final_regression.py --base-url http://127.0.0.1:8000

# Release adımları
python3.11 scripts/build_release_candidate.py --output release/raisetrack-ai-v1.0.0-rc2
python3.11 scripts/check_release_candidate.py --path release/raisetrack-ai-v1.0.0-rc2
python3.11 scripts/export_presentation_package.py --output release/presentation_package
```

Bu adimlar final sunum dosyalarini tek klasorde toplar ve package privacy kontratini kontrol eder.

