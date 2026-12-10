import { useState } from "react";
import { playBeep, playErrorChime } from "../utils/synth";

interface ChatMessage {
  role: "user" | "bot";
  text: string;
  pipeline?: string;
  cited?: number[];
}

const API_BASE = "http://127.0.0.1:8000";

const QUICK_PROMPTS = [
  "What were Apple's total net sales for the three months ended September 30, 2023?",
  "According to Table 1.1, how many greenfield projects were announced in developing economies in 2023?",
  "Summarize the benchmark results",
];

export function ChatExe() {
  const [open, setOpen] = useState(false);
  const [pipeline, setPipeline] = useState<"auto" | "visual" | "ocr">("auto");
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "bot",
      text: "Chat.exe online! Ask me anything about apple_10k.pdf, un_report.pdf, or the benchmark results (powered by Gemini).",
    },
  ]);

  const sendMessage = async (textOverride?: string) => {
    const query = (textOverride ?? input).trim();
    if (!query || loading) return;

    playBeep(880, 0.04);
    setMessages((m) => [...m, { role: "user", text: query }]);
    if (!textOverride) setInput("");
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
      setMessages((m) => [
        ...m,
        {
          role: "bot",
          text: data.reply,
          pipeline: data.pipeline,
          cited: data.cited_pages,
        },
      ]);
    } catch (err) {
      playErrorChime();
      setMessages((m) => [
        ...m,
        {
          role: "bot",
          text: `Connection error: ${err instanceof Error ? err.message : "Backend offline"}. Start FastAPI with: uvicorn app.main:app --reload --port 8000`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  if (!open) {
    return (
      <button
        className="y2k-btn"
        onClick={() => {
          playBeep(880, 0.05);
          setOpen(true);
        }}
        style={{
          position: "fixed",
          bottom: "16px",
          right: "16px",
          zIndex: 60,
          padding: "10px 16px",
        }}
      >
        💬 Chat.exe (Gemini)
      </button>
    );
  }

  return (
    <div
      className="y2k-bevel"
      style={{
        position: "fixed",
        bottom: "16px",
        right: "16px",
        zIndex: 60,
        width: "min(360px, calc(100vw - 32px))",
        display: "flex",
        flexDirection: "column",
        maxHeight: "480px",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          padding: "6px 10px",
          background: "var(--accent)",
          color: "#050510",
          fontWeight: "bold",
          fontSize: "0.8rem",
        }}
      >
        <span>Chat.exe // Gemini RAG</span>
        <button
          onClick={() => setOpen(false)}
          style={{
            border: "1px solid #050510",
            background: "#c0c0c0",
            cursor: "pointer",
            fontWeight: "bold",
          }}
        >
          X
        </button>
      </div>

      <div
        style={{
          padding: "6px 8px",
          display: "flex",
          gap: "4px",
          borderBottom: "1px solid var(--accent)",
          fontSize: "0.72rem",
        }}
      >
        {(["auto", "visual", "ocr"] as const).map((p) => (
          <button
            key={p}
            className="y2k-btn"
            onClick={() => setPipeline(p)}
            style={{
              flex: 1,
              padding: "2px 4px",
              fontSize: "0.7rem",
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
          flex: 1,
          overflowY: "auto",
          padding: "8px",
          display: "flex",
          flexDirection: "column",
          gap: "8px",
          fontSize: "0.78rem",
          minHeight: "200px",
        }}
      >
        {messages.map((m, i) => (
          <div
            key={i}
            style={{
              alignSelf: m.role === "user" ? "flex-end" : "flex-start",
              maxWidth: "90%",
              padding: "6px 8px",
              border: "1px solid var(--accent)",
              background: m.role === "user" ? "rgba(0, 229, 255, 0.12)" : "rgba(255,255,255,0.75)",
            }}
          >
            <div>{m.text}</div>
            {m.pipeline && (
              <div style={{ fontSize: "0.68rem", opacity: 0.75, marginTop: "4px" }}>
                [{m.pipeline}] {m.cited && m.cited.length > 0 ? `cited: p.${m.cited.join(", ")}` : ""}
              </div>
            )}
          </div>
        ))}
        {loading && <div style={{ opacity: 0.75 }}>Thinking via Gemini...</div>}
      </div>

      <div style={{ padding: "4px 8px", display: "flex", gap: "4px", flexWrap: "wrap" }}>
        {QUICK_PROMPTS.map((q, idx) => (
          <button
            key={idx}
            onClick={() => sendMessage(q)}
            style={{
              fontSize: "0.65rem",
              background: "transparent",
              color: "var(--accent)",
              border: "1px dashed var(--accent)",
              cursor: "pointer",
              padding: "2px 5px",
            }}
          >
            Q{idx + 1}
          </button>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage();
        }}
        style={{ display: "flex", gap: "4px", padding: "8px", borderTop: "1px solid var(--accent)" }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about PDFs or results..."
          style={{
            flex: 1,
            background: "rgba(255,255,255,0.75)",
            color: "var(--text)",
            border: "1px solid var(--accent)",
            padding: "5px 8px",
            fontFamily: "inherit",
            fontSize: "0.78rem",
          }}
        />
        <button className="y2k-btn" type="submit" disabled={loading} style={{ padding: "5px 10px" }}>
          SEND
        </button>
      </form>
    </div>
  );
}
