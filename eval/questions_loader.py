import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import fitz  # PyMuPDF

REQUIRED_FIELDS = {"id", "query", "type", "gold_doc", "gold_page"}

# Per-document max page limits (e.g., only pages 1-100 of un_report.pdf are embedded)
DEFAULT_MAX_PAGE_LIMITS: Dict[str, int] = {
    "un_report.pdf": 100,
}


def load_questions(
    questions_path: str | Path = "data/questions/questions.jsonl",
    pdfs_dir: str | Path = "data/pdfs",
    max_page_limits: Optional[Dict[str, int]] = None,
) -> List[Dict[str, Any]]:
    """Load questions from JSONL and validate that every gold_page exists in its PDF."""
    questions_file = Path(questions_path)
    if not questions_file.exists():
        raise FileNotFoundError(f"Questions file not found: {questions_file}")

    pdf_root = Path(pdfs_dir)
    limits = DEFAULT_MAX_PAGE_LIMITS if max_page_limits is None else max_page_limits

    questions: List[Dict[str, Any]] = []
    pdf_page_counts: Dict[str, int] = {}

    with questions_file.open("r", encoding="utf-8") as f:
        for line_num, raw_line in enumerate(f, start=1):
            line = raw_line.strip()
            if not line:
                continue

            record = json.loads(line)
            missing = REQUIRED_FIELDS - set(record.keys())
            if missing:
                raise ValueError(
                    f"Line {line_num} in {questions_file} missing required fields: {sorted(missing)}"
                )

            gold_doc = str(record["gold_doc"])
            doc_filename = gold_doc if gold_doc.lower().endswith(".pdf") else f"{gold_doc}.pdf"
            pdf_path = pdf_root / doc_filename

            if not pdf_path.exists():
                raise FileNotFoundError(
                    f"Question '{record['id']}' references missing PDF: {pdf_path}"
                )

            if doc_filename not in pdf_page_counts:
                with fitz.open(pdf_path) as doc:
                    pdf_page_counts[doc_filename] = len(doc)

            total_pages = pdf_page_counts[doc_filename]
            gold_page = record["gold_page"]
            if not isinstance(gold_page, int) or isinstance(gold_page, bool):
                raise ValueError(
                    f"Question '{record['id']}' has non-integer gold_page: {gold_page!r}"
                )

            effective_max = min(total_pages, limits.get(doc_filename, total_pages))
            if gold_page < 1 or gold_page > effective_max:
                raise ValueError(
                    f"Question '{record['id']}' has invalid gold_page={gold_page} for "
                    f"{doc_filename} (valid range: 1..{effective_max}, PDF pages: {total_pages})"
                )

            questions.append(record)

    return questions
