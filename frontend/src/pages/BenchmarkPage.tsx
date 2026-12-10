import { useEffect, useState } from "react";
import { QuestionItem } from "../types";
import { playBeep } from "../utils/synth";

const API_BASE = "http://127.0.0.1:8000";

export function BenchmarkPage() {
  const [questions, setQuestions] = useState<QuestionItem[]>([]);
  const [filter, setFilter] = useState<"all" | "table" | "chart" | "prose">("all");
  const [selected, setSelected] = useState<QuestionItem | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/questions`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((data: QuestionItem[]) => {
        setQuestions(data);
        if (data.length > 0) setSelected(data[4] ?? data[0]); // default to q5 (classic table win)
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"));
  }, []);

  const filtered = filter === "all" ? questions : questions.filter((q) => q.type === filter);

  if (error) {
    return (
      <div style={{ padding: "16px", border: "1px solid #ff4d4d" }}>
        Backend error: {error}. Start FastAPI with <code>uvicorn app.main:app --reload --port 8000</code>.
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
      <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", alignItems: "center" }}>
        <span style={{ fontWeight: "bold", color: "var(--accent)" }}>FILTER:</span>
        {(["all", "table", "chart", "prose"] as const).map((f) => (
          <button
            key={f}
            className="y2k-btn"
            onClick={() => {
              playBeep(820, 0.04);
              setFilter(f);
            }}
            style={{
              padding: "4px 10px",
              fontSize: "0.75rem",
              background: filter === f ? "var(--accent)" : "transparent",
              color: filter === f ? "#050510" : "var(--accent)",
            }}
          >
            {f.toUpperCase()}
          </button>
        ))}
        <span style={{ fontSize: "0.78rem", opacity: 0.8 }}>({filtered.length} questions)</span>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))",
          gap: "14px",
        }}
      >
        {/* Question List */}
        <div
          style={{
            maxHeight: "420px",
            overflowY: "auto",
            border: "1px solid var(--accent)",
            background: "rgba(255,255,255,0.75)",
          }}
        >
          {filtered.map((q) => {
            const active = selected?.id === q.id;
            return (
              <div
                key={q.id}
                onClick={() => {
                  playBeep(760, 0.03);
                  setSelected(q);
                }}
                style={{
                  padding: "8px 10px",
                  borderBottom: "1px solid rgba(255,255,255,0.1)",
                  cursor: "pointer",
                  background: active ? "rgba(0, 229, 255, 0.16)" : "transparent",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.75rem" }}>
                  <strong style={{ color: "var(--accent)" }}>
                    {q.id} [{q.type}]
                  </strong>
                  <span>
                    OCR:{q.grades?.ocr_grade ?? "?"} | VIS:{q.grades?.visual_grade ?? "?"}
                  </span>
                </div>
                <div style={{ fontSize: "0.78rem", marginTop: "3px", opacity: 0.9 }}>{q.query}</div>
              </div>
            );
          })}
        </div>

        {/* Side-by-Side Detail */}
        {selected && (
          <div
            style={{
              border: "1px solid var(--accent)",
              padding: "12px",
              background: "rgba(255,255,255,0.75)",
              display: "flex",
              flexDirection: "column",
              gap: "10px",
            }}
          >
            <div>
              <div style={{ fontSize: "0.75rem", color: "var(--accent)" }}>
                {selected.id.toUpperCase()} // GOLD: {selected.gold_doc} p.{selected.gold_page}
              </div>
              <div style={{ fontWeight: "bold", marginTop: "4px" }}>{selected.query}</div>
            </div>

            <div style={{ border: "1px solid var(--accent)", padding: "8px" }}>
              <div style={{ fontSize: "0.75rem", color: "var(--accent)", fontWeight: "bold" }}>
                OCR-FIRST ({selected.grades?.ocr_grade ?? "ungraded"}) — cited: {JSON.stringify(selected.ocr.cited_pages)}
              </div>
              <div style={{ fontSize: "0.82rem", marginTop: "4px" }}>{selected.ocr.answer}</div>
              <div style={{ fontSize: "0.7rem", opacity: 0.75, marginTop: "4px" }}>
                Top-5 pages: {selected.ocr.retrieved.map((r) => `p.${r.page_number}`).join(", ")}
              </div>
            </div>

            <div style={{ border: "1px solid var(--accent)", padding: "8px" }}>
              <div style={{ fontSize: "0.75rem", color: "var(--accent)", fontWeight: "bold" }}>
                VISUAL-FIRST ({selected.grades?.visual_grade ?? "ungraded"}) — cited: {JSON.stringify(selected.visual.cited_pages)}
              </div>
              <div style={{ fontSize: "0.82rem", marginTop: "4px" }}>{selected.visual.answer}</div>
              <div style={{ fontSize: "0.7rem", opacity: 0.75, marginTop: "4px" }}>
                Top-5 pages: {selected.visual.retrieved.map((r) => `p.${r.page_number}`).join(", ")}
              </div>
            </div>

            {selected.grades?.notes && (
              <div style={{ fontSize: "0.72rem", opacity: 0.85, borderTop: "1px dashed var(--accent)", paddingTop: "6px" }}>
                <strong>Grader Notes:</strong> {selected.grades.notes}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
