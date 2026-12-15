import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import faiss
import fitz  # PyMuPDF
import numpy as np
import pytesseract
from PIL import Image

from pipelines.ocr_pipeline import OCRPipeline


def slugify_doc_id(filename: str) -> str:
    """Convert a PDF filename into a clean, filesystem-safe doc_id slug."""
    stem = Path(filename).stem.lower()
    slug = re.sub(r"[^a-z0-9]+", "_", stem).strip("_")
    return slug or "document"


def encode_pages_colpali(
    images: List[Image.Image], model_name: str = "vidore/colpali-v1.3"
) -> List[np.ndarray]:
    """Encode page images into ColPali patch embeddings."""
    try:
        import torch
        from colpali_engine.models import ColPali, ColPaliProcessor
    except Exception as exc:
        raise RuntimeError(
            f"colpali-engine is required to compute ColPali embeddings for new PDFs: {exc}"
        ) from exc

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if device == "cuda" else torch.float32
    processor = ColPaliProcessor.from_pretrained(model_name)
    model = ColPali.from_pretrained(model_name, torch_dtype=dtype).to(device).eval()

    embeddings: List[np.ndarray] = []
    for img in images:
        batch = processor.process_images([img]).to(model.device)
        with torch.no_grad():
            emb = model(**batch)
        embeddings.append(emb[0].cpu().float().numpy())
    return embeddings


def ingest_pdf(
    pdf_path: Path,
    doc_id: Optional[str] = None,
    processed_root: Path = Path("data/processed"),
    dpi: int = 150,
) -> Dict[str, Any]:
    """Run PyMuPDF rendering, Tesseract OCR + FAISS, and ColPali embedding for a single PDF."""
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    doc_id = doc_id or slugify_doc_id(pdf_path.name)
    doc_dir = processed_root / doc_id
    images_dir = doc_dir / "images"
    colpali_dir = doc_dir / "colpali_embeddings"
    images_dir.mkdir(parents=True, exist_ok=True)
    colpali_dir.mkdir(parents=True, exist_ok=True)

    images: List[Image.Image] = []
    chunks: List[Dict[str, Any]] = []

    with fitz.open(pdf_path) as doc:
        for page_idx in range(len(doc)):
            page_num = page_idx + 1
            pix = doc[page_idx].get_pixmap(dpi=dpi)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            img_path = images_dir / f"{doc_id}_{page_num}.png"
            img.save(img_path, format="PNG")
            images.append(img)

            text = pytesseract.image_to_string(img)
            chunks.append(
                {
                    "doc_id": f"{doc_id}.pdf",
                    "page_number": page_num,
                    "text": text,
                }
            )

    # Save OCR chunks + FAISS index
    (doc_dir / "ocr_chunks.json").write_text(
        json.dumps(chunks, indent=2), encoding="utf-8"
    )
    ocr_pipe = OCRPipeline(dpi=dpi)
    ocr_pipe.index_chunks(chunks)
    assert ocr_pipe.faiss_index is not None
    faiss.write_index(ocr_pipe.faiss_index, str(doc_dir / "faiss.index"))

    # Compute & save ColPali page embeddings + manifest
    page_embs = encode_pages_colpali(images)
    manifest: List[Dict[str, Any]] = []
    for page_idx, emb in enumerate(page_embs):
        page_num = page_idx + 1
        emb_filename = f"{doc_id}_{page_num}.npy"
        np.save(colpali_dir / emb_filename, emb.astype(np.float32))
        manifest.append(
            {
                "doc_id": doc_id,
                "page_number": page_num,
                "image_path": f"images/{doc_id}_{page_num}.png",
                "embedding_path": emb_filename,
            }
        )
    (colpali_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )

    return {
        "doc_id": doc_id,
        "pages": len(images),
        "processed_dir": str(doc_dir),
    }
