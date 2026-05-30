# RaiseTrack AI - Camera Source Diagnostics & Performance Optimization (Evre 17A/17B)

Bu rehber, OpenCV kamera kaynaklarının ve performanslarının (özellikle iPhone Continuity Camera) metadata-only şekilde analiz edilmesi ve optimize edilmesi için hazırlanmıştır.

## 1. Kamera Kaynak Analizi (Source Diagnostics)

Sistemdeki kullanılabilir kamera indekslerini ve temel çözünürlüklerini listelemek için:

```bash
python3.11 scripts/camera_source_diagnostics.py --sources 0,1,2,3,4
```

Bu araç size hangi indeksin hangi çözünürlük ve FPS aralıklarını sunduğunu bildirir.

## 2. Kamera Performans Ölçümü (Performance Probe)

Farklı çözünürlük ve hedef FPS seçeneklerinin (preset'ler) kamera üzerinde ne kadar stabil çalıştığını ölçmek ve en uygun akıcılık ayarını seçmek için `camera_performance_probe.py` aracını kullanın:

```bash
python3.11 scripts/camera_performance_probe.py --source 0 --presets 1920x1080@30,1280x720@30,1280x720@60 --samples 60
```

### Ölçülen Metrikler:
- **Actual Settings:** Kamera donanımı ve işletim sistemi tarafından gerçekten uygulanan çözünürlük ve FPS.
- **Measured Read Rate (FPS):** OpenCV'nin kameradan saniyede çekebildiği gerçek kare sayısı.
- **Average Latency (ms):** Bir karenin okunması için geçen milisaniye cinsinden ortalama süre.
- **Frame Variance (StdDev):** Kareler arasındaki okuma kararlılığı (düşük olması daha pürüzsüz akış sağlar).

### Sonuç Çıktısı:
```text
CAMERA PERFORMANCE PROBE COMPLETE
RECOMMENDED_PRESET: 1280x720@30
```

## 3. macOS ve iPhone Continuity Camera Optimizasyonu

macOS ve AVFoundation sürücüsü, kablosuz bağlantı veya düşük ışık koşullarında iPhone Continuity Camera (`source=0`) FPS değerini dinamik olarak düşürebilir (Örn: 1080p talep edilse dahi gerçekte 15 FPS verebilir).

### Önemli Tavsiyeler:
1. **720p vs 1080p Dengesi:** iPhone 14 Pro Max kamerasında `1280x720@30` ayarı, kablosuz ağlarda `1920x1080@15` ayarlarına göre çok daha yüksek akıcılık ve daha düşük kare gecikmesi sunar.
2. **Kablolu Bağlantı:** iPhone'u Mac'e USB-C / Lightning kablosu ile bağlamak, Wi-Fi üzerindeki Continuity Camera gecikmesini neredeyse sıfıra indirir ve kararlı 30 FPS sağlar.
3. **Işık Koşulları:** Düşük ışıklı ortamlarda Continuity Camera otomatik olarak FPS düşürür. Kaliteli bir akış için çalışma ortamını iyi aydınlatın.

## 4. Privacy Sınırı

Bu araçlar kesinlikle görüntü göstermez, frame kaydetmez, base64 üretmez ve disk üzerinde geçici dosya dahi yazmaz. Raporlar tamamen sayısal performans metadatalarından ibarettir.
