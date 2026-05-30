# RaiseTrack AI - Pilot Dataset Package Guide

Bu rehber, izinli pilot veri veya dummy readiness fixture kullanilarak dataset hazirlik zincirinin tek komutla nasil paketlenecegini tanimlar.

## Amac

Pilot dataset package builder su adimlari orkestre eder:

1. Source ve intake manifest kontrolu
2. Intake manifest validation
3. Privacy review gate
4. Annotation validation
5. Prepare/staging
6. Train/val/test split
7. YOLO dataset validation
8. Dataset stats
9. Dataset manifest uretimi
10. Pilot readiness kontrolu
11. Metadata-only package report uretimi

Bu arac **YOLO train calistirmaz**, model indirmez, inference yapmaz ve model artifact uretmez.

## Gercek Veri Icin Privacy Gate

Gercek pilot veri paketlenmeden once:

- intake manifest bulunmalidir,
- `allowed_use` degeri `hand_raise_detection_only` olmalidir,
- gercek kisi varsa `consent_confirmed=true` olmalidir,
- intake ve dataset manifestleri `privacy_reviewed=true` olmalidir,
- forbidden artifact kontrolu gecmelidir.

Privacy review tamamlanmadan package `READY` kabul edilmez.

## Dummy Veri

Dummy veri yalnizca pipeline provasi icindir. `allow_dummy=false` iken dummy source paketlenmez. Test veya rehearsal icin:

```bash
python3.11 scripts/build_pilot_dataset_package.py \
  --config configs/pilot_package.example.json \
  --allow-dummy \
  --dry-run
```

## Komutlar

Dry-run:

```bash
python3.11 scripts/build_pilot_dataset_package.py \
  --config configs/pilot_package.example.json \
  --dry-run
```

Apply:

```bash
python3.11 scripts/build_pilot_dataset_package.py \
  --config configs/pilot_package.example.json \
  --apply
```

## Cikti Raporu

Package report JSON metadata-only kalir:

- status
- step durumlari
- image/label/bbox sayilari
- privacy bayraklari
- forbidden artifact listesi
- warnings ve notes

Report icine goruntu, video, base64, model agirligi veya frame gomulmez.

## Faz Siniri

Package `PACKAGE_READY` olsa bile bu egitim yapildigi anlamina gelmez. Sonraki fazda training environment, Ultralytics karari ve model artifact politikasi ayrica ele alinacaktir.
