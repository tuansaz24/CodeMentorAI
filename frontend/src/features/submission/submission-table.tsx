"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { SelectField } from "@/components/ui/field";
import { ApiErrorNotice } from "@/components/ui/notice";
import { EmptyState, LoadingRows, PageHeader } from "@/components/ui/page";
import { Table, Td, Th, Tr } from "@/components/ui/table";
import { VerdictTag } from "@/components/ui/verdict";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { formatDateTime, formatKb, formatMs, LANGUAGE_LABEL, VERDICT_LABEL } from "@/lib/format";
import type { Verdict } from "@/lib/types";

const PAGE_SIZE = 20;

interface SubmissionTableProps {
  title: string;
  /** Đường dẫn gốc của trang chi tiết: /student/submissions hoặc /lecturer/submissions. */
  basePath: string;
  showStudent?: boolean;
  emptyHint: string;
}

/** Danh sách bài nộp, dùng chung cho sinh viên (bài của mình) và giảng viên (cả lớp). */
export function SubmissionTable({ title, basePath, showStudent = false, emptyHint }: SubmissionTableProps) {
  const [problemId, setProblemId] = useState(useSearchParams().get("problem") ?? "");
  const [status, setStatus] = useState<Verdict | "">("");
  const [page, setPage] = useState(0);
  const problems = useResource("problems", api.listProblems);
  const { data, error, loading, reload } = useResource(`submissions:${problemId}:${status}:${page}`, () =>
    api.listSubmissions({
      problem_id: problemId || undefined,
      status: status || undefined,
      limit: PAGE_SIZE,
      offset: page * PAGE_SIZE,
    }),
  );
  const pages = data ? Math.ceil(data.total / PAGE_SIZE) : 0;
  const filtered = Boolean(problemId || status);

  return (
    <>
      <PageHeader title={title} description={data && data.total > 0 ? `${data.total} bài nộp, mới nhất ở trên.` : undefined} />
      <div className="mb-4 flex flex-wrap gap-4">
        <SelectField
          label="Bài tập"
          className="min-w-56"
          value={problemId}
          onChange={(event) => {
            setProblemId(event.target.value);
            setPage(0);
          }}
        >
          <option value="">Tất cả bài tập</option>
          {problems.data?.map((problem) => (
            <option key={problem.id} value={problem.id}>
              {problem.title}
            </option>
          ))}
        </SelectField>
        <SelectField
          label="Kết quả"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value as Verdict | "");
            setPage(0);
          }}
        >
          <option value="">Tất cả kết quả</option>
          {Object.entries(VERDICT_LABEL).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </SelectField>
      </div>

      {loading && <LoadingRows label="Đang tải danh sách bài nộp" />}
      {error && <ApiErrorNotice error={error} onRetry={reload} />}
      {data && data.items.length === 0 && (
        <EmptyState title={filtered ? "Không có bài nào khớp" : "Chưa có bài nộp nào"}>
          {filtered ? "Thử chọn lại Tất cả bài tập và Tất cả kết quả." : emptyHint}
        </EmptyState>
      )}
      {data && data.items.length > 0 && (
        <Table label={title}>
          <thead>
            <tr>
              <Th>Nộp lúc</Th>
              {showStudent && <Th>Sinh viên</Th>}
              <Th>Bài tập</Th>
              <Th>Ngôn ngữ</Th>
              <Th>Kết quả</Th>
              <Th>Thời gian</Th>
              <Th>Bộ nhớ</Th>
            </tr>
          </thead>
          <tbody>
            {data.items.map((item) => (
              <Tr key={item.id} className="relative transition-colors hover:bg-violet-50">
                <Td className="whitespace-nowrap">
                  <Link href={`${basePath}/${item.id}`} className="font-medium text-violet-700 after:absolute after:inset-0 hover:underline">
                    {formatDateTime(item.created_at)}
                  </Link>
                </Td>
                {showStudent && <Td className="font-semibold whitespace-nowrap">{item.user_name}</Td>}
                <Td className="min-w-52">{item.problem_title}</Td>
                <Td>{LANGUAGE_LABEL[item.language]}</Td>
                <Td>
                  <VerdictTag status={item.status} />
                </Td>
                <Td className="whitespace-nowrap">{item.runtime_ms == null ? "" : formatMs(item.runtime_ms)}</Td>
                <Td className="whitespace-nowrap">{item.memory_kb == null ? "" : formatKb(item.memory_kb)}</Td>
              </Tr>
            ))}
          </tbody>
        </Table>
      )}
      {pages > 1 && (
        <nav aria-label="Chuyển trang" className="mt-4 flex items-center justify-end gap-3">
          <Button size="sm" disabled={page === 0} onClick={() => setPage(page - 1)}>
            Trang trước
          </Button>
          <span>
            Trang {page + 1} trên {pages}
          </span>
          <Button size="sm" disabled={page + 1 >= pages} onClick={() => setPage(page + 1)}>
            Trang sau
          </Button>
        </nav>
      )}
    </>
  );
}
