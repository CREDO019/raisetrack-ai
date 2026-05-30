# RaiseTrack AI – Training Runbook (Evre 7D.0)

Bu dokuman YOLO egitimi baslamadan once izlenecek hazirlik adimlarini tanimlar.

> DO NOT RUN IN THIS PHASE. Evre 7D.0 yalnizca training config scaffold asamasidir.

## On Kosullar

- Izinli pilot dataset hazir olmali.
- `validate_yolo_dataset.py` PASS vermeli.
- `dataset_stats.py` raporu incelenmeli.
- Dataset manifest `privacy_reviewed=true` olmali.
- `check_pilot_readiness.py` `READY` donmeli.
- Pilot dataset package status `PACKAGE_READY` olmali.
- Package report incelenmeli.
- Forbidden artifact kontrolu PASS olmali.
- Gercek kisi goruntuleri ve ham video dosyalari repo'ya eklenmemeli.

## Egitim Oncesi Kontrol Listesi

- [ ] Dataset config dogru path ve class bilgilerini iceriyor.
- [ ] Training config `configs/training.example.yaml` uzerinden turetildi.
- [ ] Train/val/test leakage kontrol edildi.
- [ ] Class imbalance raporu incelendi.
- [ ] Manifest privacy review tamamlandi.
- [ ] `build_pilot_dataset_package.py` report sonucu `PACKAGE_READY`.
- [ ] Package report metadata-only ve forbidden artifact icermiyor.
- [ ] Model output klasorleri Git disinda tutuluyor.

## Ultralytics Kurulum Karari

Bu evrede `requirements.txt` icine `ultralytics` eklenmez.

Egitim ortami ayrica kurulabilir:

- local training virtualenv
- cloud GPU instance
- ephemeral experiment container

## Ileride Kullanilacak Ornek Komut

```bash
# DO NOT RUN IN THIS PHASE
# yolo train model=yolo11n.pt data=configs/dataset.yaml epochs=50 imgsz=640 batch=8 project=runs/train name=handraise-pilot-v0
```

## Output Klasorleri

- `runs/train`
- `models/exports`
- `reports/training`

## Model Cikti Politikasi

- `.pt`, `.onnx`, `.engine`, `.tflite` dosyalari Git'e commit edilmez.
- `runs/`, `wandb/`, `mlruns/` Git disinda tutulur.
- Her model ciktisi training report ve dataset manifest referansi tasimalidir.

## Basari Metrikleri

- `precision`
- `recall`
- `mAP50`
- `mAP50-95`
- `false_request_per_hour`
- `latency_ms`

## Basarisizlik Durumlari

- Dusuk recall
- Yuksek false positive
- Class imbalance
- Overfitting
- Ambiguous hareketlerde tutarsiz sonuc

## Sonraki Adim

Kucuk izinli pilot dataset ile readiness durumunu `READY` seviyesine getirmek.
