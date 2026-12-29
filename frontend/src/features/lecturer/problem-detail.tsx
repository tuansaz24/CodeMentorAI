"use client";

import { FileStack, Pencil, ScanSearch } from "lucide-react";
import { useState } from "react";
import { Button, ButtonLink } from "@/components/ui/button";
import { ApiErrorNotice } from "@/components/ui/notice";
import { LoadingRows, PageHeader, Sheet } from "@/components/ui/page";
import { useToast } from "@/components/ui/toast";
import { VerdictTag } from "@/components/ui/verdict";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { formatKb, formatMs, formatPercent } from "@/lib/format";
import type { ProblemStats, Verdict } from "@/lib/types";
import { ProblemForm } from "./problem-form";
import { SeedCode } from "./seed-code";
import { TestCases } from "./test-cases";

async function loadProblem(id: string) {
  const problem = await api.getProblem(id);
  const [tests, stats] = await Promise.all([api.listTestCases(id), api.getClassStats(problem.class_id)]);
  return { problem, tests, stats: stats.problems.find((item) => item.problem_id === id) };
}

export function ProblemDetailPage({ problemId }: { problemId: string }) {
  const { data, error, loading, reload } = useResource(`problem:${problemId}`, () => loadProblem(problemId));
  const [editing, setEditing] = useState(false);
  const notify = useToast();

  if (error) {
    return (
      <>
        <PageHeader title="Bài tập" back={{ href: "/lecturer", label: "Lớp học" }} />
        <ApiErrorNotice error={error} onRetry={reload} />
      </>
    );
  }
  if (loading || !data) return <LoadingRows label="Đang tải bài tập" />;
  const { problem, tests, stats } = data;

  return (
    <>
      <PageHeader
        title={problem.title}
        back={{ href: `/lecturer/classes/${problem.class_id}`, label: problem.class_name }}
        actions={
          <>
            <ButtonLink href={`/lecturer/submissions?problem=${problem.id}`} icon={<FileStack aria-hidden className="size-4" />}>
              Bài nộp
            </ButtonLink>
            <ButtonLink href={`/lecturer/plagiarism?problem=${problem.id}`} icon={<ScanSearch aria-hidden className="size-4" />}>
              Đối chiếu mã nguồn
            </ButtonLink>
            <Button icon={<Pencil aria-hidden className="size-4" />} onClick={() => setEditing(true)}>
              Sửa bài tập
            </Button>
          </>
        }
      />
      <div className="space-y-10">
        <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
          <Sheet className="px-6 py-5">
            <h2 className="text-xl font-semibold">Đề bài</h2>
            <p className="mt-2 max-w-prose whitespace-pre-line">{problem.description}</p>
            <dl className="mt-5 flex flex-wrap gap-x-10 gap-y-3 border-t border-rule pt-4">
              <Fact term="Giới hạn thời gian" value={formatMs(problem.time_limit_ms)} />
              <Fact term="Giới hạn bộ nhớ" value={formatKb(problem.memory_limit_kb)} />
              <Fact term="Ngưỡng cảnh báo giống nhau" value={formatPercent(problem.plagiarism_threshold)} />
            </dl>
          </Sheet>
          <VerdictBreakdown stats={stats} />
        </div>
        <TestCases problemId={problem.id} tests={tests} onChanged={reload} />
        <SeedCode problemId={problem.id} />
      </div>

      {editing && (
        <ProblemForm
          classId={problem.class_id}
          problem={problem}
          onClose={() => setEditing(false)}
          onSaved={() => {
            setEditing(false);
            notify("Đã lưu bài tập.");
            reload();
          }}
        />
      )}
    </>
  );
}

function Fact({ term, value }: { term: string; value: string }) {
  return (
    <div>
      <dt className="text-sm text-ink-soft">{term}</dt>
      <dd className="font-semibold">{value}</dd>
    </div>
  );
}

const ORDER: Verdict[] = ["AC", "WA", "TLE", "MLE", "RE", "CE", "PENDING"];

/** Số lần nộp theo từng kết quả. Một màu cho mọi thanh vì tên kết quả đã ghi ngay bên cạnh. */
function VerdictBreakdown({ stats }: { stats?: ProblemStats }) {
  const rows = ORDER.map((status) => ({ status, count: stats?.status_counts[status] ?? 0 })).filter((row) => row.count > 0);
  const max = Math.max(1, ...rows.map((row) => row.count));
  return (
    <Sheet className="px-6 py-5">
      <h2 className="text-xl font-semibold">Kết quả các lần nộp</h2>
      {rows.length === 0 ? (
        <p className="mt-2 text-ink-soft">Chưa có sinh viên nào nộp bài này.</p>
      ) : (
        <dl className="mt-3 space-y-2.5">
          {rows.map(({ status, count }) => (
            <div key={status} className="grid grid-cols-[8.5rem_1fr_2rem] items-center gap-3">
              <dt>
                <VerdictTag status={status} withCode={false} />
              </dt>
              <dd aria-hidden className="h-2.5">
                <span className="block h-full rounded-r-[4px] bg-violet-600" style={{ width: `${(count / max) * 100}%` }} />
              </dd>
              <dd className="text-right font-semibold tabular-nums">{count}</dd>
            </div>
          ))}
        </dl>
      )}
    </Sheet>
  );
}
