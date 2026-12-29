"use client";

import { useEffect, useState } from "react";
import { STARTER_CODE } from "@/lib/languages";
import type { Language } from "@/lib/types";

const read = (key: string): string | null => {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
};

const write = (key: string, value: string): void => {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // Trình duyệt chặn lưu trữ: bài đang gõ vẫn còn trên màn hình.
  }
};

const SAVE_DELAY_MS = 400;

/** Bài đang viết dở, tự lưu trên máy theo từng người, từng bài tập và từng ngôn ngữ. */
export function useDraft(userId: string, problemId: string) {
  const base = `codementor.draft.${userId}.${problemId}`;
  const [language, setLanguage] = useState<Language>(() => (read(`${base}.language`) as Language | null) ?? "python");
  const [drafts, setDrafts] = useState<Partial<Record<Language, string>>>({});
  const code = drafts[language] ?? read(`${base}.${language}`) ?? STARTER_CODE[language];

  useEffect(() => {
    const timer = setTimeout(() => {
      write(`${base}.language`, language);
      if (drafts[language] !== undefined) write(`${base}.${language}`, drafts[language]);
    }, SAVE_DELAY_MS);
    return () => clearTimeout(timer);
  }, [base, language, drafts]);

  return {
    language,
    setLanguage,
    code,
    setCode: (value: string) => setDrafts((current) => ({ ...current, [language]: value })),
    /** Thay cả ngôn ngữ lẫn mã nguồn, dùng khi mở lại một bài đã nộp. */
    load: (nextLanguage: Language, source: string) => {
      setLanguage(nextLanguage);
      setDrafts((current) => ({ ...current, [nextLanguage]: source }));
    },
  };
}
