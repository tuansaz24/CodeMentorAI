import { CircleAlert, CircleCheck, Hourglass, Info } from "lucide-react";
import type { ReactNode } from "react";
import type { ApiError } from "@/lib/api/errors";
import { Button } from "./button";

type Tone = "info" | "wait" | "error" | "success";

const TONES: Record<Tone, { box: string; icon: typeof Info }> = {
  info: { box: "border-violet-200 bg-violet-50 [&_svg]:text-violet-700", icon: Info },
  wait: { box: "border-wait/35 bg-wait-soft [&_svg]:text-wait", icon: Hourglass },
  error: { box: "border-pen/35 bg-pen-soft [&_svg]:text-pen", icon: CircleAlert },
  success: { box: "border-pass/35 bg-pass-soft [&_svg]:text-pass", icon: CircleCheck },
};

export function Notice({ tone = "info", title, children, action }: { tone?: Tone; title?: string; children?: ReactNode; action?: ReactNode }) {
  const { box, icon: Icon } = TONES[tone];
  return (
    <div role={tone === "error" ? "alert" : "status"} className={`flex items-start gap-3 rounded-sheet border px-4 py-3 ${box}`}>
      <Icon aria-hidden className="mt-0.5 size-5 shrink-0" />
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold">{title}</p>}
        {children && <div className="max-w-prose">{children}</div>}
      </div>
      {action}
    </div>
  );
}

/** Báo lỗi API. Endpoint chưa cài đặt (501) là chuyện chờ nhánh khác, không phải hỏng, nên hiện khác hẳn lỗi. */
export function ApiErrorNotice({ error, onRetry }: { error: ApiError; onRetry?: () => void }) {
  if (error.kind === "pending") {
    return (
      <Notice tone="wait" title="Phần này chưa có trên máy chủ">
        {error.message}
      </Notice>
    );
  }
  return (
    <Notice
      tone={error.kind === "busy" ? "wait" : "error"}
      action={
        onRetry && error.kind !== "forbidden" ? (
          <Button size="sm" onClick={onRetry}>
            Thử lại
          </Button>
        ) : undefined
      }
    >
      {withLinks(error.message)}
    </Notice>
  );
}

/** Lời báo của máy chủ có khi kèm đường dẫn cần mở, như trang xác minh dự án của Google. */
function withLinks(message: string) {
  return message.split(/(https:\/\/\S*[^\s.,;:)])/).map((part, i) =>
    i % 2 ? (
      <a key={i} href={part} target="_blank" rel="noreferrer" className="break-all text-violet-700 underline">
        {part}
      </a>
    ) : (
      part
    ),
  );
}
