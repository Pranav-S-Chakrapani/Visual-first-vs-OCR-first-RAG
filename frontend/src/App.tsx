import { useEffect, useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { ChatExe } from "./components/ChatExe";
import { OSWindow } from "./components/OSWindow";
import { ThreeBackground } from "./components/ThreeBackground";
import { TopStatusBar } from "./components/TopStatusBar";
import { BenchmarkPage } from "./pages/BenchmarkPage";
import { ChatPage } from "./pages/ChatPage";
import { DashboardPage } from "./pages/DashboardPage";
import { LandingPage } from "./pages/LandingPage";
import { MethodologyPage } from "./pages/MethodologyPage";
import { THEMES, ThemeId } from "./types";

export default function App() {
  const [themeId, setThemeId] = useState<ThemeId>("cyan");
  const [crtEnabled, setCrtEnabled] = useState(false);
  const theme = THEMES[themeId];

  useEffect(() => {
    const root = document.documentElement;
    root.style.setProperty("--accent", theme.accent);
    root.style.setProperty("--bg", theme.bg);
    root.style.setProperty("--panel", theme.panel);
    root.style.setProperty("--text", theme.text);
  }, [theme]);

  return (
    <BrowserRouter>
      <div className={crtEnabled ? "crt-scanlines" : ""} style={{ minHeight: "100vh", position: "relative" }}>
        <ThreeBackground gridHex={theme.gridHex} bgHex={theme.bg} />
        <TopStatusBar
          themeId={themeId}
          onThemeChange={setThemeId}
          crtEnabled={crtEnabled}
          onToggleCrt={() => setCrtEnabled((c) => !c)}
        />
        <main style={{ padding: "12px 16px 90px 16px", position: "relative", zIndex: 10 }}>
          <OSWindow title="C:\VISRAG\BENCHMARK.EXE">
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/benchmark" element={<BenchmarkPage />} />
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/methodology" element={<MethodologyPage />} />
              <Route path="/chat" element={<ChatPage />} />
            </Routes>
          </OSWindow>
        </main>
        <ChatExe />
      </div>
    </BrowserRouter>
  );
}
