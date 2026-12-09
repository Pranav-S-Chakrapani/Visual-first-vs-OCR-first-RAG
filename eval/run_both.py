import json
import time
from pathlib import Path

from eval.questions_loader import load_questions
from generation.answer import answer
from pipelines.ocr_pipeline import OCRPipeline
from pipelines.visual_pipeline.retrieve import VisualPipeline


def main() -> None:
    questions = load_questions("data/questions/questions.jsonl", "data/pdfs")
    print(f"Loaded {len(questions)} questions.")

    ocr_cache = Path("data/processed/ocr_chunks.json")
    ocr_pipe = OCRPipeline("data/pdfs", max_pages_per_doc={"un_report.pdf": 100})
    if ocr_cache.exists():
        chunks = json.loads(ocr_cache.read_text(encoding="utf-8"))
        ocr_pipe.index_chunks(chunks)
    else:
        ocr_pipe.build_index()
        ocr_cache.parent.mkdir(parents=True, exist_ok=True)
        ocr_cache.write_text(json.dumps(ocr_pipe.chunks), encoding="utf-8")
    ocr_chunks = {(c["doc_id"], c["page_number"]): c["text"] for c in ocr_pipe.chunks}
    print(f"OCR indexed {len(ocr_chunks)} pages.")

    vis_pipe = VisualPipeline()
    print(f"Visual loaded {len(vis_pipe.doc_embeddings)} page embeddings and {len(vis_pipe.precomputed_queries)} query embeddings.")

    out_path = Path("eval/raw_outputs.json")
    results = []

    for i, q in enumerate(questions, start=1):
        query = q["query"]
        ocr_ret = ocr_pipe.retrieve(query, k=5, method="hybrid")
        vis_ret = vis_pipe.retrieve(query, k=5)

        ocr_ans = answer(query, ocr_ret, pipeline="ocr", ocr_chunks=ocr_chunks)
        vis_ans = answer(query, vis_ret, pipeline="visual")

        results.append(
            {
                "id": q["id"],
                "query": query,
                "type": q["type"],
                "gold_doc": q["gold_doc"],
                "gold_page": q["gold_page"],
                "ocr": {
                    "retrieved": ocr_ret,
                    "answer": ocr_ans["answer"],
                    "cited_pages": ocr_ans["cited_pages"],
                },
                "visual": {
                    "retrieved": vis_ret,
                    "answer": vis_ans["answer"],
                    "cited_pages": vis_ans["cited_pages"],
                },
            }
        )
        print(f"[{i}/{len(questions)}] {q['id']} done | OCR cited={ocr_ans['cited_pages']} | Visual cited={vis_ans['cited_pages']}")
        out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
        time.sleep(0.5)

    print(f"Saved {len(results)} results to {out_path}")


if __name__ == "__main__":
    main()
