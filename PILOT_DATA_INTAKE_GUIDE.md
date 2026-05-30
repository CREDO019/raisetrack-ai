# RaiseTrack AI – Pilot Data Intake Guide

Bu rehber, izinli pilot veri projeye girmeden once uygulanacak veri giris kapisini tanimlar.

## Kabul Edilebilir Veri

- Acik izinli pilot veri.
- Anonim dosya adlandirmasi kullanilan goruntuler.
- Mumkunse uzak cekim veya bulaniklastirilmis goruntu.
- `annotated/images` ve `annotated/labels` icinde image-label eslesmesi olan dosyalar.
- Sadece el kaldirma tespiti amaciyla kullanilacak veri.

## Kabul Edilmeyecek Veri

- Izinsiz gercek kisi goruntusu.
- Kisi adi, ogrenci numarasi, kurum kimligi veya benzeri bilgi iceren dosya adi.
- Ham video.
- Yuz tanima amacli veri.
- Model artifact dosyalari (`.pt`, `.onnx`, `.engine`, `.tflite`).

## Adim Adim Surec

1. Izin ve etik degerlendirme yapilir.
2. Dosya adlari anonimlestirilir.
3. Veriler `data/annotated/images` ve `data/annotated/labels` staging yapisina alinir.
4. Intake manifest olusturulur.
5. Privacy review checklist tamamlanir.
6. `validate_annotations.py` calistirilir.
7. `prepare/split/validate/stats/manifest` zinciri calistirilir.
8. `check_pilot_readiness.py` ile readiness kontrol edilir.

## Ornek Komutlar

```bash
python3.11 scripts/create_intake_manifest.py \
  --source data/annotated \
  --output data/intake_manifest.json \
  --dry-run

python3.11 scripts/validate_intake_manifest.py \
  --manifest data/intake_manifest.json
```

## Gizlilik Notu

- Manifest olmadan gercek veri training surecine ilerlemez.
- `privacy_reviewed=true` olmadan gercek veri READY kabul edilmez.
- Uygulama icinde ham video veya frame kaydi yapilmaz.
