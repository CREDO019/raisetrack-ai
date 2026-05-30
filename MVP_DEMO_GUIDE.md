# RaiseTrack AI – MVP Demo Rehberi

**Sürüm:** v0.6-dashboard-mvp  
**Hedef kitle:** Hoca, danışman, teknik arkadaş veya yatırımcı

> **Privacy notu (demo sırasında söyleyin):**  
> *"Bu sürümde görüntü gösterilmiyor, kaydedilmiyor; sadece anonim zone/event metadata işleniyor.  
> Yüz tanıma yok, kişi kimliği yok, video kaydı yok."*

---

## 1. Kurulum (ilk kez)

```bash
# Proje dizinine girin
cd raisetrack-ai

# Virtual environment oluştur ve aktif et
python3.11 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# Bağımlılıkları yükle
pip install -r requirements.txt
```

**Bağımlılıklar:** `fastapi`, `uvicorn`, `pydantic`, `opencv-python`, `mediapipe`, `httpx`, `pytest`  
Yeni bağımlılık gerektirmez, `urllib` yeterlidir.

---

## 2. Sunucuyu Başlat

```bash
# .venv aktif olmalı
uvicorn app.main:app --reload
```

**Beklenen çıktı:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

Sunucu hazır — `http://127.0.0.1:8000`

---

## 3. Health Kontrolü (opsiyonel)

```bash
curl http://127.0.0.1:8000/health
```

**Beklenen yanıt:**
```json
{
  "status": "ok",
  "service": "RaiseTrack AI",
  "version": "0.1.0",
  "privacy_mode": "metadata_only",
  "camera_enabled": false,
  "zones_loaded": 5,
  "storage": "ok"
}
```

---

## 4. Smoke Script (terminal doğrulaması)

```bash
# Ayrı bir terminalde — sunucu çalışırken
python3.11 scripts/demo_smoke.py
```

**Beklenen çıktı:**
```
RaiseTrack AI – Demo Smoke  [http://127.0.0.1:8000]
--------------------------------------------------
[PASS] health ok
[PASS] zones loaded: 5
[PASS] state reset
[PASS] mock sequence activated seat-a1
[PASS] ACTIVE_REQUEST confirmed: seat-a1
[PASS] queue count: 1
[PASS] assigned seat-a1
[PASS] queue reachable after assign
[PASS] served seat-a1
       summary: seat-a1 → state=SERVED, raise_count=1

DEMO PASS
```

Çıkış kodu `0` → başarılı.

---

## 5. Release Check Script

```bash
python3.11 scripts/check_release.py
```

**Beklenen çıktı:**
```
RaiseTrack AI – Release Check  [http://127.0.0.1:8000]
==================================================
[PASS] health → 200
[PASS] camera/status → 200
[PASS] zones → 200
[PASS] dashboard → 200
[PASS] /camera/frame → 404 (doğru: endpoint yok)
[PASS] /camera/snapshot → 404 (doğru: endpoint yok)
[PASS] /camera/stream → 404 (doğru: endpoint yok)
[PASS] events/reset → 200
[PASS] mock-sequence → ACTIVE_REQUEST
[PASS] queue count >= 1

RELEASE CHECK PASS
```

---

## 6. Dashboard (tarayıcı demo'su)

```
http://127.0.0.1:8000/dashboard/
```

### 6.1 Sistem Durumu Bar

Sayfanın üstünde 5 kart:
- **API:** ok
- **Kamera:** not_started *(kamera kasıtlı olarak başlatılmamış)*
- **Detection:** interface_only
- **Zone Sayısı:** 5
- **Sıra:** 0

### 6.2 Mock Demo Butonu

1. **"▶ Mock Demo (seat-a1)"** butonuna tıklayın.
2. `seat-a1` zone'u **Zone Haritası**'nda yeşil nabız efektiyle parlayacak.
3. **Canlı Sıra** panelinde `seat-a1` → `ACTIVE_REQUEST` görünecek.
4. Event Log'da `mock sequence activated seat-a1` kaydı görünecek.

> Demo sırasında söyleyin:  
> *"El kaldırma gerçek kamera olmadan simüle edildi. Sistem 1.6 saniye boyunca el kaldıran bir kişiyi tespit etti ve sıraya ekledi."*

### 6.3 Assign (Atama)

1. Canlı Sıra panelinde `seat-a1` kartındaki **"Ata"** butonuna tıklayın.
2. `seat-a1` durumu `ASSIGNED` olarak güncellenecek (sarı renk).

### 6.4 Served (Teslim)

1. `seat-a1` kartındaki **"Teslim"** butonuna tıklayın.
2. `seat-a1` durumu `SERVED` olarak güncellenecek.
3. Sıra boşalır.

### 6.5 State Reset

1. **"⚠ State Reset"** butonuna tıklayın.
2. Tüm zone'lar `IDLE` durumuna döner.
3. Demo başa dönmüş olur.

---

## 7. WebSocket Canlı Yayın (opsiyonel teknik demo)

Tarayıcı konsolunda (F12 → Console):

```javascript
const ws = new WebSocket("ws://127.0.0.1:8000/ws/events");
ws.onmessage = (e) => console.log(JSON.parse(e.data));
```

Ardından Mock Demo butonuna basın. Konsolda metadata-only event payload'ları görürsünüz:

```json
{
  "type": "event_update",
  "source": "mock",
  "event": { "zone_id": "seat-a1", "event_type": "raise_confirmed", ... },
  "queue": { "items": [...], "count": 1 }
}
```

> *"Payload'da frame, image, video veya base64 alanı yoktur. Sadece anonim zone_id ve event metadata'sı vardır."*

---

## 8. Testleri Çalıştır

```bash
pytest
```

**Beklenen:**
```
194 passed, 1 skipped
```

---

## 9. Demo Sırasında Vurgulanacak Privacy Cümleleri

| Bağlam | Söylenecek cümle |
|---|---|
| Başlangıçta | *"Bu sistem görüntü kaydetmiyor, yüz tanımıyor ve kişi kimliği tutmuyor."* |
| Dashboard açılırken | *"Gördüğünüz her şey sadece anonim koltuk kodu ve zaman bilgisi."* |
| Mock demo sırasında | *"El kaldırmayı simüle ettik; gerçek kamera olsaydı da aynı metadata akışı olurdu."* |
| WebSocket gösterirken | *"Payload'da görüntü verisi yok — sadece event_type, zone_id, timestamp."* |
| Sonunda | *"Kamera açık olsa bile frame kaydedilmiyor, dashboard'a gönderilmiyor."* |

---

## 10. Sık Karşılaşılan Sorunlar

| Sorun | Çözüm |
|---|---|
| `Connection refused` | `uvicorn app.main:app --reload` çalıştırın |
| `ModuleNotFoundError` | `source .venv/bin/activate` yapın |
| Zone sayısı 0 | `app/data/zones.example.json` dosyası var mı? |
| Dashboard boş geldi | Tarayıcı console'u kontrol edin, API erişilebilir mi? |
| `DEMO FAIL` | Health endpoint'i kontrol edin: `curl http://127.0.0.1:8000/health` |
