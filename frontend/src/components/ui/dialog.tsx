"use client";

import { X } from "lucide-react";
import { useId, useLayoutEffect, useRef, type ReactNode } from "react";
import { Button, IconButton } from "./button";

interface DialogProps {
  title: string;
  onClose: () => void;
  children: ReactNode;
  size?: keyof typeof SIZES;
}

const SIZES = { md: "max-w-xl", lg: "max-w-3xl", full: "max-w-[92rem]" };

/** Hộp thoại dùng thẻ <dialog> của trình duyệt: có sẵn bẫy focus, phím Esc và lớp nền. Dựng lên là mở. */
export function Dialog({ title, onClose, children, size = "md" }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  // Layout effect để close() chạy khi thẻ còn trên trang: nhờ vậy trình duyệt trả focus về nút đã mở hộp thoại.
  useLayoutEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);

  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      className={`w-[calc(100vw-2rem)] rounded-control border border-rule-strong bg-paper p-0 text-ink backdrop:bg-ink/45 ${SIZES[size]}`}
    >
      <div className="flex items-start justify-between gap-4 border-b border-rule py-4 pr-3 pl-6">
        <h2 id={titleId} className="pt-1 text-lg font-semibold">
          {title}
        </h2>
        <IconButton label="Đóng" onClick={onClose}>
          <X aria-hidden className="size-5" />
        </IconButton>
      </div>
      <div className="px-6 py-5">{children}</div>
    </dialog>
  );
}

interface ConfirmDialogProps {
  title: string;
  children: ReactNode;
  confirmLabel: string;
  busy?: boolean;
  onConfirm: () => void;
  onClose: () => void;
}

export function ConfirmDialog({ title, children, confirmLabel, busy, onConfirm, onClose }: ConfirmDialogProps) {
  return (
    <Dialog title={title} onClose={onClose}>
      <div className="space-y-5">
        <div className="space-y-3">{children}</div>
        <div className="flex flex-wrap justify-end gap-3">
          <Button onClick={onClose}>Giữ lại</Button>
          <Button variant="danger" busy={busy} onClick={onConfirm}>
            {confirmLabel}
          </Button>
        </div>
      </div>
    </Dialog>
  );
}
