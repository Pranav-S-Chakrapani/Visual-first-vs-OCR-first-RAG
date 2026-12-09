# Visual-First vs. OCR-First RAG on Table- & Chart-Heavy PDFs

A focused benchmark comparing **OCR-based RAG** (PyMuPDF + Tesseract OCR + BM25 + `all-MiniLM-L6-v2` + FAISS) against **Visual-First RAG** (ColPali late-interaction MaxSim over page embeddings + Gemini Vision) on real-world financial and policy PDFs (`apple_10k.pdf` pages 1–3 and `un_report.pdf` pages 1–100).

## Why This Project?

Standard text-extraction RAG pipelines flatten multi-column tables, charts, and visual layouts into noisy OCR text, causing both retrieval misses and numeric hallucinations. **Visual-First RAG** skips OCR entirely—retrieving document pages via **ColPali** multi-vector patch embeddings (MaxSim) and passing the rendered page images directly to a vision-capable LLM.

## Headline Results

Evaluated on **27 questions** (9 `table`, 9 `chart`, 9 `prose`) from `data/questions/questions.jsonl`:

| Pipeline | Question Type | N | Hit@1 | Hit@5 | Citation Accuracy (automated) | Answer Accuracy (LLM-verified against source page) | Unsupported Rate |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr | table | 9 | 44.4% | 66.7% | 55.6% | 55.6% | 11.1% |
| ocr | chart | 9 | 66.7% | 88.9% | 88.9% | 66.7% | 11.1% |
| ocr | prose | 9 | 100.0% | 100.0% | 100.0% | 88.9% | 0.0% |
| **ocr** | **overall** | **27** | **70.4%** | **85.2%** | **81.5%** | **70.4%** | **7.4%** |
| visual | table | 9 | 55.6% | 77.8% | 66.7% | 66.7% | 0.0% |
| visual | chart | 9 | 100.0% | 100.0% | 100.0% | 94.4% | 0.0% |
| visual | prose | 9 | 66.7% | 100.0% | 100.0% | 88.9% | 0.0% |
| **visual** | **overall** | **27** | **74.1%** | **92.6%** | **88.9%** | **83.3%** | **0.0%** |

> **Key Takeaway:** Visual RAG lifts overall LLM-verified answer accuracy from **70.4% → 83.3%** (+12.9 pp) and eliminates unsupported abstentions (**7.4% → 0.0%**), driven by large gains on **charts** (94.4% vs. 66.7%) and **tables** (66.7% vs. 55.6%).

## Architecture

| Component | OCR-First Pipeline | Visual-First Pipeline |
| :--- | :--- | :--- |
| **Page Representation** | PyMuPDF render → Tesseract OCR text | Rendered page PNG + ColPali patch embeddings |
| **Retrieval** | Hybrid: BM25 (`rank_bm25`) + Dense (`all-MiniLM-L6-v2` + FAISS) | Late-interaction MaxSim (`np.einsum` + `max` + `sum`) |
| **Generation** | `gemini-3.5-flash-lite` (OCR text prompt) | `gemini-3.5-flash-lite` (page PNG vision input) |

## Repository Structure

```text
.
├── data/
│   ├── pdfs/                       # Input PDFs (apple_10k.pdf, un_report.pdf)
│   ├── questions/questions.jsonl   # 27 evaluation questions {id, query, type, gold_doc, gold_page}
│   └── processed/
│       ├── colpali_embeddings/     # 103 .npy page embeddings, manifest.json, query_embeddings.npz
│       └── ocr_chunks.json         # Cached page-level OCR text
├── pipelines/
│   ├── ocr_pipeline/               # PyMuPDF + Tesseract + BM25 + FAISS retrieval
│   └── visual_pipeline/            # ColPali MaxSim retrieval (retrieve.py)
├── generation/
│   └── answer.py                   # Gemini generation with strict page-level citations
├── eval/
│   ├── questions_loader.py         # JSONL loader with PDF page-range validation
│   ├── run_both.py                 # Runs both pipelines on all 27 questions -> raw_outputs.json
│   ├── auto_grade.py               # LLM-assisted grading against gold page images
│   ├── label_answers.py            # Interactive CLI for human grading -> human_labels.json
│   ├── compute_metrics.py          # Computes Hit@1, Hit@5, Citation/Answer Accuracy -> results.md
│   └── generate_error_analysis.py  # Generates error_analysis.md
├── reports/
│   ├── results.md                  # Aggregate metrics table
│   ├── error_analysis.md           # Failure breakdown & per-question disagreements
│   └── conclusion.md               # Summary of findings and caveats
├── tests/test_sanity.py            # Sanity-check tests
├── requirements.txt
└── requirements-lock.txt           # Exact pinned environment for reports/results.md
```

## How to Reproduce

1. **Install dependencies** (and ensure Tesseract OCR is installed on `PATH` or at `C:\Program Files\Tesseract-OCR\tesseract.exe`):
   ```powershell
   pip install -r requirements.txt
   ```
   *(For exact pinned versions, use `pip install -r requirements-lock.txt`.)*
2. **Configure API key**: Copy `.env.example` to `.env` and set `GOOGLE_API_KEY`.
3. **Run both pipelines** over all 27 questions:
   ```powershell
   python -m eval.run_both
   ```
4. **Grade & compute metrics**:
   ```powershell
   python -m eval.auto_grade        # or python -m eval.label_answers for manual grading
   python -m eval.compute_metrics
   python -m eval.generate_error_analysis
   ```
5. **Run sanity tests**:
   ```powershell
   python -m pytest -v
   ```

## Known Limitations

- **Small sample size**: Evaluated on N = 27 questions (9 per category) across 2 PDFs.
- **Precomputed ColPali query embeddings**: `pipelines/visual_pipeline/retrieve.py` looks up query embeddings by exact string match in `data/processed/colpali_embeddings/query_embeddings.npz`; if a query is missing, it attempts live encoding via `colpali-engine` (`vidore/colpali-v1.3`) and raises a `RuntimeError` if not installed locally.
- **Automated grading**: Answer accuracy in `reports/results.md` was graded in a single pass by `gemini-3.5-flash-lite` against the gold page image, without human cross-check.
- **Generation model & benchmarking**: Uses `gemini-3.5-flash-lite` due to API key model-access constraints; end-to-end latency and token cost were not benchmarked.

## Reports

- [reports/results.md](reports/results.md) — Full metrics table
- [reports/error_analysis.md](reports/error_analysis.md) — OCR retrieval vs. generation failure breakdown and per-question disagreements
- [reports/conclusion.md](reports/conclusion.md) — Concise summary of findings and next steps
