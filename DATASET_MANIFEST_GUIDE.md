# RaiseTrack AI – Dataset Manifest Rehberi (Evre 7C)

Dataset manifest, her veri hazırlama turunda kalite ve gizlilik durumunu kayıt altına almak için kullanılır.

## Manifest Amacı

- Dataset sürümünü izlemek
- Split ve bbox dağılımını görmek
- Gizlilik incelemesini kayıt altına almak
- Bilinen kısıtları ve hariç tutulan dosyaları takip etmek

## Zorunlu Alanlar

- `dataset_version`
- `created_at`
- `source_description`
- `privacy_reviewed`
- `class_names`
- `splits`
- `image_count`
- `label_count`
- `bbox_count_by_class`
- `known_limitations`
- `excluded_files`
- `notes`

## Split Formatı

`splits` alanı `train`, `val`, `test` için image/label sayılarını içerir:

```json
{
  "splits": {
    "train": {"images": 0, "labels": 0},
    "val": {"images": 0, "labels": 0},
    "test": {"images": 0, "labels": 0}
  }
}
```

## Oluşturma

Dry-run:

```bash
python3.11 scripts/generate_dataset_manifest.py \
  --dataset data/yolo \
  --config configs/dataset.example.yaml \
  --output data/dataset_manifest.json \
  --dry-run
```

Dosyaya yazma:

```bash
python3.11 scripts/generate_dataset_manifest.py \
  --dataset data/yolo \
  --config configs/dataset.example.yaml \
  --output data/dataset_manifest.json \
  --apply \
  --privacy-reviewed
```

## Gizlilik Notu

- `privacy_reviewed=false` ise manifest üretilebilir, ancak yayın/teslim öncesi `true` yapılmalıdır.
- Manifest dosyası görüntü içermez; sadece metadata içerir.

## Intake Manifest ile Birlikte Kullanım

Gercek pilot veri icin dataset manifest tek basina yeterli degildir. Evre 7E intake manifest ile birlikte okunur:

- `intake_manifest.json` veri giris izni, anonim dosya adlandirma ve privacy review durumunu tutar.
- `dataset_manifest.json` split, class ve bbox dagilimi gibi training hazirligi metadatasini tutar.
- `privacy_reviewed=true` karari icin intake review referansi gerekir.
- `check_privacy_review.py` iki manifesti birlikte kontrol eder.
- Manifestler goruntu, video, model agirligi veya base64 icerik barindirmamalidir.

Ornek:

```bash
python3.11 scripts/check_privacy_review.py \
  --intake-manifest data/intake_manifest.json \
  --dataset-manifest data/dataset_manifest.json
```

## Training Readiness Kullanimi

Egitim oncesi readiness kontrolunde manifest zorunlu kalite kapisidir:

- `privacy_reviewed=true` egitim oncesi gereklidir.
- `class_names` alanlari dataset config ile uyumlu olmalidir.
- `splits` alanindaki train/val/test sayilari readiness raporunda kullanilabilir.
- Manifest metadata-only kalir; goruntu, video veya model dosyasi icermez.

Ornek:

```bash
python3.11 scripts/check_pilot_readiness.py \
  --dataset /tmp/raisetrack_readiness_dataset \
  --dataset-config configs/dataset.example.yaml \
  --training-config configs/training.example.yaml \
  --manifest /tmp/raisetrack_readiness_dataset/dataset_manifest.json
```
