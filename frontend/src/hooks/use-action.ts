"use client";

import { useState } from "react";
import { toApiError, type ApiError } from "@/lib/api/errors";

/** Chạy một thao tác ghi (lưu, xóa, nộp bài): khóa nút khi đang chạy và giữ lại lỗi để hiện cạnh chỗ bấm. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  async function run<T>(action: () => Promise<T>): Promise<{ ok: true; value: T } | { ok: false; error: ApiError }> {
    setBusy(true);
    setError(null);
    try {
      return { ok: true, value: await action() };
    } catch (caught) {
      const failure = toApiError(caught);
      setError(failure);
      return { ok: false, error: failure };
    } finally {
      setBusy(false);
    }
  }

  return { busy, error, run, clearError: () => setError(null) };
}
