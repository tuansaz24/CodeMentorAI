"use client";

import { LoaderCircle, ScanSearch } from "lucide-react";
import { PenCircle } from "@/components/pen";
import { Button, ButtonLink } from "@/components/ui/button";
import { ApiErrorNotice, Notice } from "@/components/ui/notice";
import { useSubmission } from "@/hooks/use-submission";
import { formatKb, formatMs, formatPercent, VERDICT_LABEL, VERDICT_MEANING } from "@/lib/format";
import type { PlagiarismResult, SubmissionResult as Result, Tier } from "@/lib/types";
import { AiReview } from "./ai-review";
import { TestResults } from "./test-results";

/** Kết quả của một bài nộp: tự cập nhật tới khi chấm xong. `compareHref` là trang đối chiếu, chỉ truyền vào cho giảng viên. */
export function SubmissionResult({ submissionId, compareHref }: { submissionId: string; compareHref?: string }) {
  const { result, error, gaveUp, checkAgain } = useSubmission(submissionId);

  if (error) return <ApiErrorNotice error={error} onRetry={checkAgain} />;
  if (gaveUp) {
    return (
      <Notice tone="wait" title="Bài vẫn đang chờ chấm" action={<Button size="sm" onClick={checkAgain}>Kiểm tra lại</Button>}>
        Hàng đợi đang đông. Bạn có thể làm việc khác, kết quả sẽ nằm trong mục Bài đã nộp.
      </Notice>
    );
  }
  if (!result || result.status === "PENDING") {
    return (
      <p role="status" className="flex items-center gap-3 rounded-sheet border border-rule bg-paper px-5 py-4">
        <LoaderCircle aria-hidden className="size-5 animate-spin text-violet-600" />
        {result ? "Đang chấm bài của bạn…" : "Đang tải kết quả…"}
      </p>
    );
  }
  return <Graded result={result} compareHref={compareHref} />;
}

function Graded({ result, compareHref }: { result: Result; compareHref?: string }) {
  const tests = result.test_results;
  return (
    <div className="space-y-6">
      <Verdict result={result} />
      {result.compile_output && <CompileOutput text={result.compile_output} />}
      {tests && tests.length > 0 && <TestResults tests={tests} />}
      {!tests && result.status !== "CE" && <p className="text-ink-soft">Bài này chưa có kết quả chi tiết của từng test.</p>}
      {result.plagiarism && compareHref && <ClosestMatch match={result.plagiarism} compareHref={compareHref} />}
      <AiReview submissionId={result.submission_id} initial={result.ai_feedback} />
    </div>
  );
}

function Verdict({ result }: { result: Result }) {
  const { status, test_results: tests } = result;
  const passed = tests?.filter((test) => test.status === "AC").length;
  return (
    <section aria-label="Kết quả" className="flex flex-wrap items-center gap-x-8 gap-y-4 rounded-sheet border border-rule bg-paper px-6 py-5">
      <PenCircle tone={status === "AC" ? "pass" : "pen"}>
        <strong className="text-xl font-bold">{VERDICT_LABEL[status]}</strong>
      </PenCircle>
      <div className="min-w-0 flex-1 basis-64">
        <p>{VERDICT_MEANING[status]}</p>
        {status !== "CE" && (
          <p className="mt-1 text-ink-soft">
            {tests && tests.length > 0 && `Đúng ${passed} trên ${tests.length} test. `}
            Chạy lâu nhất {formatMs(result.runtime_ms)}, dùng nhiều nhất {formatKb(result.memory_kb)}.
          </p>
        )}
      </div>
    </section>
  );
}

const ORIGIN: Record<Tier, string> = {
  same_class: "một bài cùng lớp",
  historical: "một bài của lớp khác hoặc khóa trước",
  seed: "mã mẫu",
};

function ClosestMatch({ match, compareHref }: { match: PlagiarismResult; compareHref: string }) {
  return (
    <section
      aria-label="Bài giống nhất"
      className="flex flex-wrap items-center justify-between gap-x-8 gap-y-3 rounded-sheet border border-rule bg-paper px-6 py-4"
    >
      <p className="min-w-0 flex-1 basis-72">
        Bài giống nhất là {match.tier ? ORIGIN[match.tier] : "một bài khác"}, cấu trúc giống{" "}
        <strong>{formatPercent(match.max_similarity)}</strong>. Sinh viên không thấy phần này.
      </p>
      <ButtonLink href={compareHref} icon={<ScanSearch aria-hidden className="size-4" />}>
        Đối chiếu mã nguồn
      </ButtonLink>
    </section>
  );
}

function CompileOutput({ text }: { text: string }) {
  return (
    <section>
      <h3 className="mb-3 text-lg font-semibold">Trình biên dịch báo</h3>
      <pre className="max-h-72 overflow-auto rounded-sheet border border-rule bg-paper px-4 py-3 font-mono text-sm">{text.trimEnd()}</pre>
    </section>
  );
}
