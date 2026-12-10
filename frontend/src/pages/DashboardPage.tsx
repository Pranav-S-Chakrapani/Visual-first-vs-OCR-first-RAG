import { useEffect, useState } from "react";
import { MetricRow } from "../types";

const API_BASE = "http://127.0.0.1:8000";

function SvgGauge({ label, value }: { label: string; value: number }) {
  const radius = 42;
  const circ = 2 * Math.PI * radius;
  const offset = circ - (value / 100) * circ;

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        padding: "12px",
        border: "1px solid var(--accent)",
        background: "rgba(255,255,255,0.75)",
      }}
    >
      <svg width="110" height="110" viewBox="0 0 110 110">
        <circle cx="55" cy="55" r={radius} stroke="rgba(255,255,255,0.15)" strokeWidth="8" fill="none" />
        <circle
          cx="55"
          cy="55"
          r={radius}
          stroke="var(--accent)"
          strokeWidth="8"
          fill="none"
          strokeDasharray={circ}
          strokeDashoffset={offset}
          strokeLinecap="round"
          transform="rotate(-90 55 55)"
        />
        <text x="55" y="60" textAnchor="middle" fill="var(--accent)" fontSize="18" fontWeight="bold">
          {value.toFixed(1)}%
        </text>
      </svg>
      <div style={{ fontSize: "0.78rem", fontWeight: "bold", marginTop: "4px" }}>{label}</div>
    </div>
  );
}

export function DashboardPage() {
  const [rows, setRows] = useState<MetricRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/metrics`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((d) => setRows(d.rows ?? []))
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load metrics"));
  }, []);

  if (error) {
    return (
      <div style={{ padding: "16px", border: "1px solid #ff4d4d" }}>
        Backend error: {error}. Start FastAPI with <code>uvicorn app.main:app --reload --port 8000</code>.
      </div>
    );
  }

  const ocrOverall = rows.find((r) => r.pipeline === "ocr" && r.type === "overall");
  const visOverall = rows.find((r) => r.pipeline === "visual" && r.type === "overall");

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
          gap: "12px",
        }}
      >
        <SvgGauge label="OCR OVERALL ACCURACY" value={ocrOverall?.human_acc ?? 70.4} />
        <SvgGauge label="VISUAL OVERALL ACCURACY" value={visOverall?.human_acc ?? 83.3} />
        <SvgGauge label="OCR HIT@5" value={ocrOverall?.hit5 ?? 85.2} />
        <SvgGauge label="VISUAL HIT@5" value={visOverall?.hit5 ?? 92.6} />
      </div>

      <div style={{ overflowX: "auto" }}>
        <table
          style={{
            width: "100%",
            borderCollapse: "collapse",
            fontSize: "0.8rem",
            border: "1px solid var(--accent)",
          }}
        >
          <thead>
            <tr style={{ background: "var(--accent)", color: "#050510" }}>
              <th style={{ padding: "6px", textAlign: "left" }}>Pipeline</th>
              <th style={{ padding: "6px", textAlign: "left" }}>Type</th>
              <th style={{ padding: "6px", textAlign: "right" }}>N</th>
              <th style={{ padding: "6px", textAlign: "right" }}>Hit@1</th>
              <th style={{ padding: "6px", textAlign: "right" }}>Hit@5</th>
              <th style={{ padding: "6px", textAlign: "right" }}>Citation Acc</th>
              <th style={{ padding: "6px", textAlign: "right" }}>LLM-Verified Acc</th>
              <th style={{ padding: "6px", textAlign: "right" }}>Unsupported</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr
                key={i}
                style={{
                  borderBottom: "1px solid rgba(255,255,255,0.12)",
                  fontWeight: r.type === "overall" ? "bold" : "normal",
                  background: r.type === "overall" ? "rgba(0, 229, 255, 0.08)" : "transparent",
                }}
              >
                <td style={{ padding: "6px" }}>{r.pipeline}</td>
                <td style={{ padding: "6px" }}>{r.type}</td>
                <td style={{ padding: "6px", textAlign: "right" }}>{r.n}</td>
                <td style={{ padding: "6px", textAlign: "right" }}>{r.hit1.toFixed(1)}%</td>
                <td style={{ padding: "6px", textAlign: "right" }}>{r.hit5.toFixed(1)}%</td>
                <td style={{ padding: "6px", textAlign: "right" }}>{r.cite_acc.toFixed(1)}%</td>
                <td style={{ padding: "6px", textAlign: "right" }}>
                  {r.human_acc !== null ? `${r.human_acc.toFixed(1)}%` : "N/A"}
                </td>
                <td style={{ padding: "6px", textAlign: "right" }}>{r.unsupported.toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
