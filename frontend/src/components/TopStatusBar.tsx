import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { THEMES, ThemeId } from "../types";
import { playBeep } from "../utils/synth";

interface TopStatusBarProps {
  themeId: ThemeId;
  onThemeChange: (id: ThemeId) => void;
  crtEnabled: boolean;
  onToggleCrt: () => void;
}

export function TopStatusBar({
  themeId,
  onThemeChange,
  crtEnabled,
  onToggleCrt,
}: TopStatusBarProps) {
  const location = useLocation();
  const [uptime, setUptime] = useState(0);

  useEffect(() => {
    const t = setInterval(() => setUptime((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, []);

  const fmt = (s: number) => {
    const m = Math.floor(s / 60).toString().padStart(2, "0");
    const sec = (s % 60).toString().padStart(2, "0");
    return `00:${m}:${sec}`;
  };

  const routeSlug = location.pathname === "/" ? "home" : location.pathname.slice(1);

  return (
    <header
      className="y2k-bevel"
      style={{
        position: "sticky",
        top: 0,
        zIndex: 50,
        display: "flex",
        flexWrap: "wrap",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "10px",
        padding: "8px 14px",
        borderTop: "none",
        borderLeft: "none",
        borderRight: "none",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
        <span style={{ fontWeight: "bold", fontSize: "1rem", color: "var(--accent)" }}>
          [VIS-RAG//OS v2.0]
        </span>
        <span
          style={{
            fontSize: "0.78rem",
            padding: "2px 8px",
            border: "1px solid var(--accent)",
            background: "rgba(255,255,255,0.75)",
          }}
        >
          y2k://projects/visual-rag/{routeSlug}
        </span>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
        <span style={{ fontSize: "0.8rem", opacity: 0.85 }}>UPTIME {fmt(uptime)}</span>
        <button
          className="y2k-btn"
          style={{ padding: "3px 8px", fontSize: "0.75rem" }}
          onClick={() => {
            playBeep(760, 0.04);
            onToggleCrt();
          }}
        >
          CRT: {crtEnabled ? "ON" : "OFF"}
        </button>
        <select
          aria-label="Theme Selector"
          value={themeId}
          onChange={(e) => {
            playBeep(920, 0.05);
            onThemeChange(e.target.value as ThemeId);
          }}
          style={{
            background: "var(--bg)",
            color: "var(--accent)",
            border: "2px solid var(--accent)",
            padding: "3px 6px",
            fontFamily: "inherit",
            fontSize: "0.75rem",
            fontWeight: "bold",
          }}
        >
          {Object.values(THEMES).map((t) => (
            <option key={t.id} value={t.id}>
              {t.name}
            </option>
          ))}
        </select>
      </div>
    </header>
  );
}
