import { ReactNode, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { playBeep, playDragSound } from "../utils/synth";

interface OSWindowProps {
  title: string;
  children: ReactNode;
}

const TABS = [
  { path: "/", label: "HOME.EXE" },
  { path: "/benchmark", label: "BENCHMARK.DAT" },
  { path: "/dashboard", label: "METRICS.SYS" },
  { path: "/methodology", label: "ARCH.DOC" },
  { path: "/chat", label: "GEMINI_QA.EXE" },
];

export function OSWindow({ title, children }: OSWindowProps) {
  const [minimized, setMinimized] = useState(false);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const location = useLocation();
  const navigate = useNavigate();

  const startDrag = (e: React.MouseEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).tagName === "BUTTON") return;
    playDragSound();
    const startX = e.clientX - offset.x;
    const startY = e.clientY - offset.y;

    const onMove = (ev: MouseEvent) => {
      setOffset({ x: ev.clientX - startX, y: ev.clientY - startY });
    };
    const onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
  };

  return (
    <div
      className="y2k-bevel"
      style={{
        width: "100%",
        maxWidth: "1120px",
        margin: "20px auto",
        transform: `translate(${offset.x}px, ${offset.y}px)`,
        position: "relative",
        zIndex: 10,
      }}
    >
      {/* Window Chrome Bar */}
      <div
        onMouseDown={startDrag}
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "6px 10px",
          background: "var(--accent)",
          color: "#050510",
          fontWeight: "bold",
          cursor: "grab",
          userSelect: "none",
        }}
      >
        <span style={{ fontSize: "0.85rem" }}>{title}</span>
        <div style={{ display: "flex", gap: "6px" }}>
          <button
            onClick={() => {
              playBeep(620, 0.04);
              setMinimized((m) => !m);
            }}
            style={{
              width: "20px",
              height: "20px",
              border: "1px solid #050510",
              background: "#c0c0c0",
              fontWeight: "bold",
              cursor: "pointer",
              lineHeight: "16px",
            }}
            title="Minimize"
          >
            _
          </button>
          <button
            onClick={() => {
              playBeep(720, 0.04);
              setOffset({ x: 0, y: 0 });
            }}
            style={{
              width: "20px",
              height: "20px",
              border: "1px solid #050510",
              background: "#c0c0c0",
              fontWeight: "bold",
              cursor: "pointer",
              lineHeight: "16px",
            }}
            title="Reset Position"
          >
            □
          </button>
        </div>
      </div>

      {/* Tabbed Header Strip */}
      <nav
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: "4px",
          padding: "6px 10px",
          borderBottom: "2px solid var(--accent)",
          background: "rgba(255,255,255,0.75)",
        }}
      >
        {TABS.map((tab) => {
          const active = location.pathname === tab.path;
          return (
            <button
              key={tab.path}
              className="y2k-btn"
              onClick={() => {
                playBeep(880, 0.04);
                navigate(tab.path);
              }}
              style={{
                padding: "4px 10px",
                fontSize: "0.78rem",
                background: active ? "var(--accent)" : "rgba(255,255,255,0.75)",
                color: active ? "#050510" : "var(--accent)",
              }}
            >
              {tab.label}
            </button>
          );
        })}
      </nav>

      {/* Window Body */}
      {!minimized && (
        <div className="route-transition" style={{ padding: "18px" }}>
          {children}
        </div>
      )}
    </div>
  );
}
