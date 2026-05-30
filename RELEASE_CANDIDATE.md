# RELEASE CANDIDATE (v1.0.0-rc2)

## Sürüm

- Proje: RaiseTrack AI / SözSıra AI
- Sürüm: `v1.0.0-rc2`
- Tür: Demo MVP Release Candidate Refresh
- Gizlilik modu: `metadata_only_no_frame_storage`

## Bu sürümde çalışanlar

- Türkçe moderatör dashboard ve canlı demo arayüzü
- Metadata-only queue ve event akışı
- MediaPipe hand observation adapter
- Live test zone ile canlı demo zinciri
- Preview session ticket / refresh / revoke akışı
- Homography-aware mapping zinciri
- Demo report JSON ve Markdown export
- Canlı önizleme üst katmanı (canvas overlay) ve stabilize el kutusu / merkez noktası gösterimi
- Canlı hizalama paneli (Guided Calibration UI) ve whitelisted metadata kopyalama
- Dashboard auth altyapısı ve timing side-channel korumalı token doğrulaması
- Kontrol endpoint koruması (POST `/camera/*`, `/loop/*`, `/events/*`, `/media-preview/*` JWT/Token kapısı)
- Hafif operatör rol denetimi (Operator Roles Lite)
- Final regresyon doğrulama betiği (`scripts/run_final_regression.py`)

## v1.0.0-rc2 Güncellemeleri

`v1.0.0-rc1` sonrasında sunum kararlılığını artırmak ve operatör paneli güvenliğini sıkılaştırmak amacıyla aşağıdaki özellikler başarıyla entegre edilmiştir:
- **Canvas Overlay & UX Polish:** Pencere yeniden boyutlandırma kararlılığı, HiDPI/Retina ekran desteği, el bölge dışındayken sarı/turuncu bounding box uyarıları, zaman aşımına uğramış veriler için stale data ("Veri eski") tespiti, canvas üst katmanının anlık temizlenebilmesi ve son başarılı gözlemin dondurulabilmesi (pinning).
- **Dashboard Auth:** Güvenli timing side-channel korumalı `secrets.compare_digest` token doğrulaması ve unverified durumlarda kontrol butonlarının gated devre dışı bırakılması.
- **Control Endpoint Protection:** Kamera başlatma/durdurma, loop ve events sıfırlama gibi kritik POST durum değiştiren tüm API uçlarının dependency ile yetkilendirme kapsamına alınması.
- **Operator Roles Lite:** Hafif konfigürasyon tabanlı `X-RaiseTrack-Dashboard-Role: operator` başlığı yetkilendirmesi.
- **Final Regression Command:** Tüm API, gizlilik ve paketleme testlerini tek adımda koşturan yeni regresyon motoru.

## Demo akışı

1. `start_live_demo.py --dry-run` ile ortam doğrulaması.
2. Dashboard açılışı: `/dashboard/`.
3. Erişim Durumu panelinden token ve operatör rolü doğrulaması.
4. Kamera + loop başlatma.
5. Canlı Önizleme Üst Katmanı üzerinde bbox, merkez noktası, zone polygonu ve mapping doğrulaması.
6. Canlı Hizalama Paneli üzerinden mapping metodunun ve koordinat farklarının tespiti.
7. Queue/event değişimlerinin metadata-only izlenmesi.
8. Demo Durumu kartından readiness kontrolü.
9. Demo report üretim ve export adımları.

## API özetleri

- Health ve temel endpointler: `/health`, `/zones`, `/queue`
- Detection/loop: `/detection/*`, `/loop/*`
- Calibration/homography: `/calibration/status`, `/calibration/homography`
- Preview policy/session: `/media-preview/*`
- Dashboard Auth: `/auth/dashboard/status`, `/auth/dashboard/verify`
- Demo report: `/demo/status`, `/demo/report`, `/demo/report/markdown`

## Dashboard özetleri

- Sistem durumu, canlı sıra, bölge haritası, işlem günlüğü
- Dashboard Auth & Erişim durum paneli
- Görüntü önizleme yetki paneli ve canlı MJPEG canvas overlay
- Kalibrasyon/homografi durum paneli ve Canlı Hizalama Paneli
- Demo Durumu ve Demo Raporu paneli
- Release etiketi: `RaiseTrack AI v1.0.0-rc2`

## Kalibrasyon/homografi durumu

- CalibrationService aktif
- HomographyService aktif
- Mapping chain: `original -> scale -> homography -> zone hit-test -> event/queue`
- `validate_calibration`, `compute_homography`, `homography_debug`, `live_homography_probe` komut zinciri ile doğrulanır

## Preview ve Auth güvenliği

- Varsayılan metadata-only ve local-first politika
- Raw legacy endpointler 404 kalır
- Snapshot/recording/base64 taşıması yok
- Preview session ticket kısa ömürlü ve memory-only
- Dashboard auth ve control endpoint koruması token/rol tabanlı
- Şifre/token değerleri API yanıtlarına veya loglara asla yazılmaz

## Rapor export

- `export_demo_report.py` ile JSON/Markdown export
- Raporlar anonim metadata taşır
- frame/image/video/base64/token/full session/full IP bilgisi taşımaz

## Bilinçli kapsam dışılar

- Yüz tanıma yok
- Kişi kimliği izlemesi yok
- Re-identification yok
- ByteTrack yok
- YOLO training/inference yok
- Çoklu kamera yok
- Snapshot/raw frame endpoint yok
- Recording yok
- Production deployment yok

## Final doğrulama komutları

```bash
python3.11 scripts/run_final_regression.py
python3.11 scripts/build_release_candidate.py --output release/raisetrack-ai-v1.0.0-rc2
python3.11 scripts/check_release_candidate.py --path release/raisetrack-ai-v1.0.0-rc2
python3.11 scripts/export_presentation_package.py --output release/presentation_package
```

## Known limitations

- Gerçek veritabanı login sistemleri (OAuth/UserDB) MVP kapsamında ertelenmiştir
- Çoklu kamera senaryosu kapsam dışı
- Saha ölçeği performans profiling kapsam dışı
- Gerçek mekan pilotu öncesi hukuki/KVKK değerlendirmesi gerekli
