import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

from generation.answer import answer
from pipelines.ocr_pipeline import OCRPipeline
from pipelines.visual_pipeline.retrieve import VisualPipeline


def _load_ocr_pipeline() -> tuple[OCRPipeline, Dict[tuple[str, int], str]]:
    pipe = OCRPipeline("data/pdfs", max_pages_per_doc={"un_report.pdf": 100})
    cache = Path("data/processed/ocr_chunks.json")
    if cache.exists():
        pipe.index_chunks(json.loads(cache.read_text(encoding="utf-8")))
    else:
        pipe.build_index()
    chunks_map = {(c["doc_id"], c["page_number"]): c["text"] for c in pipe.chunks}
    return pipe, chunks_map


def compare_query(
    query: str,
    doc_ids: List[str],
    pipeline: str = "both",
    k: int = 3,
) -> List[Dict[str, Any]]:
    """Run one question against one or more doc_ids across ocr, visual, or both pipelines."""
    mode = pipeline.lower()
    if mode not in {"ocr", "visual", "both"}:
        raise ValueError(f"Invalid pipeline={pipeline!r}. Expected 'ocr', 'visual', or 'both'.")

    pipes_to_run = ["ocr", "visual"] if mode == "both" else [mode]
    ocr_pipe, ocr_chunks = _load_ocr_pipeline() if "ocr" in pipes_to_run else (None, {})
    vis_pipe = VisualPipeline() if "visual" in pipes_to_run else None

    results: List[Dict[str, Any]] = []
    for doc_id in doc_ids:
        for pipe_name in pipes_to_run:
            if pipe_name == "ocr":
                assert ocr_pipe is not None
                # Also check per-doc ocr_chunks if this is an uploaded doc
                per_doc_chunks_path = Path("data/processed") / doc_id / "ocr_chunks.json"
                if per_doc_chunks_path.exists():
                    per_doc_list = json.loads(per_doc_chunks_path.read_text(encoding="utf-8"))
                    local_chunks = {(c["doc_id"], c["page_number"]): c["text"] for c in per_doc_list}
                else:
                    local_chunks = ocr_chunks
                retrieved = ocr_pipe.retrieve(query, k=k, method="hybrid", doc_id=doc_id)
                res = answer(query, retrieved, pipeline="ocr", ocr_chunks=local_chunks)
            else:
                assert vis_pipe is not None
                retrieved = vis_pipe.retrieve(query, k=k, doc_id=doc_id)
                res = answer(query, retrieved, pipeline="visual")

            results.append(
                {
                    "doc_id": doc_id,
                    "pipeline": pipe_name,
                    "answer": res["answer"],
                    "citation": res["cited_pages"],
                    "is_supported": res["answer"] != "unsupported",
                }
            )

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare RAG answers across doc_ids and pipelines.")
    parser.add_argument("--query", required=True, help="Question to ask.")
    parser.add_argument(
        "--docs",
        required=True,
        help="Comma-separated list of doc_ids (e.g. apple_10k,un_report).",
    )
    parser.add_argument(
        "--pipeline",
        default="both",
        choices=["ocr", "visual", "both"],
        help="Pipeline mode: ocr, visual, or both.",
    )
    parser.add_argument("--k", type=int, default=3, help="Top-k pages to retrieve per doc.")
    args = parser.parse_args()

    doc_ids = [d.strip() for d in args.docs.split(",") if d.strip()]
    out = compare_query(query=args.query, doc_ids=doc_ids, pipeline=args.pipeline, k=args.k)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
