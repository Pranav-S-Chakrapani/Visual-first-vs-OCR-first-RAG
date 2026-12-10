export type ThemeId = "cyan" | "pink" | "violet" | "win95";

export interface ThemeConfig {
  id: ThemeId;
  name: string;
  accent: string;
  bg: string;
  panel: string;
  text: string;
  gridHex: number;
}

export const THEMES: Record<ThemeId, ThemeConfig> = {
  cyan: {
    id: "cyan",
    name: "Sarvam Light (Cyan)",
    accent: "#0284c7",
    bg: "#f8fafc",
    panel: "rgba(255, 255, 255, 0.88)",
    text: "#0f172a",
    gridHex: 0x0284c7,
  },
  pink: {
    id: "pink",
    name: "Rose Quartz Light",
    accent: "#db2777",
    bg: "#fff1f2",
    panel: "rgba(255, 255, 255, 0.88)",
    text: "#1e1b4b",
    gridHex: 0xdb2777,
  },
  violet: {
    id: "violet",
    name: "Iris Mesh Light",
    accent: "#7c3aed",
    bg: "#f5f3ff",
    panel: "rgba(255, 255, 255, 0.88)",
    text: "#1e1b4b",
    gridHex: 0x7c3aed,
  },
  win95: {
    id: "win95",
    name: "Classic Slate Light",
    accent: "#334155",
    bg: "#f1f5f9",
    panel: "rgba(255, 255, 255, 0.92)",
    text: "#0f172a",
    gridHex: 0x475569,
  },
};

export interface RetrievedPage {
  doc_id: string;
  page_number: number;
  score: number;
}

export interface PipelineOutput {
  retrieved: RetrievedPage[];
  answer: string;
  cited_pages: number[];
}

export interface QuestionItem {
  id: string;
  query: string;
  type: "table" | "chart" | "prose";
  gold_doc: string;
  gold_page: number;
  ocr: PipelineOutput;
  visual: PipelineOutput;
  grades?: {
    ocr_grade?: string;
    visual_grade?: string;
    notes?: string;
  };
}

export interface MetricRow {
  pipeline: "ocr" | "visual";
  type: "table" | "chart" | "prose" | "overall";
  n: number;
  hit1: number;
  hit5: number;
  cite_acc: number;
  human_acc: number | null;
  unsupported: number;
}
