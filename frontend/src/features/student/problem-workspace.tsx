"use client";

import { Send } from "lucide-react";
import { useEffect, useEffectEvent, useRef, useState } from "react";
import { CodeEditor } from "@/components/code/code-editor";
import { Button } from "@/components/ui/button";
import { ApiErrorNotice } from "@/components/ui/notice";
import { LoadingRows, PageHeader } from "@/components/ui/page";
import { SubmissionResult } from "@/features/submission/submission-result";
import { useAction } from "@/hooks/use-action";
import { useDraft } from "@/hooks/use-draft";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { formatKb, formatMs, LANGUAGE_LABEL } from "@/lib/format";
import { useUser } from "@/lib/session";
import type { Language, ProblemDetail, SampleTest } from "@/lib/types";

const BACK = { href: "/student", label: "Bài tập" };

interface ProblemWorkspaceProps {
  problemId: string;
  /** Mở lại mã nguồn của một bài đã nộp để sửa tiếp. */
  resumeFrom?: string;
}

export function ProblemWorkspace({ problemId, resumeFrom }: ProblemWorkspaceProps) {
  const { data: problem, error, loading, reload } = useResource(`problem:${problemId}`, () => api.getProblem(problemId));
  if (error) {
    return (
      <>
        <PageHeader title="Bài tập" back={BACK} />
        <ApiErrorNotice error={error} onRetry={reload} />
      </>
    );
  }
  if (loading || !problem) return <LoadingRows label="Đang tải bài tập" />;
  return (
    <>
      <PageHeader title={problem.title} back={BACK} />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <Statement problem={problem} />
        <Answer problem={problem} resumeFrom={resumeFrom} />
      </div>
    </>
  );
}

function Statement({ problem }: { problem: ProblemDetail }) {
  return (
    // Đường kẻ dọc bên trái là lề đỏ của trang vở.
    <section
      aria-label="Đề bài"
      className="relative self-start rounded-sheet border border-rule bg-paper py-6 pr-6 pl-12 before:absolute before:inset-y-0 before:left-7 before:w-px before:bg-pen/40"
    >
      <p className="max-w-prose whitespace-pre-line">{problem.description}</p>
      <dl className="mt-5 flex flex-wrap gap-x-10 gap-y-3">
        <div>
          <dt className="text-sm text-ink-soft">Giới hạn thời gian</dt>
          <dd className="font-semibold">{formatMs(problem.time_limit_ms)}</dd>
        </div>
        <div>
          <dt className="text-sm text-ink-soft">Giới hạn bộ nhớ</dt>
          <dd className="font-semibold">{formatKb(problem.memory_limit_kb)}</dd>
        </div>
      </dl>
      {problem.sample_tests.length > 0 && (
        <div className="mt-6 space-y-5">
          {problem.sample_tests.map((test, i) => (
            <Example key={test.id} test={test} order={i + 1} />
          ))}
        </div>
      )}
      {problem.hidden_test_count > 0 && (
        <p className="mt-6 text-ink-soft">
          Bài còn được chấm bằng {problem.hidden_test_count} test ẩn. Hãy tự nghĩ thêm trường hợp đặc biệt trước khi nộp.
        </p>
      )}
    </section>
  );
}

function Example({ test, order }: { test: SampleTest; order: number }) {
  return (
    <div>
      <h2 className="font-semibold">Ví dụ {order}</h2>
      <div className="mt-2 grid gap-3 sm:grid-cols-2">
        {[
          { title: "Dữ liệu vào", text: test.input_data },
          { title: "Kết quả đúng", text: test.expected_output },
        ].map(({ title, text }) => (
          <div key={title} className="min-w-0">
            <p className="mb-1 text-sm text-ink-soft">{title}</p>
            <pre className="overflow-x-auto rounded-sheet border border-rule bg-desk px-3 py-2 font-mono text-sm">{text.trimEnd()}</pre>
          </div>
        ))}
      </div>
    </div>
  );
}

function Answer({ problem, resumeFrom }: { problem: ProblemDetail; resumeFrom?: string }) {
  const user = useUser();
  const { language, setLanguage, code, setCode, load } = useDraft(user.id, problem.id);
  const { busy, error, run } = useAction();
  const [submissionId, setSubmissionId] = useState<string | null>(null);
  const resultRef = useRef<HTMLDivElement>(null);

  const resume = useResource(resumeFrom ? `source:${resumeFrom}` : null, () => api.getSubmissionSource(resumeFrom!));
  const applyResume = useEffectEvent(load);
  useEffect(() => {
    if (resume.data) applyResume(resume.data.language, resume.data.source_code);
  }, [resume.data]);

  useEffect(() => {
    if (submissionId) resultRef.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [submissionId]);

  async function submit() {
    const result = await run(() => api.submit({ problem_id: problem.id, language, source_code: code }));
    if (result.ok) setSubmissionId(result.value.submission_id);
  }

  return (
    <div className="min-w-0 space-y-6">
      <section aria-label="Bài làm" className="rounded-sheet border border-rule-strong bg-paper">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-rule px-4 py-2.5">
          <label className="flex items-center gap-2.5">
            <span className="text-ink-soft">Ngôn ngữ</span>
            <select
              value={language}
              onChange={(event) => setLanguage(event.target.value as Language)}
              className="h-9 rounded-control border border-rule-strong bg-paper px-2 font-medium"
            >
              {Object.entries(LANGUAGE_LABEL).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <Button
            variant="primary"
            busy={busy}
            disabled={code.trim() === ""}
            icon={<Send aria-hidden className="size-4" />}
            onClick={() => void submit()}
          >
            Nộp bài
          </Button>
        </div>
        <CodeEditor label="Mã nguồn của bạn" language={language} value={code} onChange={setCode} height="26rem" />
        <p className="border-t border-rule px-4 py-2 text-sm text-ink-soft">
          Bài đang viết được tự lưu trên máy này. Nhấn Ctrl+M nếu muốn dùng phím Tab để rời khung soạn thảo.
        </p>
      </section>
      <div ref={resultRef} className="scroll-mb-6 space-y-6">
        {error && <ApiErrorNotice error={error} />}
        {submissionId && <SubmissionResult key={submissionId} submissionId={submissionId} />}
      </div>
    </div>
  );
}
