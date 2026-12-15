import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

_DEFAULT_EMBEDDINGS_DIR = Path("data/processed/colpali_embeddings")
_DEFAULT_QUERY_EMBEDDINGS = _DEFAULT_EMBEDDINGS_DIR / "query_embeddings.npz"


def maxsim_score(query_emb: np.ndarray, doc_emb: np.ndarray) -> float:
    """Compute ColPali late-interaction MaxSim score between query (Q, D) and doc (P, D) vectors."""
    # sim[q, p] = dot(query_emb[q], doc_emb[p])
    sim = np.einsum("qd,pd->qp", query_emb, doc_emb)
    return float(sim.max(axis=1).sum())


class VisualPipeline:
    """ColPali late-interaction (MaxSim) visual retrieval pipeline."""

    def __init__(
        self,
        embeddings_dir: str | Path = _DEFAULT_EMBEDDINGS_DIR,
        model_name: str = "vidore/colpali-v1.3",
        query_embeddings_path: Optional[str | Path] = _DEFAULT_QUERY_EMBEDDINGS,
    ) -> None:
        self.embeddings_dir = Path(embeddings_dir)
        self.model_name = model_name
        self.manifest: List[Dict[str, Any]] = []
        self.doc_embeddings: List[np.ndarray] = []
        self.precomputed_queries: Dict[str, np.ndarray] = {}

        self._model = None
        self._processor = None

        self._load_index()
        if query_embeddings_path is not None:
            self.load_query_embeddings(query_embeddings_path)

    def _load_index(self) -> None:
        manifest_path = self.embeddings_dir / "manifest.json"
        if not manifest_path.exists():
            raise FileNotFoundError(f"Manifest not found: {manifest_path}")

        self.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.doc_embeddings = []
        for entry in self.manifest:
            emb_rel = entry["embedding_path"]
            # Handle both 'embeddings/foo.npy' and 'foo.npy'
            emb_path = self.embeddings_dir / emb_rel
            if not emb_path.exists():
                emb_path = self.embeddings_dir / Path(emb_rel).name
            if not emb_path.exists():
                raise FileNotFoundError(f"Embedding file not found: {emb_path}")
            arr = np.load(emb_path).astype(np.float32)
            self.doc_embeddings.append(arr)

    def load_query_embeddings(self, path: str | Path) -> None:
        """Load precomputed query embeddings from an .npz file (keyed by query string or id)."""
        data = np.load(path, allow_pickle=False)
        self.precomputed_queries = {k: data[k].astype(np.float32) for k in data.files}

    def _load_model(self) -> None:
        if self._model is not None and self._processor is not None:
            return
        import torch
        from colpali_engine.models import ColPali, ColPaliProcessor

        device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.bfloat16 if device == "cuda" else torch.float32
        self._processor = ColPaliProcessor.from_pretrained(self.model_name)
        self._model = ColPali.from_pretrained(
            self.model_name, torch_dtype=dtype
        ).to(device).eval()

    def encode_query(self, query: str) -> np.ndarray:
        if query in self.precomputed_queries:
            return self.precomputed_queries[query]

        try:
            import torch

            self._load_model()
            batch = self._processor.process_queries([query]).to(self._model.device)
            with torch.no_grad():
                emb = self._model(**batch)
            return emb[0].cpu().float().numpy()
        except Exception as exc:
            raise RuntimeError(
                f"Query {query!r} was not found in precomputed query_embeddings.npz, "
                f"and live encoding via colpali-engine ({self.model_name}) is not "
                f"available in this environment: {exc}"
            ) from exc

    def retrieve(
        self, query: str, k: int = 5, doc_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve top-k pages using ColPali MaxSim scoring, optionally scoped to doc_id."""
        if doc_id is not None:
            norm_target = doc_id[:-4] if doc_id.lower().endswith(".pdf") else doc_id
            per_doc_dir = Path("data/processed") / norm_target / "colpali_embeddings"
            if (per_doc_dir / "manifest.json").exists():
                sub = VisualPipeline(
                    embeddings_dir=per_doc_dir,
                    model_name=self.model_name,
                    query_embeddings_path=None,
                )
                sub.precomputed_queries = self.precomputed_queries
                sub._model = self._model
                sub._processor = self._processor
                return sub.retrieve(query=query, k=k, doc_id=None)

            matching_indices = [
                i
                for i, entry in enumerate(self.manifest)
                if (str(entry["doc_id"])[:-4] if str(entry["doc_id"]).lower().endswith(".pdf") else str(entry["doc_id"])) == norm_target
            ]
            if not matching_indices:
                raise ValueError(f"No visual embeddings found for doc_id={doc_id!r}")
        else:
            matching_indices = list(range(len(self.manifest)))

        q_emb = self.encode_query(query)
        scores = np.array(
            [maxsim_score(q_emb, self.doc_embeddings[i]) for i in matching_indices],
            dtype=np.float32,
        )
        top_k = min(k, len(matching_indices))
        top_pos = np.argsort(-scores)[:top_k]

        results: List[Dict[str, Any]] = []
        for pos in top_pos:
            idx = matching_indices[int(pos)]
            entry = self.manifest[idx]
            entry_doc_id = str(entry["doc_id"])
            if not entry_doc_id.lower().endswith(".pdf"):
                entry_doc_id = f"{entry_doc_id}.pdf"
            results.append(
                {
                    "doc_id": entry_doc_id,
                    "page_number": int(entry["page_number"]),
                    "score": float(scores[int(pos)]),
                }
            )
        return results


_DEFAULT_VISUAL_PIPELINE: Optional[VisualPipeline] = None


def retrieve(
    query: str,
    k: int = 5,
    pipeline: Optional[VisualPipeline] = None,
    doc_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Module-level retrieve() helper matching OCR pipeline's return shape."""
    global _DEFAULT_VISUAL_PIPELINE
    if pipeline is not None:
        return pipeline.retrieve(query=query, k=k, doc_id=doc_id)

    if doc_id is not None:
        norm_target = doc_id[:-4] if doc_id.lower().endswith(".pdf") else doc_id
        per_doc_dir = Path("data/processed") / norm_target / "colpali_embeddings"
        if (per_doc_dir / "manifest.json").exists():
            sub = VisualPipeline(embeddings_dir=per_doc_dir, query_embeddings_path=None)
            return sub.retrieve(query=query, k=k)

    if _DEFAULT_VISUAL_PIPELINE is None:
        _DEFAULT_VISUAL_PIPELINE = VisualPipeline()
    return _DEFAULT_VISUAL_PIPELINE.retrieve(query=query, k=k, doc_id=doc_id)
