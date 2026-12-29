"use client";

import { Pencil, Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Button, IconButton } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/dialog";
import { ApiErrorNotice } from "@/components/ui/notice";
import { EmptyState, LoadingRows, PageHeader } from "@/components/ui/page";
import { Table, Td, Th, Tr } from "@/components/ui/table";
import { useToast } from "@/components/ui/toast";
import { useAction } from "@/hooks/use-action";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { formatKb, formatMs, formatPercent } from "@/lib/format";
import type { Problem, ProblemStats } from "@/lib/types";
import { ProblemForm } from "./problem-form";

type Open = { kind: "create" } | { kind: "edit" | "delete"; problem: Problem } | null;

export function ClassDetail({ classId }: { classId: string }) {
  const { data, error, loading, reload } = useResource(`class:${classId}`, async () => {
    const [room, problems, stats] = await Promise.all([
      api.getClass(classId),
      api.listClassProblems(classId),
      api.getClassStats(classId),
    ]);
    return { room, problems, stats };
  });
  const [open, setOpen] = useState<Open>(null);
  const notify = useToast();
  const back = { href: "/lecturer", label: "Lớp học" };

  if (error) {
    return (
      <>
        <PageHeader title="Lớp học" back={back} />
        <ApiErrorNotice error={error} onRetry={reload} />
      </>
    );
  }
  if (loading || !data) return <LoadingRows label="Đang tải lớp học" />;

  const { room, problems, stats } = data;
  const statsOf = new Map(stats.problems.map((item) => [item.problem_id, item]));
  const addButton = (
    <Button variant="primary" icon={<Plus aria-hidden className="size-4" />} onClick={() => setOpen({ kind: "create" })}>
      Thêm bài tập
    </Button>
  );

  function finish(message: string) {
    setOpen(null);
    notify(message);
    reload();
  }

  return (
    <>
      <PageHeader
        title={room.name}
        back={back}
        description={
          stats.submissions === 0
            ? `${room.semester}. Chưa có sinh viên nào nộp bài.`
            : `${room.semester}. ${stats.students_attempted} sinh viên đã nộp ${stats.submissions} bài.`
        }
        actions={problems.length > 0 ? addButton : undefined}
      />
      {problems.length === 0 ? (
        <EmptyState title="Lớp chưa có bài tập" action={addButton}>
          Thêm bài tập, sau đó thêm test-case để hệ thống chấm được.
        </EmptyState>
      ) : (
        <Table label="Bài tập của lớp">
          <thead>
            <tr>
              <Th>Bài tập</Th>
              <Th>Giới hạn</Th>
              <Th>Test</Th>
              <Th>Ngưỡng</Th>
              <Th className="min-w-56">Sinh viên làm đúng</Th>
              <Th>
                <span className="sr-only">Thao tác</span>
              </Th>
            </tr>
          </thead>
          <tbody>
            {problems.map((problem) => (
              <Tr key={problem.id}>
                <Td className="min-w-52">
                  <Link href={`/lecturer/problems/${problem.id}`} className="font-semibold hover:text-violet-700 hover:underline">
                    {problem.title}
                  </Link>
                </Td>
                <Td className="whitespace-nowrap">
                  {formatMs(problem.time_limit_ms)}, {formatKb(problem.memory_limit_kb)}
                </Td>
                <Td className="whitespace-nowrap">
                  {problem.public_test_count} công khai, {problem.hidden_test_count} ẩn
                </Td>
                <Td>{formatPercent(problem.plagiarism_threshold)}</Td>
                <Td>
                  <SolvedShare stats={statsOf.get(problem.id)} />
                </Td>
                <Td className="py-1.5">
                  <div className="flex justify-end">
                    <IconButton label={`Sửa bài ${problem.title}`} onClick={() => setOpen({ kind: "edit", problem })}>
                      <Pencil aria-hidden className="size-[1.125rem]" />
                    </IconButton>
                    <IconButton label={`Xóa bài ${problem.title}`} onClick={() => setOpen({ kind: "delete", problem })}>
                      <Trash2 aria-hidden className="size-[1.125rem]" />
                    </IconButton>
                  </div>
                </Td>
              </Tr>
            ))}
          </tbody>
        </Table>
      )}

      {(open?.kind === "create" || open?.kind === "edit") && (
        <ProblemForm
          classId={classId}
          problem={open.kind === "edit" ? open.problem : undefined}
          onClose={() => setOpen(null)}
          onSaved={(problem) => finish(open.kind === "edit" ? `Đã lưu bài ${problem.title}.` : `Đã thêm bài ${problem.title}.`)}
        />
      )}
      {open?.kind === "delete" && (
        <DeleteProblem
          problem={open.problem}
          submissions={statsOf.get(open.problem.id)?.submissions ?? 0}
          onClose={() => setOpen(null)}
          onDeleted={() => finish(`Đã xóa bài ${open.problem.title}.`)}
        />
      )}
    </>
  );
}

function SolvedShare({ stats }: { stats?: ProblemStats }) {
  if (!stats || stats.students_attempted === 0) return <span className="text-ink-soft">Chưa ai nộp</span>;
  const share = stats.students_solved / stats.students_attempted;
  return (
    <div>
      <p>
        {stats.students_solved} trên {stats.students_attempted} người đã nộp
      </p>
      <div aria-hidden className="mt-1.5 h-2 rounded-[2px] bg-violet-100">
        <div className="h-full rounded-[2px] bg-pass" style={{ width: `${share * 100}%` }} />
      </div>
    </div>
  );
}

interface DeleteProblemProps {
  problem: Problem;
  submissions: number;
  onClose: () => void;
  onDeleted: () => void;
}

function DeleteProblem({ problem, submissions, onClose, onDeleted }: DeleteProblemProps) {
  const { busy, error, run } = useAction();
  return (
    <ConfirmDialog
      title="Xóa bài tập này?"
      confirmLabel="Xóa bài tập"
      busy={busy}
      onClose={onClose}
      onConfirm={async () => {
        if ((await run(() => api.deleteProblem(problem.id, submissions > 0))).ok) onDeleted();
      }}
    >
      {error && <ApiErrorNotice error={error} />}
      <p>
        Bài <strong>{problem.title}</strong> sẽ bị xóa cùng {problem.public_test_count + problem.hidden_test_count} test-case.
      </p>
      {submissions > 0 && (
        <p className="font-medium text-pen">{submissions} bài nộp của sinh viên cũng mất và không khôi phục được.</p>
      )}
    </ConfirmDialog>
  );
}
