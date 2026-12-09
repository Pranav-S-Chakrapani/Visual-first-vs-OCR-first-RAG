import json
from pathlib import Path
from typing import Any, Dict, List, Tuple


def _norm_doc(doc_id: str) -> str:
    return doc_id[:-4] if doc_id.lower().endswith(".pdf") else doc_id


def _top5_pages(retrieved: List[Dict[str, Any]]) -> List[Tuple[str, int]]:
    return [(_norm_doc(str(r["doc_id"])), int(r["page_number"])) for r in retrieved[:5]]


def _infer_cause(item: Dict[str, Any], pipeline: str) -> str:
    gold = (_norm_doc(str(item["gold_doc"])), int(item["gold_page"]))
    top5 = _top5_pages(item[pipeline]["retrieved"])
    if gold not in top5:
        return f"Retrieval failure: gold page {gold[1]} was not in {pipeline.upper()} top-5 ({[p for _, p in top5]})."
    if str(item[pipeline]["answer"]).strip().lower() == "unsupported":
        return f"Generation/OCR failure: gold page {gold[1]} was retrieved, but {pipeline.upper()} returned unsupported."
    return f"Generation/citation mismatch: gold page {gold[1]} was retrieved, but {pipeline.upper()} cited {item[pipeline]['cited_pages']}."


def main() -> None:
    raw_path = Path("eval/raw_outputs.json")
    labels_path = Path("eval/human_labels.json")
    out_path = Path("reports/error_analysis.md")

    raw_outputs = json.loads(raw_path.read_text(encoding="utf-8"))
    using_human = labels_path.exists()
    labels: Dict[str, Dict[str, Any]] = (
        json.loads(labels_path.read_text(encoding="utf-8")) if using_human else {}
    )

    disagreements = []
    both_failed = []
    ocr_retrieval_failures = 0
    ocr_generation_failures = 0

    for item in raw_outputs:
        qid = item["id"]
        gold = (_norm_doc(str(item["gold_doc"])), int(item["gold_page"]))

        if using_human and qid in labels:
            ocr_ok = labels[qid]["ocr_grade"] == "correct"
            vis_ok = labels[qid]["visual_grade"] == "correct"
            ocr_label = labels[qid]["ocr_grade"]
            vis_label = labels[qid]["visual_grade"]
        else:
            ocr_ok = int(item["gold_page"]) in [int(p) for p in item["ocr"].get("cited_pages", [])]
            vis_ok = int(item["gold_page"]) in [int(p) for p in item["visual"].get("cited_pages", [])]
            ocr_label = "cited_gold" if ocr_ok else "missed_gold"
            vis_label = "cited_gold" if vis_ok else "missed_gold"

        if not ocr_ok:
            ocr_top5 = _top5_pages(item["ocr"]["retrieved"])
            if gold not in ocr_top5:
                ocr_retrieval_failures += 1
            else:
                ocr_generation_failures += 1

        if ocr_ok != vis_ok:
            disagreements.append((item, ocr_label, vis_label))
        elif not ocr_ok and not vis_ok:
            both_failed.append((item, ocr_label, vis_label))

    lines = [
        "# Error Analysis: OCR vs ColPali Visual RAG",
        "",
        f"Source: `eval/raw_outputs.json` ({len(raw_outputs)} questions)"
        + (
            " + `eval/human_labels.json`."
            if using_human
            else " *(Note: `eval/human_labels.json` not found yet; using automated citation correctness as proxy. Re-run `python -m eval.generate_error_analysis` after labeling.)*"
        ),
        "",
        "## 1. OCR Failure Breakdown",
        "",
        f"- **Total OCR failures**: {ocr_retrieval_failures + ocr_generation_failures}",
        f"- **Retrieval failures** (gold page not in OCR top-5): **{ocr_retrieval_failures}**",
        f"- **Generation failures** (gold page in OCR top-5, but OCR text insufficient / wrong citation): **{ocr_generation_failures}**",
        "",
        "## 2. Disagreements (One Correct, One Wrong/Partial)",
        "",
    ]

    if not disagreements:
        lines.append("_None._")
    else:
        for item, ocr_lbl, vis_lbl in disagreements:
            ocr_top5 = [p for _, p in _top5_pages(item["ocr"]["retrieved"])]
            vis_top5 = [p for _, p in _top5_pages(item["visual"]["retrieved"])]
            failing = "ocr" if ocr_lbl != "correct" and ocr_lbl != "cited_gold" else "visual"
            lines.extend(
                [
                    f"### {item['id']} ({item['type']}) — Gold: `{item['gold_doc']}` p.{item['gold_page']}",
                    f"- **Question**: {item['query']}",
                    f"- **OCR** (`{ocr_lbl}`, top-5={ocr_top5}, cited={item['ocr']['cited_pages']}): {item['ocr']['answer']}",
                    f"- **Visual** (`{vis_lbl}`, top-5={vis_top5}, cited={item['visual']['cited_pages']}): {item['visual']['answer']}",
                    f"- **Likely cause**: {_infer_cause(item, failing)}",
                    "",
                ]
            )

    lines.extend(["## 3. Both Pipelines Failed", ""])
    if not both_failed:
        lines.append("_None._")
    else:
        for item, ocr_lbl, vis_lbl in both_failed:
            ocr_top5 = [p for _, p in _top5_pages(item["ocr"]["retrieved"])]
            vis_top5 = [p for _, p in _top5_pages(item["visual"]["retrieved"])]
            lines.extend(
                [
                    f"### {item['id']} ({item['type']}) — Gold: `{item['gold_doc']}` p.{item['gold_page']}",
                    f"- **Question**: {item['query']}",
                    f"- **OCR** (`{ocr_lbl}`, top-5={ocr_top5}, cited={item['ocr']['cited_pages']}): {item['ocr']['answer']}",
                    f"- **Visual** (`{vis_lbl}`, top-5={vis_top5}, cited={item['visual']['cited_pages']}): {item['visual']['answer']}",
                    f"- **Why it was hard**: {_infer_cause(item, 'ocr')} {_infer_cause(item, 'visual')}",
                    "",
                ]
            )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out_path} (disagreements={len(disagreements)}, both_failed={len(both_failed)}, ocr_ret_fail={ocr_retrieval_failures}, ocr_gen_fail={ocr_generation_failures})")


if __name__ == "__main__":
    main()
