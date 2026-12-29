import path from "node:path";
import type { NextConfig } from "next";

const config: NextConfig = {
  // Kho có nhiều thành phần (backend, analysis_engine, sandbox); chỉ rõ gốc để Next không đi dò thư mục cha.
  turbopack: { root: path.resolve(import.meta.dirname) },
  // Không để `next dev` tự sinh AGENTS.md trong kho của nhóm.
  agentRules: false,
  experimental: { agentUpgrade: false },
  devIndicators: { position: "bottom-right" },
};

export default config;
