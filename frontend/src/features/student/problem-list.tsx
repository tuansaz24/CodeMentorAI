"use client";

import { Check } from "lucide-react";
import Link from "next/link";
import { ApiErrorNotice } from "@/components/ui/notice";
import { EmptyState, LoadingRows, PageHeader } from "@/components/ui/page";
import { VerdictTag } from "@/components/ui/verdict";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { formatKb, formatMs } from "@/lib/format";
import type { Problem, ProblemProgress } from "@/lib/types";

async function loadProblems(): Promise<{ problems: Problem[]; progress: Map<string, ProblemProgress> }> {
  const [problems, progress] = await Promise.all([api.listProblems(), api.getMyProgress()]);
  return { problems, progress: new Map(progress.map((item) => [item.problem_id, item])) };
}

export function ProblemList() {
  const { data, error, loading, reload } = useResource("problems", loadProblems);
  const solved = data ? data.problems.filter((p) => data.progress.get(p.id)?.solved).length : 0;

  return (
    <>
      <PageHeader
        title="Bài tập"
        description={data && data.problems.length > 0 ? `Bạn đã làm đúng ${solved} trên ${data.problems.length} bài.` : undefined}
      />
      {loading && <LoadingRows label="Đang tải danh sách bài tập" />}
      {error && <ApiErrorNotice error={error} onRetry={reload} />}
      {data && data.problems.length === 0 && (
        <EmptyState title="Chưa có bài tập nào">Khi giảng viên giao bài, bài sẽ hiện ở đây.</EmptyState>
      )}
      {data && data.problems.length > 0 && (
        <ul className="divide-y divide-rule rounded-sheet border border-rule bg-paper">
          {data.problems.map((problem) => (
            <ProblemRow key={problem.id} problem={problem} progress={data.progress.get(problem.id)} />
          ))}
        </ul>
      )}
    </>
  );
}

function ProblemRow({ problem, progress }: { problem: Problem; progress?: ProblemProgress }) {
  return (
    <li className="group relative flex transition-colors hover:bg-violet-50">
      {/* Lề vở: chỗ giảng viên đánh dấu bài đã đúng */}
      <div aria-hidden className="flex w-12 shrink-0 justify-center border-r border-pen/40 pt-5 sm:w-14">
        {progress?.solved && <Check className="size-6 text-pass" strokeWidth={3} />}
      </div>
      <div className="flex min-w-0 flex-1 flex-wrap items-center justify-between gap-x-8 gap-y-2 px-4 py-4 sm:px-6">
        <div className="min-w-0">
          <Link
            href={`/student/problems/${problem.id}`}
            className="text-lg font-semibold after:absolute after:inset-0 group-hover:text-violet-700"
          >
            {problem.title}
          </Link>
          <p className="text-ink-soft">
            Giới hạn {formatMs(problem.time_limit_ms)}, {formatKb(problem.memory_limit_kb)}, chấm bằng{" "}
            {problem.public_test_count + problem.hidden_test_count} test
          </p>
        </div>
        <ProgressText progress={progress} />
      </div>
    </li>
  );
}

function ProgressText({ progress }: { progress?: ProblemProgress }) {
  if (!progress) return <p className="text-ink-soft">Chưa nộp</p>;
  return (
    <div className="sm:text-right">
      {progress.solved ? (
        <p className="font-medium text-pass">Đã làm đúng</p>
      ) : (
        <VerdictTag status={progress.last_status} withCode={false} />
      )}
      <p className="text-sm text-ink-soft">Đã nộp {progress.attempts} lần</p>
    </div>
  );
}
