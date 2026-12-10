import { useState } from "react";
import { playBeep, playErrorChime } from "../utils/synth";

const API_BASE = "http://127.0.0.1:8000";

interface TerminalEntry {
  role: "user" | "bot";
  text: string;
  pipeline?: string;
  cited?: number[];
}

export function ChatPage() {
  const [pipeline, setPipeline] = useState<"auto" | "visual" | "ocr">("auto");
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [entries, setEntries] = useState<TerminalEntry[]>([
    {
      role: "bot",
      text: "GEMINI_QA.EXE ready. Ask any question about apple_10k.pdf, un_report.pdf, or the benchmark.",
    },
  ]);

  const send = async (q?: string) => {
    const query = (q ?? input).trim();
    if (!query || loading) return;
    playBeep(880, 0.04);
    setEntries((e) => [...e, { role: "user", text: query }]);
    if (!q) setInput("");
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: query, pipeline, k: 3 }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      playBeep(1040, 0.05);
      setEntries((e) => [
        ...e,
        { role: "bot", text: data.reply, pipeline: data.pipeline, cited: data.cited_pages },
      ]);
    } catch (err) {
      playErrorChime();
      setEntries((e) => [
        ...e,
        {
          role: "bot",
          text: `Error: ${err instanceof Error ? err.message : "Backend offline"}. Run: uvicorn app.main:app --reload --port 8000`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
      <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
        <span style={{ fontWeight: "bold", color: "var(--accent)" }}>PIPELINE:</span>
        {(["auto", "visual", "ocr"] as const).map((p) => (
          <button
            key={p}
            className="y2k-btn"
            onClick={() => setPipeline(p)}
            style={{
              padding: "4px 10px",
              fontSize: "0.75rem",
              background: pipeline === p ? "var(--accent)" : "transparent",
              color: pipeline === p ? "#050510" : "var(--accent)",
            }}
          >
            {p.toUpperCase()}
          </button>
        ))}
      </div>

      <div
        style={{
          height: "320px",
          overflowY: "auto",
          border: "1px solid var(--accent)",
          background: "rgba(255,255,255,0.75)",
          padding: "12px",
          display: "flex",
          flexDirection: "column",
          gap: "10px",
          fontSize: "0.84rem",
        }}
      >
        {entries.map((m, i) => (
          <div
            key={i}
            style={{
              alignSelf: m.role === "user" ? "flex-end" : "flex-start",
              maxWidth: "85%",
              padding: "8px 10px",
              border: "1px solid var(--accent)",
              background: m.role === "user" ? "rgba(0, 229, 255, 0.14)" : "rgba(255,255,255,0.75)",
            }}
          >
            <div>{m.text}</div>
            {m.pipeline && (
              <div style={{ fontSize: "0.7rem", opacity: 0.75, marginTop: "4px" }}>
                pipeline={m.pipeline} {m.cited && m.cited.length > 0 ? `| cited_pages=${JSON.stringify(m.cited)}` : ""}
              </div>
            )}
          </div>
        ))}
        {loading && <div style={{ opacity: 0.75 }}>Querying Gemini...</div>}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send();
        }}
        style={{ display: "flex", gap: "8px" }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question about apple_10k.pdf, un_report.pdf, or the benchmark..."
          style={{
            flex: 1,
            background: "rgba(255,255,255,0.75)",
            color: "var(--text)",
            border: "2px solid var(--accent)",
            padding: "8px 10px",
            fontFamily: "inherit",
          }}
        />
        <button className="y2k-btn" type="submit" disabled={loading}>
          EXECUTE
        </button>
      </form>
    </div>
  );
}
