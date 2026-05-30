# RaiseTrack AI – Model Training Plan

**Evre:** 7A – Plan (eğitim yok)  
**Durum:** Strateji dokümanı — ileriki evreler için

> ⚠️ **Bu evrede model eğitimi yapılmamaktadır.**  
> Tüm `yolo train` komutları ve adımları **Evre 7B** için planlanmıştır.  
> Bu doküman yalnızca strateji, metrik tanımları ve başarı kriterlerini içerir.

---

## Model Adayları

### Birincil Adaylar

| Model | Parametre | Hız (CPU) | Hız (GPU) | Boyut | Kullanım |
|---|---|---|---|---|---|
| **YOLOv8n** | 3.2M | ~30ms | ~2ms | ~6MB | MVP pilot — hızlı iterasyon |
| **YOLOv8s** | 11.2M | ~60ms | ~4ms | ~22MB | Daha iyi recall, hâlâ hafif |
| **YOLO11n** | 2.6M | ~25ms | ~2ms | ~5MB | En yeni nano — araştır |
| **YOLO11s** | 9.4M | ~50ms | ~3ms | ~18MB | YOLO11 small |

### Neden Nano/Small ile Başlanmalı?

- İlk veri seti küçük (200–500 görüntü) → büyük model overfitting riski.
- Local CPU/GPU'da hızlı iterasyon.
- Proof-of-concept için recall/precision dengesi yeterli.
- Veriler arttıkça medium (m) ve large (l) versiyonlara geçilebilir.

### Elimine Edilen Adaylar (bu evrede)

| Model | Neden Elendi |
|---|---|
| YOLOv5 | YOLO8/11 artık daha iyi |
| RT-DETR | Küçük veri setinde aşırı parametre |
| Detectron2 | FastAPI entegrasyonu ek efor |
| EfficientDet | YOLO ekosisteminin dışında |

---

## Donanım Gereksinimleri

| Senaryo | Minimum | Önerilen |
|---|---|---|
| **Pilot eğitim (Evre 7B)** | CPU, 8GB RAM | GPU (RTX 3060+), 16GB RAM |
| **Tam eğitim** | GPU, 16GB RAM | A100 / V100 (cloud) |
| **Inference (production)** | CPU 4 çekirdek | GPU veya Apple M-chip |

**Local CPU ile eğitim tahmini süresi:**
- YOLOv8n, 300 görüntü, 50 epoch: ~20–40 dakika.

---

## Eğitim Konfigürasyonu (Evre 7B'de kullanılacak)

> Aşağıdaki parametreler plan amaçlıdır. Evre 7B'de `configs/train_config.yaml` dosyasına taşınacak.

```yaml
# ileride: configs/train_config.yaml
model: yolov8n.pt       # pre-trained backbone
data: configs/dataset.yaml
epochs: 50              # pilot için
imgsz: 640
batch: 16
patience: 10            # early stopping
optimizer: AdamW
lr0: 0.001
augment: true
```

---

## Veri Artırma (Augmentation) Stratejisi

| Augmentation | Değer | Amaç |
|---|---|---|
| `fliplr` | 0.5 | Sağ/sol el simetrisi |
| `flipud` | 0.0 | Ters görüntü mantıklı değil |
| `mosaic` | 1.0 | Küçük hedef çeşitlendirme |
| `degrees` | ±15 | Kamera açısı varyasyonu |
| `translate` | 0.1 | Konum varyasyonu |
| `scale` | 0.5 | Uzak/yakın hedef çeşitlendirme |
| `hsv_v` | 0.4 | Işık değişimi simülasyonu |
| `mixup` | 0.1 | Görüntü harmanlama |
| `copy_paste` | 0.1 | Küçük hedef veri artırma |

---

## Train / Val / Test Ayrımı

```
Seçenek A (büyük veri seti için):
  Train: %80 | Val: %10 | Test: %10

Seçenek B (küçük veri seti / pilot için):
  Train: %70 | Val: %20 | Test: %10

Kural:
- Test seti modelin hiç görmediği veri içermelidir.
- Val seti eğitim sırasında sadece erken durma için kullanılır.
- Farklı mekan/aydınlatma → test setine alınır.
```

---

## Başarı Metrikleri

### Birincil Metrikler

| Metrik | MVP Hedef | Üretim Hedefi |
|---|---|---|
| **Recall (raised_hand)** | ≥ 0.80 | ≥ 0.92 |
| **Precision (raised_hand)** | ≥ 0.70 | ≥ 0.85 |
| **mAP@0.5 (tüm sınıflar)** | ≥ 0.65 | ≥ 0.80 |
| **mAP@0.5:0.95** | ≥ 0.40 | ≥ 0.60 |

### İkincil Metrikler (sistem düzeyinde)

| Metrik | Hedef |
|---|---|
| **Yanlış aktivasyon/saat** | ≤ 2 (salon başı) |
| **Gerçek el kaldırma kaçırma/saat** | ≤ 1 |
| **Koltuk atama doğruluğu** | ≥ %95 (ZoneService ile) |
| **Inference gecikmesi** | ≤ 100ms (CPU), ≤ 30ms (GPU) |

### Neden Recall Öncelikli?

> Bir el kaldırmayı kaçırmak (false negative), yanlış birini sıraya almaktan (false positive) daha kötü bir kullanıcı deneyimi yaratır.  
> Yanlış aktivasyon moderatör tarafından reddedilebilir; kaçırılan ise fark edilmez.

---

## Eğitim Aşamaları (Evre 7B+)

### Evre 7D.0 — Training Config Scaffold (egitim yok)

Bu evrede training config ve operasyonel politika hazirlanmistir:

- `configs/training.example.yaml` training parametre scaffold'u olusturuldu.
- `TRAINING_RUNBOOK.md` egitim oncesi kontrol listesi ve ilerideki komutlari tanimlar.
- `TRAINING_REPORT_TEMPLATE.md` metrik ve karar raporu sablonunu tanimlar.
- `MODEL_ARTIFACT_POLICY.md` model agirliklari ve buyuk ciktilarin Git disinda tutulacagini belirtir.
- `scripts/plan_yolo_training.py` yalnizca plan basar; egitim calistirmaz.
- `scripts/check_training_readiness.py` dataset hazirlik durumunu kontrol eder.

Ultralytics bagimliligi bu evrede `requirements.txt` icine eklenmemistir. Model egitimi, model indirme ve `runs/` ciktisi uretilmemistir.

Bir sonraki adim, izinli pilot dataset ile readiness durumunu `READY` seviyesine getirmektir.

### Evre 7D.1 — Pilot Dataset Readiness Pack (egitim yok)

Bu evrede readiness fixture ve ayrintili pilot readiness kontrolu eklendi:

- `scripts/create_readiness_fixture.py` sentetik YOLO split dataset uretir.
- `scripts/check_pilot_readiness.py` split dolulugu, class dagilimi, manifest privacy flag, config uyumu ve forbidden artifact politikasini kontrol eder.
- `READY` sonucu model egitimi anlamina gelmez; yalnizca datasetin yapisal olarak egitime hazir oldugunu gosterir.
- Gercek pilot veri icin ayni readiness kontrolu calistirilmalidir.

Bir sonraki adim, izinli pilot dataset ve `privacy_reviewed=true` manifest ile `READY` sonucunu almak, ardindan training environment kararini netlestirmektir.

### Evre 7B — İlk Model (henüz yapılmadı)

```bash
# İleride çalıştırılacak:
yolo train model=yolov8n.pt data=configs/dataset.yaml epochs=50 imgsz=640
```

1. Pilot veri seti (200–300 görüntü) hazırla.
2. YOLOv8n ile baseline eğitimi.
3. Val metrikleri değerlendir.
4. Hata analizi: false positive türleri neler?

### Evre 7C — İterasyon (henüz yapılmadı)

1. `ambiguous` sınıfını eksik annotation'lar için tamamla.
2. Veri seti büyüt (500–2000 görüntü).
3. YOLOv8s ile karşılaştırma.
4. Augmentation ayarlarını optimize et.

### Evre 7D — Entegrasyon (henüz yapılmadı)

1. `YOLODetectionAdapter` → `DetectionAdapter` sözleşmesine bağla.
2. `DetectionPipeline` ile uçtan uca test.
3. ZoneService ile `raised_hand` bbox → zone hit-test.
4. Event state machine ile entegrasyon.

---

## Model Export Planı (Evre 8+)

| Format | Hedef Platform | Not |
|---|---|---|
| `.pt` | PyTorch, lokal | Eğitim çıktısı |
| `.onnx` | Çoklu platform | ONNX Runtime ile inference |
| `.engine` (TensorRT) | NVIDIA GPU | Üretim performansı |
| CoreML | Apple Silicon | Jetson dışı Mac deploy |

---

## Bilinen Riskler

| Risk | Olasılık | Azaltma |
|---|---|---|
| Pilot veri seti çok küçük | Yüksek | Augmentation + OpenImages kişi sınıfı |
| `ambiguous` annotation tutarsızlığı | Orta | İkinci annotator QC |
| Düşük ışık performansı | Orta | Karanlık ortam görüntüleri ekle |
| Arka sıra küçük hedef | Yüksek | `copy_paste` ve `mosaic` augmentation |
| MediaPipe baseline yetersiz | Düşük | YOLOv8 bunu aşması bekleniyor |

---

## Checkpoint Listesi (Bu Evrede Kontrol Edilecekler)

- [x] Sınıf tanımları kesinleşti (`person`, `raised_hand`, `ambiguous`)
- [x] Veri toplama gizlilik politikası tanımlandı
- [x] Train/val/test bölme stratejisi belirlendi
- [x] Başarı metrikleri tanımlandı
- [x] Model adayları seçildi (YOLOv8n/s, YOLO11n/s)
- [x] Annotation formatı belirlendi (YOLO txt)
- [x] Klasör yapısı oluşturuldu (`data/raw`, `data/annotated`, `data/yolo`, `data/samples`)
- [ ] Pilot veri toplama (Evre 7B)
- [ ] İlk model eğitimi (Evre 7B)
- [ ] Baseline metrik ölçümü (Evre 7B)
- [ ] Entegrasyon (Evre 7D)
