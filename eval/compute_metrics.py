import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List


def _norm_doc(doc_id: str) -> str:
    return doc_id[:-4] if doc_id.lower().endswith(".pdf") else doc_id


def _compute_group_metrics(
    rows: List[Dict[str, Any]],
    pipeline: str,
    human_labels: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    n = len(rows)
    if n == 0:
        return {
            "n": 0,
            "hit1": 0.0,
            "hit5": 0.0,
            "cite_acc": 0.0,
            "unsupported": 0.0,
            "human_acc": None,
        }

    hit1 = 0
    hit5 = 0
    cite_acc = 0
    unsupported = 0
    human_score = 0.0
    human_n = 0
    grade_key = f"{pipeline}_grade"

    for r in rows:
        gold_doc = _norm_doc(str(r["gold_doc"]))
        gold_page = int(r["gold_page"])
        p_data = r[pipeline]

        retrieved = [
            (_norm_doc(str(item["doc_id"])), int(item["page_number"]))
            for item in p_data["retrieved"]
        ]
        if retrieved and retrieved[0] == (gold_doc, gold_page):
            hit1 += 1
        if (gold_doc, gold_page) in retrieved[:5]:
            hit5 += 1

        cited_pages = [int(p) for p in p_data.get("cited_pages", [])]
        if gold_page in cited_pages:
            cite_acc += 1

        if str(p_data.get("answer", "")).strip().lower() == "unsupported":
            unsupported += 1

        if r["id"] in human_labels and grade_key in human_labels[r["id"]]:
            grade = str(human_labels[r["id"]][grade_key]).strip().lower()
            human_n += 1
            if grade == "correct":
                human_score += 1.0
            elif grade == "partial":
                human_score += 0.5

    return {
        "n": n,
        "hit1": 100.0 * hit1 / n,
        "hit5": 100.0 * hit5 / n,
        "cite_acc": 100.0 * cite_acc / n,
        "unsupported": 100.0 * unsupported / n,
        "human_acc": (100.0 * human_score / human_n) if human_n > 0 else None,
    }


def main() -> None:
    raw_path = Path("eval/raw_outputs.json")
    questions_path = Path("data/questions/questions.jsonl")
    labels_path = Path("eval/human_labels.json")
    out_path = Path("reports/results.md")

    raw_outputs = json.loads(raw_path.read_text(encoding="utf-8"))
    human_labels: Dict[str, Dict[str, Any]] = {}
    if labels_path.exists():
        human_labels = json.loads(labels_path.read_text(encoding="utf-8"))
    q_types: Dict[str, str] = {}
    for line in questions_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            q = json.loads(line)
            q_types[q["id"]] = q["type"]

    by_type: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in raw_outputs:
        q_type = q_types.get(r["id"], r.get("type", "unknown"))
        by_type[q_type].append(r)

    ordered_types = [t for t in ("table", "chart", "prose") if t in by_type]
    for t in sorted(by_type.keys()):
        if t not in ordered_types:
            ordered_types.append(t)

    lines = [
        "# OCR vs ColPali Visual RAG Evaluation Results",
        "",
        f"Evaluated on **{len(raw_outputs)}** questions from `data/questions/questions.jsonl`.",
        "*(Note: Answer accuracy grading was performed by Gemini (`gemini-3.5-flash-lite`) against the actual gold page image, not a human rater.)*",
        "",
        "| Pipeline | Question Type | N | Hit@1 | Hit@5 | Citation Accuracy (automated) | Answer Accuracy (LLM-verified against source page) | Unsupported Rate |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for pipeline in ("ocr", "visual"):
        for q_type in ordered_types:
            m = _compute_group_metrics(by_type[q_type], pipeline, human_labels)
            h_str = f"{m['human_acc']:.1f}%" if m["human_acc"] is not None else "N/A"
            lines.append(
                f"| {pipeline} | {q_type} | {m['n']} | {m['hit1']:.1f}% | {m['hit5']:.1f}% | {m['cite_acc']:.1f}% | {h_str} | {m['unsupported']:.1f}% |"
            )
        overall = _compute_group_metrics(raw_outputs, pipeline, human_labels)
        h_overall = f"{overall['human_acc']:.1f}%" if overall["human_acc"] is not None else "N/A"
        lines.append(
            f"| **{pipeline}** | **overall** | **{overall['n']}** | **{overall['hit1']:.1f}%** | **{overall['hit5']:.1f}%** | **{overall['cite_acc']:.1f}%** | **{h_overall}** | **{overall['unsupported']:.1f}%** |"
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    report_text = "\n".join(lines) + "\n"
    out_path.write_text(report_text, encoding="utf-8")
    print(report_text)


if __name__ == "__main__":
    main()
