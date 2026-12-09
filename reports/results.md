# OCR vs ColPali Visual RAG Evaluation Results

Evaluated on **27** questions from `data/questions/questions.jsonl`.
*(Note: Answer accuracy grading was performed by Gemini (`gemini-3.5-flash-lite`) against the actual gold page image, not a human rater.)*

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
