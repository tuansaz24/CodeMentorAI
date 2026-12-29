"use client";

import Editor, { loader, type Monaco, type OnMount } from "@monaco-editor/react";
import type { editor } from "monaco-editor";
import { useEffect, useEffectEvent, useState } from "react";
import type { Language } from "@/lib/types";

// Dùng bản Monaco chép sẵn trong public/monaco (scripts/copy-monaco.mjs), không tải từ CDN.
loader.config({ paths: { vs: "/monaco/vs" } });

const THEME = "giay-trang";

function defineTheme(monaco: Monaco) {
  monaco.editor.defineTheme(THEME, {
    base: "vs",
    inherit: true,
    rules: [
      { token: "", foreground: "211a36" },
      { token: "keyword", foreground: "5836b0", fontStyle: "bold" },
      { token: "string", foreground: "0b5c7a" },
      { token: "number", foreground: "8a4300" },
      { token: "comment", foreground: "6a6384", fontStyle: "italic" },
    ],
    colors: {
      "editor.background": "#ffffff",
      "editor.foreground": "#211a36",
      "editorLineNumber.foreground": "#8d86ad",
      "editorLineNumber.activeForeground": "#45288f",
      "editor.lineHighlightBackground": "#f4f1fd",
      "editor.lineHighlightBorder": "#00000000",
      "editor.selectionBackground": "#cfc2f4",
      "editorCursor.foreground": "#5836b0",
      "editorIndentGuide.background1": "#e6dffa",
      "editorBracketHighlight.foreground1": "#5b5474",
      "editorBracketHighlight.foreground2": "#0b5c7a",
      "editorBracketHighlight.foreground3": "#8a4300",
    },
  });
}

const OPTIONS: editor.IStandaloneEditorConstructionOptions = {
  fontFamily: '"JetBrains Mono", Consolas, monospace',
  fontLigatures: false,
  fontSize: 14,
  lineHeight: 22,
  minimap: { enabled: false },
  scrollBeyondLastLine: false,
  automaticLayout: true,
  fixedOverflowWidgets: true,
  tabSize: 4,
  padding: { top: 12, bottom: 12 },
  overviewRulerLanes: 0,
  stickyScroll: { enabled: false },
  // Để con lăn chuột cuộn tiếp trang khi đã tới cuối khung soạn thảo.
  scrollbar: { alwaysConsumeMouseWheel: false },
};

export interface CodeEditorProps {
  /** Tên khung soạn thảo cho trình đọc màn hình. */
  label: string;
  language: Language;
  value: string;
  /** Bỏ trống thì khung chỉ để đọc. */
  onChange?: (value: string) => void;
  height: string;
  /** Các dòng tô bằng bút đỏ, đánh số từ 1. */
  markedLines?: number[];
  /** Cuộn tới dòng này. `key` đổi thì cuộn lại, kể cả khi vẫn là dòng cũ. */
  reveal?: { line: number; key: number };
  onLineClick?: (line: number) => void;
}

export default function MonacoCode({ label, language, value, onChange, height, markedLines, reveal, onLineClick }: CodeEditorProps) {
  const [instance, setInstance] = useState<editor.IStandaloneCodeEditor | null>(null);
  const readOnly = !onChange;
  const lineClicked = useEffectEvent((line: number) => onLineClick?.(line));

  const onMount: OnMount = (mounted, monaco) => {
    setInstance(mounted);
    // Monaco đo bề rộng chữ lúc khởi tạo; đo lại khi phông JetBrains Mono tải xong để con trỏ không bị lệch.
    void document.fonts.ready.then(() => monaco.editor.remeasureFonts());
  };

  useEffect(() => {
    if (!instance) return;
    const listener = instance.onMouseDown(({ target }) => target.position && lineClicked(target.position.lineNumber));
    return () => listener.dispose();
  }, [instance]);

  useEffect(() => {
    if (!instance || !markedLines?.length) return;
    const marks = instance.createDecorationsCollection(
      markedLines.map((line) => ({
        range: { startLineNumber: line, endLineNumber: line, startColumn: 1, endColumn: 1 },
        options: { isWholeLine: true, className: "code-mark", linesDecorationsClassName: "code-mark-bar" },
      })),
    );
    return () => marks.clear();
  }, [instance, markedLines, value]);

  useEffect(() => {
    if (instance && reveal) instance.revealLineInCenter(reveal.line);
  }, [instance, reveal]);

  return (
    <Editor
      height={height}
      language={language}
      value={value}
      theme={THEME}
      beforeMount={defineTheme}
      onMount={onMount}
      onChange={(next) => onChange?.(next ?? "")}
      loading={<span className="text-ink-soft">Đang mở khung soạn thảo…</span>}
      options={{ ...OPTIONS, ariaLabel: label, readOnly, domReadOnly: readOnly, renderLineHighlight: readOnly ? "none" : "line" }}
    />
  );
}
