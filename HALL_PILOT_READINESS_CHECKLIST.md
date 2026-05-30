# Hall Pilot Readiness Checklist - SözSıra AI / RaiseTrack AI

Bu checklist, gerçek salon ortamına çıkmadan önce operatörün tüm teknik, operasyonel ve güvenlik akışlarını doğrulamak için kullanması gereken kontrol listesidir.

---

## 1. Kamera ve Yayın Akışı Kontrolü
- [ ] Kamera fiziksel olarak çalışıyor ve görüntü akışı alınıyor.
- [ ] Çözünürlük ve FPS ayarları 1280x720@30 FPS veya hedeflenen performansta.
- [ ] Önizleme akış hızı (Preview FPS) stabil ve >= 15 FPS değerinde.
- [ ] iPhone Continuity Camera veya harici webcam bağlantısı kabloyla kilitlenmiş durumda.

## 2. Algılama ve Kalibrasyon Akışı Kontrolü
- [ ] MediaPipe Hands yakın mesafede (<3m) el kutusunu ve merkez noktasını çiziyor.
- [ ] Hizalama paneli `homography_ready = true` ve reprojection error değerleri makul seviyede (< 5.0).
- [ ] Zone poligon koordinatları salondaki gerçek koltuk/sıra alanlarıyla birebir uyuşuyor.
- [ ] Uzak mesafeler için `DetectionModeService` kararlı ölçek önerileri üretiyor.

## 3. Dashboard ve Operatör Kontrolleri
- [ ] Dashboard auth ve preview session ticket mekanizması stabil çalışıyor.
- [ ] El zone içine girdiğinde "Söz İsteği Aktif" (CANDIDATE/ACTIVE_REQUEST) durumuna geçiyor.
- [ ] Operatör Söz Sırası paneli üzerinden sıraya atama (`assign`) ve tamamlama (`served`) işlemlerini başarıyla yapabiliyor.
- [ ] "Hizalama metadatası kopyala" butonu hassas şifre/ip bilgisi sızdırmadan temiz JSON kopyalıyor.

## 4. Güvenlik ve Gizlilik Denetimleri
- [ ] Tüm legacy raw endpoints (`/camera/frame`, `/camera/snapshot`, `/camera/stream` vb.) kesinlikle 404 döner.
- [ ] Ortam değişkeni `production_allowed=false` olarak kilitlenmiştir (güvenli local-only).
- [ ] Salondaki katılımcılara "Yüz tanıma, kişi kimliği takibi veya video kaydı yapılmadığı" yönündeki gizlilik bilgilendirmesi yapılmıştır.
- [ ] Dashboard toDataURL/getImageData gibi canvas okuma yeteneklerinden tamamen arındırılmıştır.
