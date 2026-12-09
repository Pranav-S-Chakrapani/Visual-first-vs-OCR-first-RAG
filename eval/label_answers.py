import argparse
import json
from pathlib import Path
from typing import Any, Dict

VALID_GRADES = ("correct", "partial", "wrong")


def _prompt_grade(label: str) -> str:
    while True:
        val = input(f"{label} grade ({'/'.join(VALID_GRADES)}): ").strip().lower()
        if val in VALID_GRADES:
            return val
        print(f"Invalid grade {val!r}. Please enter one of: {', '.join(VALID_GRADES)}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Human-label OCR vs Visual answers.")
    parser.add_argument(
        "--raw-path",
        type=Path,
        default=Path("eval/raw_outputs.json"),
        help="Path to raw_outputs.json",
    )
    parser.add_argument(
        "--out-path",
        type=Path,
        default=Path("eval/human_labels.json"),
        help="Path to save human_labels.json",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip question IDs already present in human_labels.json",
    )
    args = parser.parse_args()

    raw_outputs = json.loads(args.raw_path.read_text(encoding="utf-8"))
    labels: Dict[str, Dict[str, Any]] = {}
    if args.out_path.exists():
        labels = json.loads(args.out_path.read_text(encoding="utf-8"))

    total = len(raw_outputs)
    for idx, item in enumerate(raw_outputs, start=1):
        qid = item["id"]
        if args.resume and qid in labels:
            continue

        print("=" * 72)
        print(f"[{idx}/{total}] {qid} | type={item['type']} | gold=({item['gold_doc']}, p.{item['gold_page']})")
        print(f"Question: {item['query']}\n")
        print(f"--- OCR (cited_pages={item['ocr']['cited_pages']}) ---")
        print(item["ocr"]["answer"])
        print(f"\n--- VISUAL (cited_pages={item['visual']['cited_pages']}) ---")
        print(item["visual"]["answer"])
        print("-" * 72)

        ocr_grade = _prompt_grade("OCR")
        visual_grade = _prompt_grade("Visual")
        notes = input("Notes (optional, press Enter to skip): ").strip()

        labels[qid] = {
            "ocr_grade": ocr_grade,
            "visual_grade": visual_grade,
            "notes": notes,
        }
        args.out_path.parent.mkdir(parents=True, exist_ok=True)
        args.out_path.write_text(json.dumps(labels, indent=2), encoding="utf-8")
        print(f"Saved {qid} to {args.out_path}\n")

    print(f"All done! Total labeled entries in {args.out_path}: {len(labels)}")


if __name__ == "__main__":
    main()
