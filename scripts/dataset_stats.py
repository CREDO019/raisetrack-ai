#!/usr/bin/env python3.11
"""
RaiseTrack AI – Evre 7B: Dataset Stats
=======================================

YOLO formatındaki dataset hakkında istatistik raporu üretir.

Kullanım:
    python3.11 scripts/dataset_stats.py \\
        --dataset data/yolo \\
        --config  configs/dataset.example.yaml

    # JSON çıktısı:
    python3.11 scripts/dataset_stats.py \\
        --dataset data/yolo --json

Çıktı metrikleri:
    - split başına image sayısı
    - split başına label dosyası sayısı
    - sınıf başına bbox sayısı
    - boş label dosyası sayısı
    - orphan label sayısı
    - toplam bbox

Bağımlılık: Yalnızca standart kütüphane.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Proje scriptleri paylaşmak için
_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from validate_yolo_dataset import (  # noqa: E402
    IMAGE_EXTENSIONS,
    SPLITS,
    collect_image_label_pairs,
    parse_class_names_from_yaml,
)

# ─────────────────────────────────────────────────────────────────────────────
# ANSI renk sabitleri
# ─────────────────────────────────────────────────────────────────────────────

_COLOR  = sys.stdout.isatty()
_GREEN  = "\033[32m" if _COLOR else ""
_YELLOW = "\033[33m" if _COLOR else ""
_BOLD   = "\033[1m"  if _COLOR else ""
_RESET  = "\033[0m"  if _COLOR else ""


# ─────────────────────────────────────────────────────────────────────────────
# İstatistik hesaplama
# ─────────────────────────────────────────────────────────────────────────────


def compute_stats(
    dataset_root: Path,
    config_path: Path | None = None,
) -> dict:
    """
    Dataset istatistiklerini hesaplar ve dict döner.

    Dönen yapı:
    {
        "dataset_root": str,
        "splits": {
            "train": {"images": int, "labels": int, "empty_labels": int, "orphan_labels": int},
            ...
        },
        "class_counts": {"0": int, ...},       # class_id → bbox sayısı
        "class_names": {"0": "person", ...},   # config'den (opsiyonel)
        "totals": {
            "images": int,
            "labels": int,
            "bboxes": int,
            "empty_labels": int,
            "orphan_labels": int,
        },
    }
    """
    class_names: dict[int, str] | None = None
    if config_path and config_path.exists():
        class_names = parse_class_names_from_yaml(config_path)

    split_stats: dict[str, dict] = {}
    class_counts: dict[int, int] = {}

    total_images = 0
    total_labels = 0
    total_bboxes = 0
    total_empty  = 0
    total_orphans = 0

    for split in SPLITS:
        images, labels = collect_image_label_pairs(dataset_root, split)

        # Orphan labels: label var ama image yok
        orphan_count = sum(1 for stem in labels if stem not in images)
        # Empty label dosyaları
        empty_count = 0
        bbox_in_split = 0

        # Sadece eşleşen label'ları işle
        for stem, lbl_path in labels.items():
            content = lbl_path.read_text(encoding="utf-8").strip()
            if not content:
                empty_count += 1
                continue
            for line in content.splitlines():
                parts = line.strip().split()
                if len(parts) == 5:
                    try:
                        class_id = int(parts[0])
                        class_counts[class_id] = class_counts.get(class_id, 0) + 1
                        bbox_in_split += 1
                    except ValueError:
                        pass

        split_stats[split] = {
            "images":        len(images),
            "labels":        len(labels),
            "empty_labels":  empty_count,
            "orphan_labels": orphan_count,
            "bboxes":        bbox_in_split,
        }

        total_images  += len(images)
        total_labels  += len(labels)
        total_empty   += empty_count
        total_orphans += orphan_count
        total_bboxes  += bbox_in_split

    # class_names dict → str keys (JSON uyumlu)
    class_names_str = (
        {str(k): v for k, v in class_names.items()}
        if class_names else {}
    )
    class_counts_str = {str(k): v for k, v in sorted(class_counts.items())}

    return {
        "dataset_root": str(dataset_root),
        "splits": split_stats,
        "class_counts":  class_counts_str,
        "class_names":   class_names_str,
        "totals": {
            "images":       total_images,
            "labels":       total_labels,
            "bboxes":       total_bboxes,
            "empty_labels": total_empty,
            "orphan_labels":total_orphans,
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# Rapor yazdırma
# ─────────────────────────────────────────────────────────────────────────────


def print_stats(stats: dict) -> None:
    """İnsan okunabilir istatistik raporu."""
    print(f"\n{_BOLD}Dataset İstatistikleri{_RESET}")
    print(f"Kök: {stats['dataset_root']}")

    # Split tablosu
    print(f"\n{'Split':<10} {'Görüntü':>8} {'Label':>8} {'BBox':>8} {'Boş':>6} {'Orphan':>8}")
    print("-" * 52)
    for split in SPLITS:
        s = stats["splits"][split]
        print(
            f"{split:<10} {s['images']:>8} {s['labels']:>8} "
            f"{s['bboxes']:>8} {s['empty_labels']:>6} {s['orphan_labels']:>8}"
        )
    print("-" * 52)
    t = stats["totals"]
    print(
        f"{'TOPLAM':<10} {t['images']:>8} {t['labels']:>8} "
        f"{t['bboxes']:>8} {t['empty_labels']:>6} {t['orphan_labels']:>8}"
    )

    # Sınıf dağılımı
    class_names = stats.get("class_names", {})
    class_counts = stats.get("class_counts", {})

    if class_counts:
        print(f"\n{_BOLD}Sınıf Dağılımı:{_RESET}")
        for class_id, count in class_counts.items():
            name = class_names.get(class_id, "?")
            pct  = count / t["bboxes"] * 100 if t["bboxes"] > 0 else 0.0
            bar  = "█" * int(pct / 2)
            print(f"  [{class_id}] {name:<16} : {count:>6} bbox  ({pct:5.1f}%)  {bar}")
    else:
        print(f"\n{_YELLOW}[INFO]{_RESET} Bbox bulunamadı veya dataset boş.")

    if t["empty_labels"] > 0:
        print(f"\n{_YELLOW}[WARN]{_RESET} {t['empty_labels']} boş label dosyası (nesne yok — kabul edilir).")
    if t["orphan_labels"] > 0:
        print(f"{_YELLOW}[WARN]{_RESET} {t['orphan_labels']} orphan label dosyası (image'siz).")


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="RaiseTrack AI Evre 7B – Dataset Stats",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--dataset", required=True, help="Dataset kök klasörü (data/yolo)")
    p.add_argument("--config",  default=None,  help="YOLO config YAML (opsiyonel)")
    p.add_argument(
        "--json",
        action="store_true",
        help="JSON formatında çıktı ver",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    dataset_root = Path(args.dataset).resolve()
    config_path  = Path(args.config).resolve() if args.config else None

    if not args.json:
        print(f"RaiseTrack AI – Dataset Stats  [{dataset_root}]")
        print("=" * 48)

    stats = compute_stats(dataset_root, config_path)

    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    else:
        print_stats(stats)
        print()
        print(f"{_BOLD}{_GREEN}DATASET STATS COMPLETE{_RESET}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
