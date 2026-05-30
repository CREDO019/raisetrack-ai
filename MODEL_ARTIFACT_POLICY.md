# RaiseTrack AI – Model Artifact Policy

Bu politika model agirliklari, export dosyalari ve buyuk egitim ciktilari icindir.

## Git'e Eklenmeyecek Dosyalar

- `*.pt`
- `*.onnx`
- `*.engine`
- `*.tflite`
- `runs/`
- `wandb/`
- `mlruns/`
- gercek kisi goruntusu iceren datasetler
- videolar (`*.mp4`, `*.mov`, `*.avi`)

## Nerede Tutulabilir?

- Local `models/` klasoru
- Harici storage
- Release artifact sistemi
- Deney takip sistemi

## Naming

Onerilen model adi:

```text
handraise_yolo11n_pilot_v0_YYYYMMDD.pt
```

## Metadata

Her model icin asagidaki referanslar tutulmalidir:

- training report
- dataset manifest
- training config
- class listesi
- metrik ozeti

## Privacy

Model gercek kisi verisiyle egitildiyse ilgili dataset manifest icinde:

```json
{
  "privacy_reviewed": true
}
```

olmalidir. Yuz tanima ve kisi kimligi takibi bu projede kapsam disidir.
