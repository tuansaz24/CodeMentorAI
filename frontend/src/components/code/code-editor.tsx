"use client";

import dynamic from "next/dynamic";
import type { CodeEditorProps } from "./monaco";

/** Khung mã nguồn. Monaco chỉ chạy trong trình duyệt và khá nặng nên tách riêng, tải khi cần. */
export const CodeEditor = dynamic<CodeEditorProps>(() => import("./monaco"), {
  ssr: false,
  loading: () => <p className="px-4 py-3 text-ink-soft">Đang mở khung soạn thảo…</p>,
});
