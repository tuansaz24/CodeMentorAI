import { Bomb, Check, Clock, Hourglass, MemoryStick, Wrench, X } from "lucide-react";
import { VERDICT_LABEL } from "@/lib/format";
import type { Verdict } from "@/lib/types";

const LOOK: Record<Verdict, { tone: string; icon: typeof Check }> = {
  PENDING: { tone: "text-violet-700", icon: Hourglass },
  AC: { tone: "text-pass", icon: Check },
  WA: { tone: "text-pen", icon: X },
  TLE: { tone: "text-wait", icon: Clock },
  MLE: { tone: "text-wait", icon: MemoryStick },
  RE: { tone: "text-pen", icon: Bomb },
  CE: { tone: "text-pen", icon: Wrench },
};

/** Kết quả chấm: luôn có biểu tượng và chữ, không bao giờ chỉ dựa vào màu. */
export function VerdictTag({ status, withCode = true }: { status: Verdict; withCode?: boolean }) {
  const { tone, icon: Icon } = LOOK[status];
  return (
    <span className={`inline-flex items-center gap-1.5 font-medium whitespace-nowrap ${tone}`}>
      <Icon aria-hidden className="size-4 shrink-0" strokeWidth={2.5} />
      {VERDICT_LABEL[status]}
      {withCode && status !== "PENDING" && <span className="font-normal text-ink-soft">({status})</span>}
    </span>
  );
}
