# Dummy YOLO Samples

Bu klasor, RaiseTrack AI Evre 7C.5 icin sentetik/dummy YOLO dataset ornekleri uretmek amaciyla ayrilmistir.

## Amac

- Dataset pipeline dry-run testleri
- Validator ve stats araclarini gercek kisi goruntusu olmadan denemek
- `create_dummy_dataset.py` ciktisini kontrollu sekilde uretmek

## Gizlilik

- Gercek kisi goruntusu icermez.
- Yuz, kisi kimligi, ogrenci/kurum numarasi icermez.
- Egitim icin gercek veri yerine gecmez.
- Buyuk dosya, video veya model dosyasi commit edilmemelidir.

## Uretim

```bash
python3.11 scripts/create_dummy_dataset.py \
  --output data/samples/dummy_yolo \
  --count 6 \
  --apply \
  --overwrite
```

Bu komut yalnizca kucuk sentetik PNG ve YOLO `.txt` label dosyalari uretir.

