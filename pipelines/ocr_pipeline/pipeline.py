import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

import faiss
import fitz  # PyMuPDF
import numpy as np
import pytesseract
from PIL import Image
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

_DEFAULT_TESSERACT_PATH = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
if shutil.which("tesseract") is None and _DEFAULT_TESSERACT_PATH.exists():
    pytesseract.pytesseract.tesseract_cmd = str(_DEFAULT_TESSERACT_PATH)


def _tokenize(text: str) -> List[str]:
    return text.lower().split()


def _norm_doc_id(doc_id: str) -> str:
    return doc_id[:-4] if doc_id.lower().endswith(".pdf") else doc_id


class OCRPipeline:
    """Page-level OCR + BM25 + FAISS dense retrieval pipeline."""

    def __init__(
        self,
        pdfs_dir: str | Path = "data/pdfs",
        model_name: str = "all-MiniLM-L6-v2",
        dpi: int = 150,
        max_pages_per_doc: Optional[Dict[str, int]] = None,
    ) -> None:
        self.pdfs_dir = Path(pdfs_dir)
        self.model_name = model_name
        self.dpi = dpi
        self.max_pages_per_doc = max_pages_per_doc or {}

        self.chunks: List[Dict[str, Any]] = []
        self.bm25: Optional[BM25Okapi] = None
        self.faiss_index: Optional[faiss.IndexFlatIP] = None
        self._embedder: Optional[SentenceTransformer] = None

    @property
    def embedder(self) -> SentenceTransformer:
        if self._embedder is None:
            self._embedder = SentenceTransformer(self.model_name)
        return self._embedder

    def _ocr_pdf(self, pdf_path: Path) -> List[Dict[str, Any]]:
        doc_chunks: List[Dict[str, Any]] = []
        max_pages = self.max_pages_per_doc.get(pdf_path.name)

        with fitz.open(pdf_path) as doc:
            num_pages = len(doc) if max_pages is None else min(len(doc), max_pages)
            for page_idx in range(num_pages):
                page = doc[page_idx]
                pix = page.get_pixmap(dpi=self.dpi)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                text = pytesseract.image_to_string(img)
                doc_chunks.append(
                    {
                        "doc_id": pdf_path.name,
                        "page_number": page_idx + 1,
                        "text": text,
                    }
                )
        return doc_chunks

    def build_index(self) -> int:
        """Render all PDFs in pdfs_dir, OCR each page, and build BM25 + FAISS indices."""
        if not self.pdfs_dir.exists():
            raise FileNotFoundError(f"PDFs directory not found: {self.pdfs_dir}")

        pdf_files = sorted(self.pdfs_dir.glob("*.pdf"))
        if not pdf_files:
            raise FileNotFoundError(f"No PDF files found in: {self.pdfs_dir}")

        all_chunks: List[Dict[str, Any]] = []
        for pdf_path in pdf_files:
            all_chunks.extend(self._ocr_pdf(pdf_path))

        self.index_chunks(all_chunks)
        return len(self.chunks)

    def index_chunks(self, chunks: List[Dict[str, Any]]) -> None:
        """Build BM25 and FAISS indices from pre-extracted page chunks."""
        if not chunks:
            raise ValueError("Cannot build index from empty chunks list.")

        self.chunks = chunks
        tokenized_corpus = [_tokenize(c["text"]) for c in chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)

        texts = [c["text"] for c in chunks]
        embeddings = self.embedder.encode(
            texts, normalize_embeddings=True, convert_to_numpy=True
        ).astype("float32")

        dim = embeddings.shape[1]
        self.faiss_index = faiss.IndexFlatIP(dim)
        self.faiss_index.add(embeddings)

    def retrieve(
        self,
        query: str,
        k: int = 5,
        method: str = "dense",
        doc_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieve top-k pages using 'bm25', 'dense', or 'hybrid', optionally scoped to doc_id."""
        if doc_id is not None:
            per_doc_chunks = Path("data/processed") / _norm_doc_id(doc_id) / "ocr_chunks.json"
            if per_doc_chunks.exists():
                import json
                sub = OCRPipeline(model_name=self.model_name, dpi=self.dpi)
                sub.index_chunks(json.loads(per_doc_chunks.read_text(encoding="utf-8")))
                return sub.retrieve(query=query, k=k, method=method, doc_id=None)

            if self.chunks:
                target = _norm_doc_id(doc_id)
                filtered = [c for c in self.chunks if _norm_doc_id(str(c["doc_id"])) == target]
                if not filtered:
                    raise ValueError(f"No indexed chunks found for doc_id={doc_id!r}")
                sub = OCRPipeline(model_name=self.model_name, dpi=self.dpi)
                sub._embedder = self._embedder
                sub.index_chunks(filtered)
                return sub.retrieve(query=query, k=k, method=method, doc_id=None)

        if self.bm25 is None or self.faiss_index is None or not self.chunks:
            raise RuntimeError("Index is not built. Call build_index() or index_chunks() first.")

        method = method.lower()
        if method not in {"bm25", "dense", "hybrid"}:
            raise ValueError(f"Unknown retrieval method: {method!r}. Use 'bm25', 'dense', or 'hybrid'.")

        top_k = min(k, len(self.chunks))

        if method == "bm25":
            scores = np.asarray(self.bm25.get_scores(_tokenize(query)), dtype="float32")
            top_indices = np.argsort(-scores)[:top_k]
            return [
                {
                    "doc_id": self.chunks[i]["doc_id"],
                    "page_number": int(self.chunks[i]["page_number"]),
                    "score": float(scores[i]),
                }
                for i in top_indices
            ]

        if method == "dense":
            q_emb = self.embedder.encode(
                [query], normalize_embeddings=True, convert_to_numpy=True
            ).astype("float32")
            scores, indices = self.faiss_index.search(q_emb, top_k)
            return [
                {
                    "doc_id": self.chunks[idx]["doc_id"],
                    "page_number": int(self.chunks[idx]["page_number"]),
                    "score": float(score),
                }
                for score, idx in zip(scores[0], indices[0])
                if idx != -1
            ]

        # hybrid: min-max normalize both and average
        bm25_scores = np.asarray(self.bm25.get_scores(_tokenize(query)), dtype="float32")
        q_emb = self.embedder.encode(
            [query], normalize_embeddings=True, convert_to_numpy=True
        ).astype("float32")
        dense_scores_all, dense_indices_all = self.faiss_index.search(q_emb, len(self.chunks))
        dense_scores = np.zeros(len(self.chunks), dtype="float32")
        for score, idx in zip(dense_scores_all[0], dense_indices_all[0]):
            if idx != -1:
                dense_scores[idx] = score

        def _minmax(arr: np.ndarray) -> np.ndarray:
            mn, mx = float(arr.min()), float(arr.max())
            if mx - mn < 1e-9:
                return np.zeros_like(arr)
            return (arr - mn) / (mx - mn)

        combined = 0.5 * _minmax(bm25_scores) + 0.5 * _minmax(dense_scores)
        top_indices = np.argsort(-combined)[:top_k]
        return [
            {
                "doc_id": self.chunks[i]["doc_id"],
                "page_number": int(self.chunks[i]["page_number"]),
                "score": float(combined[i]),
            }
            for i in top_indices
        ]


_DEFAULT_PIPELINE: Optional[OCRPipeline] = None


def retrieve(
    query: str,
    k: int = 5,
    method: str = "dense",
    pipeline: Optional[OCRPipeline] = None,
    doc_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Module-level retrieve() helper."""
    global _DEFAULT_PIPELINE
    if pipeline is not None:
        return pipeline.retrieve(query=query, k=k, method=method, doc_id=doc_id)

    if doc_id is not None:
        per_doc_chunks = Path("data/processed") / _norm_doc_id(doc_id) / "ocr_chunks.json"
        if per_doc_chunks.exists():
            import json
            sub = OCRPipeline()
            sub.index_chunks(json.loads(per_doc_chunks.read_text(encoding="utf-8")))
            return sub.retrieve(query=query, k=k, method=method)

    if _DEFAULT_PIPELINE is None:
        _DEFAULT_PIPELINE = OCRPipeline()
        _DEFAULT_PIPELINE.build_index()
    return _DEFAULT_PIPELINE.retrieve(query=query, k=k, method=method, doc_id=doc_id)
