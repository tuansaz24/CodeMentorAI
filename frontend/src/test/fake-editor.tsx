import type { CodeEditorProps } from "@/components/code/monaco";

/** Thay Monaco (không chạy được trong jsdom) bằng ô nhập thường, giữ nguyên các thuộc tính cần kiểm. */
export function CodeEditor({ label, language, value, onChange, markedLines }: CodeEditorProps) {
  return (
    <textarea
      aria-label={label}
      data-language={language}
      data-marked={markedLines?.join(",")}
      value={value}
      readOnly={!onChange}
      onChange={(event) => onChange?.(event.target.value)}
    />
  );
}
