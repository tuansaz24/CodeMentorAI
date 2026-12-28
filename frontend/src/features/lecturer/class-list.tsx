"use client";

import { ApiErrorNotice } from "@/components/ui/notice";
import { EmptyState, LoadingRows, PageHeader } from "@/components/ui/page";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";

export function ClassList() {
  const { data, error, loading, reload } = useResource("classes", api.listClasses);
  return (
    <>
      <PageHeader title="Lớp học" />
      {loading && <LoadingRows label="Đang tải danh sách lớp" />}
      {error && <ApiErrorNotice error={error} onRetry={reload} />}
      {data && data.length === 0 && <EmptyState title="Chưa có lớp học nào" />}
      {data && data.length > 0 && (
        <ul className="divide-y divide-rule rounded-sheet border border-rule bg-paper">
          {data.map((room) => (
            <li key={room.id} className="px-6 py-4">
              <p className="text-lg font-semibold">{room.name}</p>
              <p className="text-ink-soft">
                {room.semester}, {room.problem_count} bài tập, {room.submission_count} bài nộp
              </p>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
