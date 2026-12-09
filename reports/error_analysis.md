# Error Analysis: OCR vs ColPali Visual RAG

Source: `eval/raw_outputs.json` (27 questions) + `eval/human_labels.json`.

## 1. OCR Failure Breakdown

- **Total OCR failures**: 8
- **Retrieval failures** (gold page not in OCR top-5): **4**
- **Generation failures** (gold page in OCR top-5, but OCR text insufficient / wrong citation): **4**

## 2. Disagreements (One Correct, One Wrong/Partial)

### q5 (table) — Gold: `un_report` p.22
- **Question**: According to Table 1.1, how many greenfield projects were announced in developing economies in 2023?
- **OCR** (`wrong`, top-5=[25, 39, 49, 48, 43], cited=[]): unsupported
- **Visual** (`correct`, top-5=[25, 49, 40, 22, 26], cited=[22]): 8 007
- **Likely cause**: Retrieval failure: gold page 22 was not in OCR top-5 ([25, 39, 49, 48, 43]).

### q10 (chart) — Gold: `un_report` p.24
- **Question**: What was the FDI inflow value shown in Figure 1.2 for Latin America and the Caribbean in 2023?
- **OCR** (`wrong`, top-5=[24, 33, 14, 13, 37], cited=[24]): 196 billion dollars
- **Visual** (`correct`, top-5=[24, 32, 33, 14, 13], cited=[24]): 193 billion
- **Likely cause**: Generation/citation mismatch: gold page 24 was retrieved, but OCR cited [24].

### q12 (chart) — Gold: `un_report` p.27
- **Question**: According to Figure 1.4, how many greenfield project announcements did the United States receive as a top-five recipient?
- **OCR** (`wrong`, top-5=[26, 37, 30, 43, 24], cited=[]): unsupported
- **Visual** (`correct`, top-5=[27, 26, 39, 36, 25], cited=[27]): 2 152
- **Likely cause**: Retrieval failure: gold page 27 was not in OCR top-5 ([26, 37, 30, 43, 24]).

### q13 (chart) — Gold: `un_report` p.30
- **Question**: According to Figure 1.6, what was the percentage change in FDI inflows to North Africa in 2023?
- **OCR** (`wrong`, top-5=[24, 30, 28, 13, 36], cited=[30]): According to Figure 1.6, FDI inflows to North Africa declined by 13 per cent in 2023.
- **Visual** (`correct`, top-5=[30, 24, 28, 32, 13], cited=[30]): FDI inflows to North Africa declined by 12 per cent in 2023.
- **Likely cause**: Generation/citation mismatch: gold page 30 was retrieved, but OCR cited [30].

### q17 (chart) — Gold: `un_report` p.83
- **Question**: According to Figure II.16, how many international investment agreements (IIAs) were in force at the end of 2023?
- **OCR** (`correct`, top-5=[83, 84, 88, 85, 87], cited=[83]): According to Figure II.16, there were 2,608 IIAs in force at the end of 2023.
- **Visual** (`partial`, top-5=[83, 84, 86, 85, 87], cited=[83]): According to Figure II.16 on page 83, the number of IIAs in force was 2,608.
- **Likely cause**: Generation/citation mismatch: gold page 83 was retrieved, but VISUAL cited [83].

## 3. Both Pipelines Failed

### q7 (table) — Gold: `un_report` p.41
- **Question**: According to Table 1.4, what was the 2023 value of announced greenfield projects in the automotive industry?
- **OCR** (`wrong`, top-5=[40, 49, 43, 44, 39], cited=[40]): 91 billion dollars
- **Visual** (`wrong`, top-5=[40, 43, 44, 42, 25], cited=[40]): $91 billion
- **Why it was hard**: Retrieval failure: gold page 41 was not in OCR top-5 ([40, 49, 43, 44, 39]). Retrieval failure: gold page 41 was not in VISUAL top-5 ([40, 43, 44, 42, 25]).

### q8 (table) — Gold: `un_report` p.48
- **Question**: According to Table 1.11, how many investment projects in water, sanitation and hygiene (WASH) were recorded in developing countries in 2023?
- **OCR** (`wrong`, top-5=[47, 49, 51, 48, 67], cited=[47]): 30
- **Visual** (`wrong`, top-5=[51, 49, 47, 92, 48], cited=[47]): 30
- **Why it was hard**: Generation/citation mismatch: gold page 48 was retrieved, but OCR cited [47]. Generation/citation mismatch: gold page 48 was retrieved, but VISUAL cited [47].

### q9 (table) — Gold: `un_report` p.77
- **Question**: According to Table II.1, how many investment projects were screened in Spain in 2023?
- **OCR** (`wrong`, top-5=[76, 75, 43, 83, 11], cited=[76]): According to Table II.1, 108 investment projects were screened in Spain in 2023.
- **Visual** (`wrong`, top-5=[76, 27, 92, 38, 46], cited=[76]): 108
- **Why it was hard**: Retrieval failure: gold page 77 was not in OCR top-5 ([76, 75, 43, 83, 11]). Retrieval failure: gold page 77 was not in VISUAL top-5 ([76, 27, 92, 38, 46]).

### q23 (prose) — Gold: `un_report` p.75
- **Question**: Which four countries implemented new FDI screening regimes in 2023?
- **OCR** (`wrong`, top-5=[75, 77, 15, 73, 74], cited=[75]): Belgium, Estonia, Luxembourg and Sweden implemented new FDI screening regimes in 2023.
- **Visual** (`wrong`, top-5=[77, 64, 75, 15, 74], cited=[75]): Belgium, Estonia, Luxembourg, and Sweden implemented new FDI screening regimes in 2023.
- **Why it was hard**: Generation/citation mismatch: gold page 75 was retrieved, but OCR cited [75]. Generation/citation mismatch: gold page 75 was retrieved, but VISUAL cited [75].

