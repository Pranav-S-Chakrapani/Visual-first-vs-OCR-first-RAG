import json
import os
import shutil
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from google import genai
from google.genai import types
from pydantic import BaseModel

from eval.compute_metrics import _compute_group_metrics
from eval.run_compare import compare_query
from generation.answer import answer
from pipelines.ingest import ingest_pdf, slugify_doc_id
from pipelines.ocr_pipeline import OCRPipeline
from pipelines.visual_pipeline.retrieve import VisualPipeline

load_dotenv()

app = FastAPI(title="Visual-First vs OCR-First RAG API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_OCR_PIPE: Optional[OCRPipeline] = None
_OCR_CHUNKS: Optional[Dict[tuple[str, int], str]] = None
_VIS_PIPE: Optional[VisualPipeline] = None


def _get_ocr() -> tuple[OCRPipeline, Dict[tuple[str, int], str]]:
    global _OCR_PIPE, _OCR_CHUNKS
    if _OCR_PIPE is None:
        pipe = OCRPipeline("data/pdfs", max_pages_per_doc={"un_report.pdf": 100})
        cache = Path("data/processed/ocr_chunks.json")
        if cache.exists():
            chunks = json.loads(cache.read_text(encoding="utf-8"))
            pipe.index_chunks(chunks)
        else:
            pipe.build_index()
        _OCR_PIPE = pipe
        _OCR_CHUNKS = {(c["doc_id"], c["page_number"]): c["text"] for c in pipe.chunks}
    assert _OCR_CHUNKS is not None
    return _OCR_PIPE, _OCR_CHUNKS


def _get_visual() -> VisualPipeline:
    global _VIS_PIPE
    if _VIS_PIPE is None:
        _VIS_PIPE = VisualPipeline()
    return _VIS_PIPE


class ChatRequest(BaseModel):
    message: str
    pipeline: str = "auto"
    k: int = 3


class CompareRequest(BaseModel):
    query: str
    doc_ids: List[str]
    pipeline: str = "both"
    k: int = 3


@app.get("/api/docs")
def list_docs() -> List[str]:
    docs = ["apple_10k", "un_report"]
    pdfs_dir = Path("data/pdfs")
    if pdfs_dir.exists():
        for p in sorted(pdfs_dir.glob("*.pdf")):
            stem = p.stem
            if stem not in docs and (Path("data/processed") / stem).exists():
                docs.append(stem)
    return docs


@app.post("/api/compare")
def compare(req: CompareRequest) -> List[Dict[str, Any]]:
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    if not req.doc_ids:
        raise HTTPException(status_code=400, detail="Select at least one doc_id")
    return compare_query(
        query=req.query.strip(),
        doc_ids=req.doc_ids,
        pipeline=req.pipeline,
        k=req.k,
    )


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "project": "Visual-First vs OCR-First RAG"}


@app.post("/api/upload")
async def upload_pdf(file: UploadFile = File(...)) -> Any:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        return JSONResponse(status_code=400, content={"error": "File is not a valid PDF"})

    content = await file.read()
    if not content.startswith(b"%PDF-"):
        return JSONResponse(status_code=400, content={"error": "File is not a valid PDF"})

    max_mb = int(os.getenv("MAX_UPLOAD_MB", "25"))
    if len(content) > max_mb * 1024 * 1024:
        return JSONResponse(
            status_code=413,
            content={"error": f"File exceeds maximum size of {max_mb}MB"},
        )

    base_id = slugify_doc_id(file.filename)
    pdfs_dir = Path("data/pdfs")
    pdfs_dir.mkdir(parents=True, exist_ok=True)

    doc_id = base_id
    while (pdfs_dir / f"{doc_id}.pdf").exists():
        doc_id = f"{base_id}_{uuid.uuid4().hex[:6]}"

    pdf_path = pdfs_dir / f"{doc_id}.pdf"
    processed_dir = Path("data/processed") / doc_id
    pdf_path.write_bytes(content)

    try:
        info = ingest_pdf(pdf_path, doc_id=doc_id)
    except Exception as exc:
        if pdf_path.exists():
            pdf_path.unlink()
        if processed_dir.exists():
            shutil.rmtree(processed_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {"status": "indexed", **info}


@app.get("/api/questions")
def get_questions() -> List[Dict[str, Any]]:
    raw_path = Path("eval/raw_outputs.json")
    if not raw_path.exists():
        raise HTTPException(status_code=404, detail="eval/raw_outputs.json not found")
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    labels_path = Path("eval/human_labels.json")
    labels = json.loads(labels_path.read_text(encoding="utf-8")) if labels_path.exists() else {}
    for item in raw:
        item["grades"] = labels.get(item["id"], {})
    return raw


@app.get("/api/metrics")
def get_metrics() -> Dict[str, Any]:
    raw_path = Path("eval/raw_outputs.json")
    if not raw_path.exists():
        raise HTTPException(status_code=404, detail="eval/raw_outputs.json not found")
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    labels_path = Path("eval/human_labels.json")
    labels = json.loads(labels_path.read_text(encoding="utf-8")) if labels_path.exists() else {}

    by_type: Dict[str, List[Dict[str, Any]]] = {"table": [], "chart": [], "prose": []}
    for r in raw:
        t = r.get("type", "unknown")
        by_type.setdefault(t, []).append(r)

    rows = []
    for pipeline in ("ocr", "visual"):
        for q_type in ("table", "chart", "prose"):
            m = _compute_group_metrics(by_type.get(q_type, []), pipeline, labels)
            rows.append({"pipeline": pipeline, "type": q_type, **m})
        overall = _compute_group_metrics(raw, pipeline, labels)
        rows.append({"pipeline": pipeline, "type": "overall", **overall})

    return {"total_questions": len(raw), "rows": rows}


@app.post("/api/chat")
def chat(req: ChatRequest) -> Dict[str, Any]:
    query = req.message.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    vis_pipe = _get_visual()
    ocr_pipe, ocr_chunks = _get_ocr()

    use_visual = False
    if req.pipeline == "visual" and query in vis_pipe.precomputed_queries:
        use_visual = True
    elif req.pipeline == "auto" and query in vis_pipe.precomputed_queries:
        use_visual = True

    if use_visual:
        retrieved = vis_pipe.retrieve(query, k=req.k)
        res = answer(query, retrieved, pipeline="visual")
        used_pipeline = "visual"
    else:
        retrieved = ocr_pipe.retrieve(query, k=req.k, method="hybrid")
        res = answer(query, retrieved, pipeline="ocr", ocr_chunks=ocr_chunks)
        used_pipeline = "ocr"

    # If unsupported by the PDFs, answer general project/benchmark questions via Gemini
    if res["answer"] == "unsupported":
        api_key = os.getenv("GOOGLE_API_KEY")
        if api_key:
            client = genai.Client(api_key=api_key)
            summary_ctx = (
                "You are the AI assistant for the 'Visual-First vs. OCR-First RAG' benchmark project. "
                "The project compares OCR-based RAG (PyMuPDF + Tesseract + BM25 + all-MiniLM-L6-v2 + FAISS) "
                "against ColPali Visual RAG (MaxSim over 103 page embeddings + Gemini Vision) on 27 questions "
                "across apple_10k.pdf (pages 1-3) and un_report.pdf (pages 1-100). "
                "Overall LLM-verified accuracy: Visual 83.3% vs OCR 70.4%. "
                "Charts: Visual 94.4% vs OCR 66.7%. Tables: Visual 66.7% vs OCR 55.6%. Prose: 88.9% each. "
                "If the user's question is about the project, answer concisely. If it's about the PDFs and "
                "not found in the retrieved pages, explain that it wasn't found in the top retrieved pages."
            )
            resp = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=query,
                config=types.GenerateContentConfig(system_instruction=summary_ctx, temperature=0.2),
            )
            return {
                "reply": resp.text or "No response.",
                "cited_pages": [],
                "retrieved": retrieved,
                "pipeline": used_pipeline,
            }

    return {
        "reply": res["answer"],
        "cited_pages": res["cited_pages"],
        "retrieved": retrieved,
        "pipeline": used_pipeline,
    }
