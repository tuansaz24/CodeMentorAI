"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { toApiError, type ApiError } from "@/lib/api/errors";
import type { SubmissionResult } from "@/lib/types";

const FIRST_DELAY_MS = 700;
const MAX_DELAY_MS = 3000;
/** Quá mốc này thì ngừng tự hỏi và để người dùng chủ động kiểm tra lại. */
const GIVE_UP_AFTER_MS = 90_000;

interface State {
  id: string;
  round: number;
  result?: SubmissionResult;
  error?: ApiError;
  gaveUp?: boolean;
}

/** Theo dõi một bài nộp: hỏi lại máy chủ, giãn dần khoảng cách, tới khi có kết quả. */
export function useSubmission(id: string) {
  const [round, setRound] = useState(0);
  const [state, setState] = useState<State>({ id, round });

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | undefined;
    let active = true;
    const startedAt = Date.now();

    async function check(delay: number) {
      try {
        const result = await api.getSubmission(id);
        if (!active) return;
        const waiting = result.status === "PENDING";
        const gaveUp = waiting && Date.now() - startedAt > GIVE_UP_AFTER_MS;
        setState({ id, round, result, gaveUp });
        if (waiting && !gaveUp) timer = setTimeout(() => void check(Math.min(delay * 1.3, MAX_DELAY_MS)), delay);
      } catch (caught) {
        if (active) setState({ id, round, error: toApiError(caught) });
      }
    }

    void check(FIRST_DELAY_MS);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [id, round]);

  const current = state.id === id ? state : undefined;
  return {
    result: current?.result,
    error: current?.error,
    gaveUp: current?.gaveUp ?? false,
    checkAgain: () => setRound((value) => value + 1),
  };
}
