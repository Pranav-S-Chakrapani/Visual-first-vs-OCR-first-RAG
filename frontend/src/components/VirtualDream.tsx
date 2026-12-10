import { useEffect, useRef, useState } from "react";
import { playBeep, setSfxEnabled } from "../utils/synth";

export function VirtualDream() {
  const [playing, setPlaying] = useState(false);
  const [sfx, setSfx] = useState(true);
  const [bars, setBars] = useState<number[]>(Array(12).fill(20));
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    if (playing) {
      timerRef.current = window.setInterval(() => {
        setBars(Array.from({ length: 12 }, () => 15 + Math.floor(Math.random() * 80)));
      }, 140);
    } else {
      if (timerRef.current) clearInterval(timerRef.current);
      setBars(Array(12).fill(12));
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [playing]);

  const togglePlay = () => {
    playBeep(playing ? 440 : 660, 0.06);
    setPlaying((p) => !p);
  };

  const toggleSfx = () => {
    const next = !sfx;
    setSfx(next);
    setSfxEnabled(next);
    if (next) playBeep(980, 0.05);
  };

  return (
    <div
      className="y2k-bevel"
      style={{
        position: "fixed",
        bottom: "16px",
        left: "16px",
        zIndex: 60,
        width: "240px",
        padding: "8px 10px",
        fontSize: "0.75rem",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: "6px",
          color: "var(--accent)",
          fontWeight: "bold",
        }}
      >
        <span>♪ Virtual.dream</span>
        <span>128kbps</span>
      </div>

      {/* 12-Bar Equalizer */}
      <div
        style={{
          display: "flex",
          alignItems: "flex-end",
          gap: "3px",
          height: "32px",
          padding: "4px",
          background: "rgba(255,255,255,0.75)",
          border: "1px solid var(--accent)",
          marginBottom: "6px",
        }}
      >
        {bars.map((h, i) => (
          <div
            key={i}
            style={{
              flex: 1,
              height: `${h}%`,
              background: "var(--accent)",
              transition: "height 0.1s ease",
            }}
          />
        ))}
      </div>

      <div style={{ display: "flex", gap: "6px" }}>
        <button className="y2k-btn" style={{ flex: 1, padding: "3px" }} onClick={togglePlay}>
          {playing ? "PAUSE" : "PLAY"}
        </button>
        <button className="y2k-btn" style={{ flex: 1, padding: "3px" }} onClick={toggleSfx}>
          SFX: {sfx ? "ON" : "OFF"}
        </button>
      </div>
    </div>
  );
}
