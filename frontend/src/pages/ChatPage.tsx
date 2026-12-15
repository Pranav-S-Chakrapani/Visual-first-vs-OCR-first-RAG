import { useEffect, useState } from "react";
import { playBeep, playErrorChime } from "../utils/synth";

const API_BASE = "http://127.0.0.1:8000";

interface CompareResult {
  doc_id: string;
  pipeline: string;
  answer: string;
  citation: number[];
  is_supported: boolean;
}

interface TerminalEntry {
  role: "user" | "bot";
  text?: string;
  pipeline?: string;
  cited?: number[];
  compareResults?: CompareResult[];
}

export function ChatPage() {
  const [pipeline, setPipeline] = useState<"auto" | "visual" | "ocr">("auto");
  const [compareMode, setCompareMode] = useState(false);
  const [availableDocs, setAvailableDocs] = useState<string[]>(["apple_10k", "un_report"]);
  const [selectedDocs, setSelectedDocs] = useState<string[]>(["apple_10k", "un_report"]);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [entries, setEntries] = useState<TerminalEntry[]>([
    {
      role: "bot",
      text: "GEMINI_QA.EXE ready. Ask any question about apple_10k.pdf, un_report.pdf, or upload a new PDF to compare.",
    },
  ]);

  useEffect(() => {
    fetch(`${API_BASE}/api/docs`)
      .then((r) => (r.ok ? r.json() : ["apple_10k", "un_report"]))
      .then((docs: string[]) => setAvailableDocs(docs))
      .catch(() => {});
  }, []);

  const toggleDoc = (docId: string) => {
    setSelectedDocs((prev) =>
      prev.includes(docId) ? prev.filter((d) => d !== docId) : [...prev, docId]
    );
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setUploadError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API_BASE}/api/upload`, { method: "POST", body: form });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.error || data.detail || `Upload failed: HTTP ${res.status}`);
      }
      const newId = data.doc_id as string;
      setAvailableDocs((prev) => (prev.includes(newId) ? prev : [...prev, newId]));
      setSelectedDocs((prev) => (prev.includes(newId) ? prev : [...prev, newId]));
      playBeep(1040, 0.05);
    } catch (err) {
      playErrorChime();
      setUploadError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const send = async (q?: string) => {
    const query = (q ?? input).trim();
    if (!query || loading) return;
    playBeep(880, 0.04);
    setEntries((e) => [...e, { role: "user", text: query }]);
    if (!q) setInput("");
    setLoading(true);
    try {
      if (compareMode) {
        const res = await fetch(`${API_BASE}/api/compare`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            query,
            doc_ids: selectedDocs.length > 0 ? selectedDocs : availableDocs,
            pipeline: pipeline === "auto" ? "both" : pipeline,
            k: 3,
          }),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data: CompareResult[] = await res.json();
        playBeep(1040, 0.05);
        setEntries((e) => [...e, { role: "bot", compareResults: data }]);
      } else {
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
      }
    } catch (err) {
      playErrorChime();
      setEntries((e) => [
        ...e,
        {
          role: "bot",
          text: `Error: ${err instanceof Error ? err.message : "Backend offline"}. Run: python -m uvicorn app.main:app --reload --port 8000`,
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

        <button
          className="y2k-btn"
          onClick={() => setCompareMode((c) => !c)}
          style={{
            marginLeft: "auto",
            padding: "4px 10px",
            fontSize: "0.75rem",
            background: compareMode ? "var(--accent)" : "transparent",
            color: compareMode ? "#050510" : "var(--accent)",
          }}
        >
          COMPARE: {compareMode ? "ON" : "OFF"}
        </button>
      </div>

      {/* Document Picker & PDF Upload */}
      <div
        style={{
          display: "flex",
          gap: "8px",
          alignItems: "center",
          flexWrap: "wrap",
          fontSize: "0.75rem",
          padding: "6px 10px",
          border: "1px dashed var(--accent)",
          background: "rgba(255,255,255,0.75)",
        }}
      >
        <span style={{ fontWeight: "bold", color: "var(--accent)" }}>DOCS:</span>
        {availableDocs.map((docId) => {
          const active = selectedDocs.includes(docId);
          return (
            <button
              key={docId}
              className="y2k-btn"
              onClick={() => toggleDoc(docId)}
              style={{
                padding: "2px 8px",
                fontSize: "0.72rem",
                background: active ? "var(--accent)" : "transparent",
                color: active ? "#ffffff" : "var(--accent)",
              }}
            >
              {active ? "✓ " : ""}{docId}
            </button>
          );
        })}
        <label
          className="y2k-btn"
          style={{
            marginLeft: "auto",
            padding: "2px 8px",
            fontSize: "0.72rem",
            cursor: uploading ? "not-allowed" : "pointer",
            opacity: uploading ? 0.65 : 1,
          }}
        >
          {uploading ? "Indexing..." : "+ UPLOAD PDF"}
          <input
            type="file"
            accept=".pdf"
            onChange={handleUpload}
            disabled={uploading}
            style={{ display: "none" }}
          />
        </label>
      </div>
      {uploadError && (
        <div style={{ fontSize: "0.75rem", color: "#dc2626", fontWeight: "bold" }}>
          Upload error: {uploadError}
        </div>
      )}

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
        {entries.map((m, i) =>
          m.compareResults ? (
            <div
              key={i}
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                gap: "8px",
                width: "100%",
              }}
            >
              {m.compareResults.map((cr, j) => (
                <div
                  key={j}
                  style={{
                    padding: "8px 10px",
                    border: "1px solid var(--accent)",
                    background: "rgba(255,255,255,0.85)",
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      fontSize: "0.72rem",
                      fontWeight: "bold",
                      marginBottom: "4px",
                      color: "var(--accent)",
                    }}
                  >
                    <span>
                      {cr.doc_id} ({cr.pipeline})
                    </span>
                    <span
                      style={{
                        padding: "1px 5px",
                        border: "1px solid currentColor",
                        color: cr.is_supported ? "#16a34a" : "#dc2626",
                        fontSize: "0.65rem",
                      }}
                    >
                      {cr.is_supported ? "SUPPORTED" : "UNSUPPORTED"}
                    </span>
                  </div>
                  <div style={{ fontSize: "0.8rem" }}>{cr.answer}</div>
                  <div style={{ fontSize: "0.68rem", opacity: 0.75, marginTop: "4px" }}>
                    cited_pages={JSON.stringify(cr.citation)}
                  </div>
                </div>
              ))}
            </div>
          ) : (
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
                  pipeline={m.pipeline}{" "}
                  {m.cited && m.cited.length > 0 ? `| cited_pages=${JSON.stringify(m.cited)}` : ""}
                </div>
              )}
            </div>
          )
        )}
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
          placeholder="Ask a question about apple_10k.pdf, un_report.pdf, or uploaded PDFs..."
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
