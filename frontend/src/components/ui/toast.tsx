"use client";

import { CircleAlert, CircleCheck } from "lucide-react";
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

interface Toast {
  id: number;
  tone: "success" | "error";
  text: string;
}

type Notify = (text: string, tone?: Toast["tone"]) => void;

const ToastContext = createContext<Notify | null>(null);
const LIFETIME_MS = 5000;
let nextId = 1;

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const notify = useCallback<Notify>((text, tone = "success") => {
    const id = nextId++;
    setToasts((list) => [...list.slice(-2), { id, tone, text }]);
    setTimeout(() => setToasts((list) => list.filter((toast) => toast.id !== id)), LIFETIME_MS);
  }, []);
  const value = useMemo(() => notify, [notify]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div aria-live="polite" className="pointer-events-none fixed inset-x-4 bottom-4 z-50 flex flex-col items-center gap-2">
        {toasts.map(({ id, tone, text }) => (
          <p key={id} className="flex max-w-lg items-start gap-2.5 rounded-control border border-ink bg-ink px-4 py-2.5 text-white">
            {tone === "success" ? (
              <CircleCheck aria-hidden className="mt-0.5 size-5 shrink-0" />
            ) : (
              <CircleAlert aria-hidden className="mt-0.5 size-5 shrink-0" />
            )}
            {text}
          </p>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): Notify {
  const notify = useContext(ToastContext);
  if (!notify) throw new Error("useToast phải nằm trong <ToastProvider>.");
  return notify;
}
