import io
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import fitz  # PyMuPDF
from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image

load_dotenv()

_SYSTEM_PROMPT = (
    "You are a precise document QA assistant. Answer the user's question using ONLY "
    "the provided pages. You MUST cite the exact page number(s) your answer came from.\n"
    "Respond strictly in JSON with keys:\n"
    '  "answer": string (or "unsupported" if the provided pages do not contain the answer),\n'
    '  "cited_pages": list of integer page numbers (or [] if unsupported).\n'
    "Do NOT guess or extrapolate beyond what is explicitly shown."
)


def _render_page_png_bytes(pdf_path: Path, page_number: int, dpi: int = 150) -> bytes:
    with fitz.open(pdf_path) as doc:
        page = doc[page_number - 1]
        pix = page.get_pixmap(dpi=dpi)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _load_page_png_bytes(
    doc_id: str,
    page_number: int,
    images_dir: Path = Path("data/processed/images"),
    pdfs_dir: Path = Path("data/pdfs"),
) -> bytes:
    stem = Path(doc_id).stem
    candidate = images_dir / f"{stem}_{page_number}.png"
    if candidate.exists():
        return candidate.read_bytes()

    pdf_name = doc_id if doc_id.lower().endswith(".pdf") else f"{doc_id}.pdf"
    pdf_path = pdfs_dir / pdf_name
    if not pdf_path.exists():
        raise FileNotFoundError(f"Neither {candidate} nor {pdf_path} found.")
    return _render_page_png_bytes(pdf_path, page_number)


def _parse_llm_json(text: str) -> Dict[str, Any]:
    cleaned = text.strip()
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        cleaned = match.group(0)
    try:
        data = json.loads(cleaned)
        ans = str(data.get("answer", "unsupported")).strip()
        cited = [int(p) for p in data.get("cited_pages", [])]
        if ans.lower() == "unsupported" or not cited:
            return {"answer": "unsupported", "cited_pages": []}
        return {"answer": ans, "cited_pages": cited}
    except Exception:
        return {"answer": "unsupported", "cited_pages": []}


def answer(
    query: str,
    retrieved_pages: List[Dict[str, Any]],
    pipeline: str,
    ocr_chunks: Optional[Dict[tuple[str, int], str]] = None,
    model: str = "gemini-3.5-flash-lite",
) -> Dict[str, Any]:
    """Generate an answer with page citations using Gemini for 'visual' or 'ocr' pipeline."""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is not set in environment or .env")

    client = genai.Client(api_key=api_key)
    pipeline = pipeline.lower()

    contents: List[Any] = []
    if pipeline == "visual":
        for item in retrieved_pages:
            doc_id = item["doc_id"]
            page_num = int(item["page_number"])
            png_bytes = _load_page_png_bytes(doc_id, page_num)
            contents.append(f"--- {doc_id} | Page {page_num} ---")
            contents.append(types.Part.from_bytes(data=png_bytes, mime_type="image/png"))
        contents.append(f"Question: {query}")
    elif pipeline == "ocr":
        if ocr_chunks is None:
            raise ValueError("ocr_chunks mapping {(doc_id, page_number): text} is required for pipeline='ocr'")
        blocks = []
        for item in retrieved_pages:
            doc_id = item["doc_id"]
            page_num = int(item["page_number"])
            page_text = ocr_chunks.get((doc_id, page_num), "")
            blocks.append(f"--- {doc_id} | Page {page_num} ---\n{page_text}")
        contents.append("\n\n".join(blocks) + f"\n\nQuestion: {query}")
    else:
        raise ValueError(f"Unknown pipeline: {pipeline!r}. Expected 'visual' or 'ocr'.")

    last_err: Optional[Exception] = None
    for attempt in range(4):
        try:
            resp = client.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=_SYSTEM_PROMPT,
                    temperature=0.0,
                    response_mime_type="application/json",
                ),
            )
            raw_text = resp.text or ""
            parsed = _parse_llm_json(raw_text)
            return {
                "answer": parsed["answer"],
                "cited_pages": parsed["cited_pages"],
                "pipeline": pipeline,
            }
        except Exception as exc:
            last_err = exc
            if attempt < 3:
                time.sleep(2 ** (attempt + 1))
    raise RuntimeError(f"Gemini API failed after retries: {last_err}")
