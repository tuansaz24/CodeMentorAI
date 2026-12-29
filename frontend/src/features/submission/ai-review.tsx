"use client";

import { Sparkles } from "lucide-react";
import { useState } from "react";
import { PenNote } from "@/components/pen";
import { Button } from "@/components/ui/button";
import { ApiErrorNotice } from "@/components/ui/notice";
import { useAction } from "@/hooks/use-action";
import { api } from "@/lib/api";
import type { AiFeedback } from "@/lib/types";

/** Nhận xét của trợ lý AI. Chỉ gọi mô hình khi người xem bấm, vì mỗi lần gọi tốn một lượt trong ngày. */
export function AiReview({ submissionId, initial }: { submissionId: string; initial: AiFeedback | null }) {
  const [feedback, setFeedback] = useState(initial);
  const { busy, error, run } = useAction();

  async function ask() {
    const result = await run(() => api.getAiFeedback(submissionId));
    if (result.ok) setFeedback(result.value);
  }

  if (feedback) return <Feedback feedback={feedback} />;
  if (error) return <ApiErrorNotice error={error} onRetry={() => void ask()} />;
  return (
    <section
      aria-label="Trợ lý AI"
      className="flex flex-wrap items-center justify-between gap-x-8 gap-y-3 rounded-sheet border border-rule bg-paper px-6 py-4"
    >
      <p role="status" className="min-w-0 flex-1 basis-72">
        {busy
          ? "AI đang đọc đề, bài làm và kết quả chấm. Thường mất vài giây."
          : "AI có thể ước lượng độ phức tạp, chỉ ra chỗ nên xem lại và đặt câu hỏi gợi mở. AI không đưa lời giải."}
      </p>
      <Button busy={busy} icon={<Sparkles aria-hidden className="size-4" />} onClick={() => void ask()}>
        Xem nhận xét AI
      </Button>
    </section>
  );
}

function Feedback({ feedback }: { feedback: AiFeedback }) {
  return (
    <section aria-label="Nhận xét của AI" className="rounded-sheet border border-rule bg-paper px-6 py-5">
      <h3 className="text-lg font-semibold">Nhận xét của AI</h3>
      <dl className="mt-3 flex flex-wrap gap-x-10 gap-y-3">
        <BigO term="Thời gian chạy" value={feedback.time_complexity} />
        <BigO term="Bộ nhớ dùng thêm" value={feedback.space_complexity} />
      </dl>
      {feedback.logic_flaws.length > 0 && (
        <>
          <h4 className="mt-5 font-semibold">Chỗ nên xem lại</h4>
          <ul className="mt-1.5 max-w-prose list-disc space-y-1.5 pl-5 marker:text-pen">
            {feedback.logic_flaws.map((flaw) => (
              <li key={flaw}>{flaw}</li>
            ))}
          </ul>
        </>
      )}
      <PenNote className="mt-5 max-w-2xl">{feedback.optimization_hint}</PenNote>
      <p className="mt-5 border-t border-rule pt-3 text-sm text-ink-soft">
        AI viết nên có thể sai. Hãy tự kiểm lại bằng cách chạy tay một ví dụ.
      </p>
    </section>
  );
}

/** O(n^2) hiện thành O(n²), kể cả số mũ là chữ hay biểu thức: O(2^n), O(n^(k+1)). */
function BigO({ term, value }: { term: string; value: string }) {
  const [start, ...powers] = value.split("^");
  return (
    <div>
      <dt className="text-sm text-ink-soft">{term}</dt>
      <dd className="font-mono text-lg font-semibold">
        {start}
        {powers.map((part, i) => {
          const exponent = /^(?:\([^)]*\)|\w+)/.exec(part)?.[0] ?? "";
          return (
            <span key={i}>
              <span className="sr-only"> mũ </span>
              <sup>{exponent.replace(/^\((.*)\)$/, "$1")}</sup>
              {part.slice(exponent.length)}
            </span>
          );
        })}
      </dd>
    </div>
  );
}
