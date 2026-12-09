import argparse
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv
from google import genai
from google.genai import types

from generation.answer import _load_page_png_bytes

load_dotenv()

_GRADER_SYSTEM = (
    "You are a strict, impartial document QA grader. You are given a single gold source page image, "
    "a question, and two candidate answers (OCR and Visual). Grade EACH answer independently against "
    "ONLY what is visibly shown on the gold page image — never compare one candidate against the other.\n\n"
    "Grading rules:\n"
    '- "correct": the answer is factually accurate and complete based on the page image.\n'
    '- "partial": the answer is incomplete (e.g. missing part of a multi-part answer) but NOT factually incorrect.\n'
    '- "wrong": the number/fact does not match what is on the page (even if close), or the answer is "unsupported".\n\n'
    "Respond strictly in JSON with keys:\n"
    '  "ocr_grade": "correct" | "partial" | "wrong",\n'
    '  "ocr_justification": "one sentence",\n'
    '  "visual_grade": "correct" | "partial" | "wrong",\n'
    '  "visual_justification": "one sentence"'
)


def _parse_grade_json(text: str) -> Dict[str, str]:
    cleaned = text.strip()
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        cleaned = match.group(0)
    data = json.loads(cleaned)
    valid = {"correct", "partial", "wrong"}
    ocr_g = str(data.get("ocr_grade", "wrong")).strip().lower()
    vis_g = str(data.get("visual_grade", "wrong")).strip().lower()
    return {
        "ocr_grade": ocr_g if ocr_g in valid else "wrong",
        "visual_grade": vis_g if vis_g in valid else "wrong",
        "ocr_justification": str(data.get("ocr_justification", "")).strip(),
        "visual_justification": str(data.get("visual_justification", "")).strip(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="LLM-assisted grading against gold page images.")
    parser.add_argument(
        "--ids",
        nargs="+",
        default=None,
        help="Optional list of question IDs to (re-)grade, overwriting existing labels for those IDs.",
    )
    args = parser.parse_args()
    target_ids = set(args.ids) if args.ids else None

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is not set in environment or .env")

    client = genai.Client(api_key=api_key)
    raw_outputs = json.loads(Path("eval/raw_outputs.json").read_text(encoding="utf-8"))
    out_path = Path("eval/human_labels.json")
    labels: Dict[str, Dict[str, Any]] = {}
    if out_path.exists():
        labels = json.loads(out_path.read_text(encoding="utf-8"))

    for i, item in enumerate(raw_outputs, start=1):
        qid = item["id"]
        if target_ids is not None:
            if qid not in target_ids:
                continue
        elif qid in labels:
            continue

        png_bytes = _load_page_png_bytes(item["gold_doc"], int(item["gold_page"]))
        prompt = (
            f"Question: {item['query']}\n\n"
            f"OCR Answer: {item['ocr']['answer']}\n\n"
            f"Visual Answer: {item['visual']['answer']}"
        )

        parsed = None
        for attempt in range(4):
            try:
                resp = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=[
                        types.Part.from_bytes(data=png_bytes, mime_type="image/png"),
                        prompt,
                    ],
                    config=types.GenerateContentConfig(
                        system_instruction=_GRADER_SYSTEM,
                        temperature=0.0,
                        response_mime_type="application/json",
                    ),
                )
                parsed = _parse_grade_json(resp.text or "")
                break
            except Exception as exc:
                if attempt < 3:
                    time.sleep(2 ** (attempt + 1))
                else:
                    raise RuntimeError(f"Grader failed on {qid}: {exc}") from exc

        assert parsed is not None
        notes = f"OCR: {parsed['ocr_justification']} | Visual: {parsed['visual_justification']}"
        labels[qid] = {
            "ocr_grade": parsed["ocr_grade"],
            "visual_grade": parsed["visual_grade"],
            "notes": notes,
        }
        out_path.write_text(json.dumps(labels, indent=2), encoding="utf-8")
        print(f"[{i}/{len(raw_outputs)}] {qid}: ocr={parsed['ocr_grade']}, visual={parsed['visual_grade']}")
        time.sleep(0.5)

    print(f"Saved {len(labels)} grades to {out_path}")


if __name__ == "__main__":
    main()
