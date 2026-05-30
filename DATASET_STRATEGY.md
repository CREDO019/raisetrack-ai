# RaiseTrack AI – Dataset Strategy

**Evre:** 7A – Veri Seti ve Etiketleme Stratejisi  
**Durum:** Plan / Sözleşme (eğitim yok)  
**Sürüm:** v0.7a-dataset-strategy

---

## Amaç

El kaldırma tespiti için YOLO tabanlı bir nesne algılama modelinin eğitiminde kullanılacak veri setinin nasıl toplanacağını, etiketleneceğini, organize edileceğini ve kalite kontrolünün yapılacağını tanımlar.

> **Bu evrede model eğitimi yapılmamaktadır.** Bu doküman yalnızca veri seti sözleşmesi ve hazırlık stratejisidir.

---

## Kullanım Alanları

| Alan | Özellikler | Zorluk Faktörleri |
|---|---|---|
| **Sınıf / Seminer** | 10–50 kişi, sabit kamera, iyi ışık | Ön sıra büyük / arka sıra küçük hedef |
| **Konferans Salonu** | 20–200 kişi, yüksek tavan, projeksiyon | Gölge, karanlık köşeler |
| **Tiyatro Salonu** | 50–500 kişi, basamaklı oturma | Perspektif bozulması, oklüzyon |
| **Belediye Meclisi** | 10–100 kişi, belirli koltuk düzeni | Mikrofon standları, yazı tahtaları |

---

## Veri Kaynakları

### 1. Kendi Çekilecek Test Görüntüleri
- Ekip üyeleri veya izin vermiş gönüllülerle kontrollü ortamda çekilen video/frame dizileri.
- **Zorunlu:** Katılımcıların açık onayı alınmış olmalıdır.
- Tercih: Uzak çekim (>3 metre), yüz detayı düşük.

### 2. Açık Veri Setleri
Araştırılacak kaynaklar:

| Kaynak | Lisans | Not |
|---|---|---|
| COCO (kişi sınıfı) | CC BY 4.0 | Kişi bbox için kullanılabilir |
| OpenImages (hand sınıfı) | CC BY 4.0 | El tespiti için referans |
| AVA-Kinetics (eylem tanıma) | Apache 2.0 | Hareket bağlamı için |
| BodyHands dataset | Araştırılacak | El-beden ilişkilendirme |
| Custom (kendi veri) | Proje özgü | Birincil kaynak |

> **Dikkat:** Her veri setinin lisansı kullanım öncesinde doğrulanmalıdır.

### 3. Sentetik / Örnek Frame
- `data/samples/` klasöründe küçük boyutlu sentetik test frame'leri.
- Gerçek kişi görüntüsü içermez.
- Pipeline testleri için kullanılır; eğitim verisi değildir.

---

## Gizlilik Politikası

> **Bu projenin temel ilkesi: yüz tanıma yapılmaz, kişi kimliği tutulmaz.**

| Kural | Açıklama |
|---|---|
| **Açık izin zorunlu** | Gerçek kişi görüntüleri yalnızca açık izin alındıktan sonra kullanılabilir |
| **Yüz bulanıklaştırma** | Gerçek kişi içeren eğitim verisinde yüz bölgesi blur uygulanmalı veya uzak çekim tercih edilmeli |
| **Kişi adı yok** | Hiçbir dosyada kişi adı, kimliği veya biyometrik bilgi bulunmamalı |
| **Raw görüntü repo'ya girmiyor** | `data/raw/` klasörü `.gitignore` veya LFS ile yönetilmeli; büyük dosya commit edilmemeli |
| **Sadece izinli test verisi** | `data/samples/` yalnızca sentetik veya açık lisanslı küçük dosyalar içerebilir |
| **GDPR / KVKK** | Gerçek salon kullanımı öncesinde hukuki değerlendirme yapılmalıdır |

---

## Sınıf Tanımları

### MVP Sınıf Seti (3 sınıf — öncelikli)

| ID | Sınıf | Türkçe | Açıklama |
|---|---|---|---|
| 0 | `person` | Kişi | Oturan veya ayakta duran kişi gövdesi (üst beden bbox) |
| 1 | `raised_hand` | El kaldırma | El baş/omuz seviyesinin üzerinde, söz isteme niyeti açık |
| 2 | `ambiguous` | Belirsiz | Saç düzeltme, esneme, telefon, işaret etme — gerçek değil |

### Genişletilmiş Sınıf Seti (ileriki evrede)

| ID | Sınıf | Açıklama |
|---|---|---|
| 0 | `person` | Oturan gövde |
| 1 | `raised_hand` | Kesin el kaldırma |
| 2 | `ambiguous` | Belirsiz hareket |
| 3 | `resting_person` | El kaldırmayan kişi (negatif eğitim için) |
| 4 | `ignore_region` | Etiketleme dışı alan (kamera görüş açısı hatası vb.) |

### Neden Bu Sınıflar?

- **`raised_hand`**: Birincil hedef. Yanlış pozitif sistem güvenilirliğini doğrudan etkiler.
- **`person`**: El kaldırmayı kimin yaptığını ileride `QueueService` ile ilişkilendirmek için gerekli. **Kimlik bilgisi taşımaz** — sadece bbox konumu.
- **`ambiguous`**: Model eğitiminde en kritik negatif sınıf. Yanlış aktivasyonların büyük çoğunluğu bu hareketten kaynaklanır.

---

## Veri Seti Büyüklüğü Hedefleri

| Aşama | Görüntü Sayısı | Annotation | Amaç |
|---|---|---|---|
| **Pilot (MVP)** | 200–500 | Manuel | İlk model iterasyonu |
| **Genişletilmiş** | 2.000–5.000 | Yarı-otomatik | Recall artırma |
| **Production** | 10.000+ | Otomatik + denetim | Gerçek salon |

---

## Train / Val / Test Ayrımı

```
data/yolo/
├── images/
│   ├── train/   (% 70–80)
│   ├── val/     (% 10–20)
│   └── test/    (% 10)
└── labels/
    ├── train/
    ├── val/
    └── test/
```

**Kural:** Test seti hiçbir zaman eğitim veya val için kullanılmaz.  
Farklı mekan / farklı aydınlatma koşullarından görüntüler test setine alınmalıdır.

---

## Veri Toplama Protokolü

1. **Ortam:** İzin alınmış, kontrollü ortam.
2. **Mesafe:** Kameradan >3 metre; yüz detayı minimum.
3. **Çözünürlük:** 1280×720 veya 1920×1080 (model giriş boyutuna göre resize yapılacak).
4. **Frame seçimi:** Her sahne için 1–2 fps ile frame çıkarma (tekrar azalt, varyasyon artır).
5. **Etiketleme:** Labelimg, CVAT veya Roboflow ile YOLO txt formatında.
6. **QC:** Her batch annotasyon sonrası ikinci kişi doğrulaması.

---

## Kalite Metrikleri

| Metrik | Hedef |
|---|---|
| Annotation tutarlılığı (IoU > 0.85) | ≥ % 95 |
| Boş label dosyası (yanlış atlanmış) | 0 |
| Ambiguous olmayan raised_hand oranı | ≥ % 80 |
| Görüntü başına ortalama bbox | 1–8 |

---

## Bir Sonraki Adımlar

1. `scripts/prepare_dataset.py` — frame çıkarma ve YOLO format dönüştürücü
2. `scripts/validate_annotations.py` — label kalite kontrolü
3. Pilot veri toplama (izin alınmış gönüllüler, kapalı ortam)
4. İlk model eğitimi (Evre 7B)
