#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7B: Dataset Splitter
==========================================

Annotated dataset'i YOLO formatında train/val/test'e böler.

Beklenen kaynak yapısı:
    <source>/
    ├── images/   (.jpg, .jpeg, .png)
    └── labels/   (.txt  — her image ile aynı isimde)

Çıktı yapısı:
    <output>/
    ├── images/
    │   ├── train/
    │   ├── val/
    │   └── test/
    └── labels/
        ├── train/
        ├── val/
        └── test/

Kullanım:
    # Planı gör, dosya kopyalama yok:
    python3.11 scripts/split_dataset.py \\
        --source data/annotated \\
        --output data/yolo \\
        --train 0.7 --val 0.2 --test 0.1 \\
        --dry-run

    # Gerçekten uygula:
    python3.11 scripts/split_dataset.py \\
        --source data/annotated \\
        --output data/yolo \\
        --train 0.7 --val 0.2 --test 0.1 \\
        --apply

Çıkış kodu:
    0 → başarı (veya dry-run bilgilendirmesi)
    1 → hata

Bağımlılık: Yalnızca standart kütüphane.
"""

from __future__ import annotations

import argparse
import math
import random
import shutil
import sys
from pathlib import Path
from typing import NamedTuple

# ─────────────────────────────────────────────────────────────────────────────
# ANSI renk sabitleri
# ─────────────────────────────────────────────────────────────────────────────

_COLOR  = sys.stdout.isatty()
_GREEN  = "\033[32m" if _COLOR else ""
_YELLOW = "\033[33m" if _COLOR else ""
_RED    = "\033[31m" if _COLOR else ""
_BOLD   = "\033[1m"  if _COLOR else ""
_RESET  = "\033[0m"  if _COLOR else ""

IMAGE_EXTENSIONS: frozenset[str] = frozenset({".jpg", ".jpeg", ".png"})
SEED = 42


# ─────────────────────────────────────────────────────────────────────────────
# Veri yapıları
# ─────────────────────────────────────────────────────────────────────────────


class ImageLabelPair(NamedTuple):
    stem: str
    image_path: Path
    label_path: Path | None  # None → label eksik


class SplitPlan(NamedTuple):
    train: list[ImageLabelPair]
    val: list[ImageLabelPair]
    test: list[ImageLabelPair]

    def total(self) -> int:
        return len(self.train) + len(self.val) + len(self.test)


# ─────────────────────────────────────────────────────────────────────────────
# Yardımcı fonksiyonlar
# ─────────────────────────────────────────────────────────────────────────────


def validate_ratios(train: float, val: float, test: float, tol: float = 1e-6) -> None:
    """Oranların toplamının 1.0 olduğunu doğrular; değilse ValueError fırlatır."""
    total = train + val + test
    if abs(total - 1.0) > tol:
        raise ValueError(
            f"Train+val+test oranları toplamı 1.0 olmalı; gelen {total:.4f} "
            f"(train={train}, val={val}, test={test})"
        )
    for name, val_ in [("train", train), ("val", val), ("test", test)]:
        if val_ < 0.0:
            raise ValueError(f"{name} oranı negatif olamaz: {val_}")


def collect_pairs(
    source: Path,
    *,
    allow_missing_labels: bool = False,
) -> list[ImageLabelPair]:
    """
    source/images/ ve source/labels/ altındaki image-label çiftlerini toplar.

    Args:
        source: Kaynak dataset kök klasörü.
        allow_missing_labels: True ise label'siz image'ler yine de eklenir.

    Returns:
        Eşleşen çift listesi (deterministic: alfabetik sıra).
    """
    img_dir = source / "images"
    lbl_dir = source / "labels"

    if not img_dir.is_dir():
        return []

    pairs: list[ImageLabelPair] = []
    for img_path in sorted(img_dir.iterdir()):
        if img_path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        stem = img_path.stem
        lbl_path = lbl_dir / f"{stem}.txt" if lbl_dir.is_dir() else None

        if lbl_path and lbl_path.exists():
            pairs.append(ImageLabelPair(stem=stem, image_path=img_path, label_path=lbl_path))
        elif allow_missing_labels:
            pairs.append(ImageLabelPair(stem=stem, image_path=img_path, label_path=None))
        else:
            # Label eksik — listeye eklenmiyor, caller uyarıyı ele alır
            pairs.append(ImageLabelPair(stem=stem, image_path=img_path, label_path=None))

    return pairs


def missing_label_pairs(pairs: list[ImageLabelPair]) -> list[ImageLabelPair]:
    return [p for p in pairs if p.label_path is None]


def complete_pairs(pairs: list[ImageLabelPair]) -> list[ImageLabelPair]:
    return [p for p in pairs if p.label_path is not None]


def build_split_plan(
    pairs: list[ImageLabelPair],
    train_ratio: float,
    val_ratio: float,
    test_ratio: float,
    seed: int = SEED,
) -> SplitPlan:
    """Çiftleri deterministik olarak train/val/test'e böler."""
    shuffled = list(pairs)
    rng = random.Random(seed)
    rng.shuffle(shuffled)

    n = len(shuffled)
    n_train = math.floor(n * train_ratio)
    n_val   = math.floor(n * val_ratio)
    # test: kalan
    n_test  = n - n_train - n_val

    return SplitPlan(
        train=shuffled[:n_train],
        val=shuffled[n_train : n_train + n_val],
        test=shuffled[n_train + n_val :],
    )


# ─────────────────────────────────────────────────────────────────────────────
# Dry-run ve apply
# ─────────────────────────────────────────────────────────────────────────────


def print_dry_run(plan: SplitPlan, output: Path) -> None:
    print(f"\n{_BOLD}Dry-run – Split Planı:{_RESET}")
    print(f"  Train  : {len(plan.train):4d} çift  → {output / 'images/train/'}")
    print(f"  Val    : {len(plan.val):4d} çift  → {output / 'images/val/'}")
    print(f"  Test   : {len(plan.test):4d} çift  → {output / 'images/test/'}")
    print(f"  Toplam : {plan.total():4d} çift")

    if plan.total() == 0:
        print(f"\n{_YELLOW}[WARN]{_RESET} Bölünecek çift bulunamadı.")
        return

    for split_name, split_pairs in [
        ("train", plan.train), ("val", plan.val), ("test", plan.test)
    ]:
        if split_pairs:
            sample = split_pairs[:3]
            print(f"\n  {split_name}/ (ilk {len(sample)}):")
            for p in sample:
                lbl = p.label_path.name if p.label_path else "(label yok)"
                print(f"    {p.image_path.name}  ←→  {lbl}")


def apply_split(plan: SplitPlan, output: Path) -> int:
    """Planı uygular — dosyaları output'a kopyalar."""
    copied = 0
    splits: list[tuple[str, list[ImageLabelPair]]] = [
        ("train", plan.train),
        ("val",   plan.val),
        ("test",  plan.test),
    ]
    for split_name, pairs in splits:
        img_out = output / "images" / split_name
        lbl_out = output / "labels" / split_name
        img_out.mkdir(parents=True, exist_ok=True)
        lbl_out.mkdir(parents=True, exist_ok=True)

        for pair in pairs:
            shutil.copy2(pair.image_path, img_out / pair.image_path.name)
            if pair.label_path:
                shutil.copy2(pair.label_path, lbl_out / pair.label_path.name)
            copied += 1

    return copied


# ─────────────────────────────────────────────────────────────────────────────
# Ortak run fonksiyonu (test edilebilir)
# ─────────────────────────────────────────────────────────────────────────────


def run_split(
    source: Path,
    output: Path,
    train_ratio: float,
    val_ratio: float,
    test_ratio: float,
    *,
    dry_run: bool = True,
    seed: int = SEED,
) -> tuple[bool, SplitPlan, list[ImageLabelPair]]:
    """
    Ana split iş akışı.

    Returns:
        (success, plan, missing_labels)
    """
    validate_ratios(train_ratio, val_ratio, test_ratio)

    all_pairs = collect_pairs(source)
    missing = missing_label_pairs(all_pairs)
    good    = complete_pairs(all_pairs)

    if missing:
        print(f"{_YELLOW}[WARN]{_RESET} {len(missing)} image için label eksik:")
        for p in missing[:5]:
            print(f"       {p.image_path}")
        if len(missing) > 5:
            print(f"       ... ve {len(missing) - 5} tane daha")

    if not good:
        print(f"{_YELLOW}[WARN]{_RESET} Eşleşen image-label çifti bulunamadı. "
              f"({source / 'images/'} klasörü dolu mu?)")
        plan = SplitPlan(train=[], val=[], test=[])
        return True, plan, missing  # Hata değil — boş dataset geçerli

    plan = build_split_plan(good, train_ratio, val_ratio, test_ratio, seed=seed)

    if dry_run:
        print_dry_run(plan, output)
    else:
        copied = apply_split(plan, output)
        print(f"\n{_GREEN}[PASS]{_RESET} {copied} çift kopyalandı → {output}")

    return True, plan, missing


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="RaiseTrack AI Evre 7B – Dataset Splitter",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--source", required=True, help="Kaynak dataset klasörü (data/annotated)")
    p.add_argument("--output", required=True, help="Çıktı klasörü (data/yolo)")
    p.add_argument("--train", type=float, default=0.7, help="Train oranı (varsayılan: 0.7)")
    p.add_argument("--val",   type=float, default=0.2, help="Val oranı (varsayılan: 0.2)")
    p.add_argument("--test",  type=float, default=0.1, help="Test oranı (varsayılan: 0.1)")
    p.add_argument("--seed",  type=int,   default=SEED, help=f"Rastgele seed (varsayılan: {SEED})")

    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Planı göster, kopyalama yapma")
    mode.add_argument("--apply",   action="store_true", help="Dosyaları kopyala")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    print("RaiseTrack AI – Dataset Splitter")
    print("=" * 40)

    try:
        validate_ratios(args.train, args.val, args.test)
    except ValueError as exc:
        print(f"{_RED}[FAIL]{_RESET} {exc}", file=sys.stderr)
        return 1

    source = Path(args.source).resolve()
    output = Path(args.output).resolve()

    print(f"Kaynak  : {source}")
    print(f"Çıktı   : {output}")
    print(f"Oranlar : train={args.train} val={args.val} test={args.test}")
    print(f"Seed    : {args.seed}")
    print(f"Mod     : {'dry-run' if args.dry_run else 'apply'}")

    try:
        success, plan, missing = run_split(
            source=source,
            output=output,
            train_ratio=args.train,
            val_ratio=args.val,
            test_ratio=args.test,
            dry_run=args.dry_run,
            seed=args.seed,
        )
    except ValueError as exc:
        print(f"{_RED}[FAIL]{_RESET} {exc}", file=sys.stderr)
        return 1

    print()
    if success:
        mode_label = "DRY-RUN COMPLETE" if args.dry_run else "SPLIT COMPLETE"
        print(f"{_BOLD}{_GREEN}{mode_label}{_RESET}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
