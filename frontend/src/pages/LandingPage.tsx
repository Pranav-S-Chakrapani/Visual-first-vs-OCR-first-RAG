import { useNavigate } from "react-router-dom";
import { playBeep } from "../utils/synth";

export function LandingPage() {
  const navigate = useNavigate();

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
      <div
        style={{
          padding: "20px",
          border: "2px dashed var(--accent)",
          background: "rgba(255,255,255,0.75)",
        }}
      >
        <div style={{ fontSize: "0.8rem", color: "var(--accent)", marginBottom: "8px" }}>
          &gt; SYSTEM_BOOT // VISUAL-FIRST VS OCR-FIRST RAG BENCHMARK
        </div>
        <h1 style={{ margin: "0 0 10px 0", fontSize: "clamp(1.5rem, 3vw, 2.3rem)", color: "var(--accent)" }}>
          Tables &amp; Charts Without the OCR Blindspot
        </h1>
        <p style={{ margin: "0 0 16px 0", lineHeight: 1.55, maxWidth: "780px" }}>
          Comparing <strong>OCR-First RAG</strong> (PyMuPDF + Tesseract + BM25 + all-MiniLM-L6-v2 + FAISS)
          against <strong>Visual-First RAG</strong> (ColPali late-interaction MaxSim + Gemini Vision)
          across 27 table, chart, and prose questions on <code>apple_10k.pdf</code> and <code>un_report.pdf</code>.
        </p>

        <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
          <button
            className="y2k-btn"
            onClick={() => {
              playBeep(960, 0.06);
              navigate("/benchmark");
            }}
          >
            LAUNCH BENCHMARK EXPLORER &gt;
          </button>
          <button
            className="y2k-btn"
            onClick={() => {
              playBeep(840, 0.06);
              navigate("/chat");
            }}
          >
            OPEN GEMINI QA TERMINAL
          </button>
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
          gap: "12px",
        }}
      >
        {[
          { label: "VISUAL ACCURACY", val: "83.3%", sub: "vs 70.4% OCR (+12.9 pp)" },
          { label: "CHART ACCURACY", val: "94.4%", sub: "vs 66.7% OCR (100% Hit@5)" },
          { label: "TABLE ACCURACY", val: "66.7%", sub: "vs 55.6% OCR (77.8% Hit@5)" },
          { label: "UNSUPPORTED RATE", val: "0.0%", sub: "vs 7.4% OCR abstentions" },
        ].map((card) => (
          <div
            key={card.label}
            style={{
              padding: "14px",
              border: "1px solid var(--accent)",
              background: "rgba(255,255,255,0.75)",
            }}
          >
            <div style={{ fontSize: "0.72rem", opacity: 0.8 }}>{card.label}</div>
            <div style={{ fontSize: "1.8rem", fontWeight: "bold", color: "var(--accent)", margin: "4px 0" }}>
              {card.val}
            </div>
            <div style={{ fontSize: "0.75rem", opacity: 0.85 }}>{card.sub}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
