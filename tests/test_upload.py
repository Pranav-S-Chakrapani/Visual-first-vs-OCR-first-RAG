import shutil
from pathlib import Path
from unittest.mock import patch

import fitz
import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from pipelines.ocr_pipeline import retrieve as ocr_retrieve
from pipelines.visual_pipeline.retrieve import VisualPipeline, retrieve as visual_retrieve


def _make_sample_pdf(path: Path) -> None:
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((72, 72), "Quarterly Revenue Report: $42 million")
    p2 = doc.new_page()
    p2.insert_text((72, 72), "Operating Expenses: $18 million")
    doc.save(path)
    doc.close()


def test_upload_and_per_doc_retrieve(tmp_path: Path) -> None:
    sample_pdf = tmp_path / "Sample_Test_Doc.pdf"
    _make_sample_pdf(sample_pdf)

    doc_id = "sample_test_doc"
    uploaded_pdf = Path("data/pdfs") / f"{doc_id}.pdf"
    processed_dir = Path("data/processed") / doc_id

    fake_ocr = iter(
        [
            "Quarterly Revenue Report: $42 million",
            "Operating Expenses: $18 million",
        ]
    )
    # 2 pages, each (4 patches, 128 dim)
    fake_colpali_embs = [
        np.array([[1.0, 0.0, 0.0, 0.0]] * 4, dtype=np.float32),
        np.array([[0.0, 1.0, 0.0, 0.0]] * 4, dtype=np.float32),
    ]

    try:
        with (
            patch("pipelines.ingest.pytesseract.image_to_string", side_effect=lambda _: next(fake_ocr)),
            patch("pipelines.ingest.encode_pages_colpali", return_value=fake_colpali_embs),
        ):
            client = TestClient(app)
            with sample_pdf.open("rb") as f:
                resp = client.post(
                    "/api/upload",
                    files={"file": ("Sample_Test_Doc.pdf", f, "application/pdf")},
                )
            assert resp.status_code == 200
            body = resp.json()
            assert body["status"] == "indexed"
            assert body["doc_id"] == doc_id
            assert body["pages"] == 2

        assert (processed_dir / "ocr_chunks.json").exists()
        assert (processed_dir / "faiss.index").exists()
        assert (processed_dir / "colpali_embeddings" / "manifest.json").exists()

        # Test OCR retrieve scoped to doc_id
        ocr_res = ocr_retrieve("What was the quarterly revenue?", k=1, method="dense", doc_id=doc_id)
        assert len(ocr_res) == 1
        assert ocr_res[0]["doc_id"] == f"{doc_id}.pdf"
        assert ocr_res[0]["page_number"] == 1

        # Test Visual retrieve scoped to doc_id
        vis_pipe = VisualPipeline(
            embeddings_dir=processed_dir / "colpali_embeddings",
            query_embeddings_path=None,
        )
        vis_pipe.precomputed_queries["What were operating expenses?"] = np.array(
            [[0.0, 1.0, 0.0, 0.0]], dtype=np.float32
        )
        vis_res = visual_retrieve("What were operating expenses?", k=1, pipeline=vis_pipe, doc_id=doc_id)
        assert len(vis_res) == 1
        assert vis_res[0]["doc_id"] == f"{doc_id}.pdf"
        assert vis_res[0]["page_number"] == 2
    finally:
        if uploaded_pdf.exists():
            uploaded_pdf.unlink()
        if processed_dir.exists():
            shutil.rmtree(processed_dir)


def test_upload_rejects_non_pdf(tmp_path: Path) -> None:
    fake_pdf = tmp_path / "not_a_pdf.pdf"
    fake_pdf.write_text("This is plain text, not a PDF.", encoding="utf-8")

    client = TestClient(app)
    with fake_pdf.open("rb") as f:
        resp = client.post(
            "/api/upload",
            files={"file": ("not_a_pdf.pdf", f, "application/pdf")},
        )
    assert resp.status_code == 400
    assert resp.json()["error"] == "File is not a valid PDF"
    assert not (Path("data/pdfs") / "not_a_pdf.pdf").exists()
    assert not (Path("data/processed") / "not_a_pdf").exists()


def test_upload_rejects_oversized_pdf(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("MAX_UPLOAD_MB", "1")
    big_pdf = tmp_path / "big.pdf"
    big_pdf.write_bytes(b"%PDF-1.4\n" + b"0" * (1024 * 1024 + 100))

    client = TestClient(app)
    with big_pdf.open("rb") as f:
        resp = client.post(
            "/api/upload",
            files={"file": ("big.pdf", f, "application/pdf")},
        )
    assert resp.status_code == 413
    assert "exceeds maximum size of 1MB" in resp.json()["error"]
    assert not (Path("data/pdfs") / "big.pdf").exists()


def test_upload_duplicate_filename_gets_unique_doc_id(tmp_path: Path) -> None:
    sample_pdf = tmp_path / "dup_doc.pdf"
    _make_sample_pdf(sample_pdf)
    created_ids = []

    try:
        with (
            patch("pipelines.ingest.pytesseract.image_to_string", return_value="page text"),
            patch(
                "pipelines.ingest.encode_pages_colpali",
                return_value=[
                    np.array([[1.0, 0.0, 0.0, 0.0]], dtype=np.float32),
                    np.array([[0.0, 1.0, 0.0, 0.0]], dtype=np.float32),
                ],
            ),
        ):
            client = TestClient(app)
            for _ in range(2):
                with sample_pdf.open("rb") as f:
                    resp = client.post(
                        "/api/upload",
                        files={"file": ("dup_doc.pdf", f, "application/pdf")},
                    )
                assert resp.status_code == 200
                created_ids.append(resp.json()["doc_id"])

        assert len(set(created_ids)) == 2
        assert created_ids[0] == "dup_doc"
        assert created_ids[1].startswith("dup_doc_")
    finally:
        for cid in created_ids:
            p = Path("data/pdfs") / f"{cid}.pdf"
            if p.exists():
                p.unlink()
            d = Path("data/processed") / cid
            if d.exists():
                shutil.rmtree(d)
