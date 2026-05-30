# RaiseTrack AI – Annotation Guide

**Evre:** 7A – Veri Seti ve Etiketleme Stratejisi  
**Format:** YOLO Bounding Box (`.txt`)  
**Sınıflar:** `person (0)`, `raised_hand (1)`, `ambiguous (2)`

---

## YOLO Bounding Box Formatı

Her görüntü için bir `.txt` dosyası oluşturulur. Dosya adı görüntü adıyla aynıdır.

```
<class_id> <x_center> <y_center> <width> <height>
```

- Tüm değerler **0.0 – 1.0** arasında normalleştirilmiş görüntü koordinatlarıdır.
- `x_center`, `y_center`: bbox'ın merkez noktası (görüntü genişliği/yüksekliğine bölünmüş).
- `width`, `height`: bbox'ın genişlik ve yüksekliği (görüntü boyutuna bölünmüş).
- Her satır bir nesneyi temsil eder.
- Etiketlenecek nesne yoksa dosya **boş** bırakılır (silinmez).

**Örnek:**
```
1 0.512 0.324 0.089 0.201
0 0.512 0.550 0.130 0.420
2 0.750 0.280 0.070 0.150
```

→ `raised_hand` (0.512, 0.324), `person` (0.512, 0.550), `ambiguous` (0.750, 0.280)

---

## Sınıf Başına Etiketleme Kuralları

### Sınıf 0 — `person`

**Ne etiketlenir?**
- Kişinin üst bedeni: omuzdan başa kadar (veya omuzdan bele kadar görünüyorsa).
- Oturan kişilerde koltuk arka planı dahil edilmez.

**Box boyutu:**
- Baş ve her iki omuz bbox içinde kalmalıdır.
- Koltuk arkalığı veya masa dahil edilmemelidir.
- Alt sınır: en az omuz seviyesine kadar.

**Ne etiketlenmez?**
- Sadece el görünüyor, gövde yok → `person` eklenmez.
- Kişi tamamen oklüze → etiketleme yok.
- Kişi frame kenarında > % 50 kırpılmış → etiketleme yok.

```
✔ Doğru          ✘ Yanlış
┌─────────┐      ┌───────────────┐
│  ●      │      │  ●            │
│  /\     │      │  /\           │
│ /  \    │      │ /  \          │
└─────────┘      │  (koltuk)     │
                 │  [masa]       │
                 └───────────────┘
```

---

### Sınıf 1 — `raised_hand`

**Kesin el kaldırma kriterleri (hepsi sağlanmalı):**

1. El **baş veya omuz seviyesinin üzerinde** olmalı.
2. Kol yukarıya doğru uzanmış veya dirsek hafif bükülü olmalı.
3. Söz isteme niyeti bağlamdan okunabilir (sınıf, sunum, panel ortamı).

**Ne etiketlenir?**
- El ve bileği kapsayan bbox (parmak ucundan bileğe kadar).
- Kol görünüyorsa: el + ön kol bbox'a dahil edilebilir (tutarlı olmalı).

**Box boyutu:** Sıkı (tight) — el etrafında maximum 10–15 piksel boşluk.

**Ne etiketlenmez?**
- El omuz seviyesinin altında → `raised_hand` değil, `person` veya `ambiguous`.
- Sadece parmaklar görünüyor, bilek belli değil → `ambiguous`.
- Kısmen oklüze, gerçek el mi belirsiz → `ambiguous`.

**Örnek senaryolar:**

| Durum | Etiket |
|---|---|
| El yukarıda, kol düz | `raised_hand` ✔ |
| El omuz hizasında, yatay | `ambiguous` |
| El yukarıda ama masa arkasında kısmen gizli | `raised_hand` (yeterli görünürlük varsa) |
| El yukarıda ama arka sıra, 5 piksel | `raised_hand` (küçük olsa da etiketle) |

---

### Sınıf 2 — `ambiguous`

**Ambiguous olarak etiketlenen durumlar:**

| Hareket | Açıklama |
|---|---|
| Saç düzeltme | El baş üzerinde ama söz isteme niyeti yok |
| Baş kaşıma | El alına veya başa dokunuyor |
| Esneme | Kollar yukarı açılmış |
| Telefon tutma | El yukarıda, nesne var |
| İşaret etme | Kişi bir şeyi gösteriyor |
| Omuz germe | Kollar yan açılmış |
| Kısmi görünüm | El görülüyor ama bağlam belirsiz |

**Önemli:** `ambiguous` modeli yanlış pozitif üretmekten korur. Şüpheli her durum `ambiguous` olarak işaretlenmelidir.

---

## Zor Durumlar ve Çözümleri

### 1. Kısmi Oklüzyon

| Durum | Kural |
|---|---|
| El başka kişinin omzunun arkasında, % 30'u görünüyor | `raised_hand` — görünen kısım yeterli |
| El tamamen gizli, sadece kol görünüyor | `ambiguous` |
| Gövde % 60'tan fazla oklüze | `person` etiketlenmez |

### 2. Arka Sıra Küçük Hedef

- Küçük hedefler mutlaka etiketlenmelidir (model onları öğrensin).
- Box en az 5×5 piksel büyüklüğünde olmalıdır.
- 5 pikselden küçük → etiketleme yok.

### 3. Bulanık El (Motion Blur)

- Hafif bulanık ama el açıkça görülüyorsa → etiketle.
- Çok bulanık, el mi kol mu belli değil → `ambiguous`.
- Çok bulanık, hiçbir şey ayırt edilemiyorsa → etiketleme yok.

### 4. Düşük Işık

- Gece sahne, karanlık köşe: görüntü etiketleme yapılabilecek kadar açık değilse o frame atlanır.
- Threshold: annotation yapan kişi etiket koyarken emin olmalıdır. Şüphe → `ambiguous`.

### 5. Birden Fazla Kişi El Kaldırıyor

- Her kişi için ayrı `raised_hand` bbox.
- Her kişi için ayrı `person` bbox.
- Bbox'lar üst üste binebilir — sorun değil.

### 6. Kamera Açısı / Perspektif

- Çok geniş açıdan arka sıra küçük görünüyorsa → etiketle ama küçük box kabul edilir.
- Fisheye veya çok geniş açı → bu evrede annotation yapılmaz, not düşülür.

---

## Etiketleme Araçları

| Araç | Platform | Not |
|---|---|---|
| **CVAT** | Web/Self-hosted | Takım işi için ideal, interpolation desteği |
| **Labelimg** | Desktop | Basit, hızlı, YOLO formatı native |
| **Roboflow** | Web (SaaS) | Augmentation ve export kolaylığı |
| **Label Studio** | Web/Self-hosted | Esnek, çok format |

**Önerilen:** Pilot aşama → Labelimg. Takım büyüdükçe → CVAT veya Roboflow.

---

## Etiketleme İş Akışı

```
1. Frame çıkarma
   └─▶ scripts/prepare_dataset.py (Evre 7B)

2. Annotation
   ├─▶ Annotator A: ilk etiketleme
   └─▶ Annotator B: kalite kontrolü (QC)

3. QC kontrolleri
   ├─▶ Box sıkılığı kontrol (çok geniş box?)
   ├─▶ Sınıf doğruluğu (ambiguous atlanmış mı?)
   ├─▶ Boş label dosyası (gerçekten boş mu?)
   └─▶ scripts/validate_annotations.py (Evre 7B)

4. Export
   └─▶ YOLO .txt formatında data/yolo/ altına
```

---

## Kalite Kuralları Özeti

| ✔ Yapılacak | ✘ Yapılmayacak |
|---|---|
| Sıkı bbox (tight) | Çok geniş bbox (loose) |
| Emin olunca etiket | Belirsizse `ambiguous` |
| Her `raised_hand` için `person` bbox | `person` olmadan `raised_hand` |
| Küçük hedefi de etiketle | Zor olduğu için atla |
| Boş dosya bırak (nesne yok) | Dosyayı sil |
| Tek stil — tutarlı | Her annotator farklı stil |

---

## Örnek Annotation Dosyası

**Görüntü:** `session_001_frame_0042.jpg`  
**İçerik:** Bir öğrenci el kaldırıyor, iki kişi görünüyor.

```
# session_001_frame_0042.txt
1 0.523 0.218 0.082 0.175   # raised_hand — öğrenci 1
0 0.523 0.440 0.125 0.380   # person      — öğrenci 1 (gövde)
0 0.310 0.450 0.118 0.360   # person      — öğrenci 2 (el yok)
```
