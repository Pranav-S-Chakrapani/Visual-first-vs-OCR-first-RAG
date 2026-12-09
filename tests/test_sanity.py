import json
from pathlib import Path
from unittest.mock import patch

import fitz
import pytest

from eval.questions_loader import load_questions
from pipelines.ocr_pipeline import OCRPipeline, retrieve


def _make_dummy_pdf(path: Path, num_pages: int) -> None:
    doc = fitz.open()
    for i in range(num_pages):
        page = doc.new_page()
        page.insert_text((72, 72), f"Dummy page {i + 1}")
    doc.save(path)
    doc.close()


def test_questions_loader_valid_and_invalid(tmp_path: Path) -> None:
    pdfs_dir = tmp_path / "pdfs"
    pdfs_dir.mkdir()
    _make_dummy_pdf(pdfs_dir / "apple_10k.pdf", 3)
    _make_dummy_pdf(pdfs_dir / "un_report.pdf", 105)

    valid_q = tmp_path / "valid.jsonl"
    valid_q.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "id": "q1",
                        "query": "What was Apple's revenue?",
                        "type": "table",
                        "gold_doc": "apple_10k.pdf",
                        "gold_page": 3,
                    }
                ),
                json.dumps(
                    {
                        "id": "q2",
                        "query": "What is the UN target?",
                        "type": "table",
                        "gold_doc": "un_report.pdf",
                        "gold_page": 100,
                    }
                ),
            ]
        ),
        encoding="utf-8",
    )
    loaded = load_questions(valid_q, pdfs_dir=pdfs_dir)
    assert len(loaded) == 2

    # Fails loudly when un_report.pdf gold_page > 100
    invalid_q = tmp_path / "invalid.jsonl"
    invalid_q.write_text(
        json.dumps(
            {
                "id": "q_bad",
                "query": "Out of embedded range",
                "type": "table",
                "gold_doc": "un_report.pdf",
                "gold_page": 101,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="invalid gold_page=101"):
        load_questions(invalid_q, pdfs_dir=pdfs_dir)


def test_ocr_pipeline_retrieve_bm25_dense_hybrid() -> None:
    pipeline = OCRPipeline()
    pipeline.index_chunks(
        [
            {
                "doc_id": "apple_10k.pdf",
                "page_number": 1,
                "text": "Apple Inc. Consolidated Statements of Operations. Net sales iPhone $200,583 million.",
            },
            {
                "doc_id": "apple_10k.pdf",
                "page_number": 2,
                "text": "Research and development expenses increased by 10 percent year over year.",
            },
            {
                "doc_id": "un_report.pdf",
                "page_number": 5,
                "text": "Global renewable energy capacity reached 3,870 GW in 2023.",
            },
        ]
    )

    for method in ("bm25", "dense", "hybrid"):
        results = retrieve("What were Apple iPhone net sales?", k=2, method=method, pipeline=pipeline)
        assert len(results) == 2
        assert set(results[0].keys()) == {"doc_id", "page_number", "score"}
        assert results[0]["doc_id"] == "apple_10k.pdf"
        assert results[0]["page_number"] == 1
        assert isinstance(results[0]["score"], float)


def test_ocr_pipeline_pdf_render_and_ocr_mocked(tmp_path: Path) -> None:
    pdfs_dir = tmp_path / "pdfs"
    pdfs_dir.mkdir()
    _make_dummy_pdf(pdfs_dir / "apple_10k.pdf", 2)

    fake_ocr_pages = iter(
        [
            "Cover page of Apple 10-K filing.",
            "Consolidated Balance Sheets Total assets 352,583 million.",
        ]
    )

    with patch("pipelines.ocr_pipeline.pipeline.pytesseract.image_to_string", side_effect=lambda _: next(fake_ocr_pages)):
        pipeline = OCRPipeline(pdfs_dir=pdfs_dir)
        count = pipeline.build_index()
        assert count == 2

    results = pipeline.retrieve("Total assets on balance sheet", k=1, method="dense")
    assert len(results) == 1
    assert results[0]["doc_id"] == "apple_10k.pdf"
    assert results[0]["page_number"] == 2
