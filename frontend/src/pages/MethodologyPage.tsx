export function MethodologyPage() {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))",
          gap: "14px",
        }}
      >
        <div style={{ border: "1px solid var(--accent)", padding: "14px", background: "rgba(255,255,255,0.75)" }}>
          <h3 style={{ margin: "0 0 8px 0", color: "var(--accent)" }}>1. OCR-First Pipeline</h3>
          <ul style={{ margin: 0, paddingLeft: "18px", lineHeight: 1.6, fontSize: "0.84rem" }}>
            <li>Render PDF pages at 150 DPI via <code>PyMuPDF</code>.</li>
            <li>Extract text per page with <code>Tesseract OCR</code>.</li>
            <li>Hybrid retrieval: <code>BM25Okapi</code> + dense <code>all-MiniLM-L6-v2</code> via <code>FAISS IndexFlatIP</code>.</li>
            <li>Pass top-k OCR text blocks to <code>gemini-3.5-flash-lite</code>.</li>
          </ul>
        </div>

        <div style={{ border: "1px solid var(--accent)", padding: "14px", background: "rgba(255,255,255,0.75)" }}>
          <h3 style={{ margin: "0 0 8px 0", color: "var(--accent)" }}>2. Visual-First Pipeline (ColPali)</h3>
          <ul style={{ margin: 0, paddingLeft: "18px", lineHeight: 1.6, fontSize: "0.84rem" }}>
            <li>Load 103 precomputed <code>vidore/colpali-v1.3</code> page patch embeddings.</li>
            <li>Compute late-interaction <strong>MaxSim</strong> (<code>np.einsum</code> + <code>max</code> + <code>sum</code>).</li>
            <li>Pass top-k rendered page PNGs directly to <code>gemini-3.5-flash-lite</code> vision.</li>
            <li>Preserves multi-column tables, bar charts, and numeric layout.</li>
          </ul>
        </div>
      </div>

      <div style={{ border: "1px dashed var(--accent)", padding: "14px", background: "rgba(255,255,255,0.75)", fontSize: "0.84rem" }}>
        <strong style={{ color: "var(--accent)" }}>Known Limitations:</strong>
        <ul style={{ margin: "6px 0 0 0", paddingLeft: "18px", lineHeight: 1.55 }}>
          <li>Small evaluation set (N = 27 questions across 2 PDFs: <code>apple_10k.pdf</code> pp.1–3, <code>un_report.pdf</code> pp.1–100).</li>
          <li>ColPali query embeddings are precomputed in <code>query_embeddings.npz</code>; unseen queries fall back to OCR in this environment.</li>
          <li>Answer accuracy was graded in a single automated pass by <code>gemini-3.5-flash-lite</code> against the gold page image.</li>
        </ul>
      </div>
    </div>
  );
}
