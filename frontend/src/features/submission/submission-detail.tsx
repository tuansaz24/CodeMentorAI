"use client";

import { PencilLine } from "lucide-react";
import { CodeEditor } from "@/components/code/code-editor";
import { ButtonLink } from "@/components/ui/button";
import { ApiErrorNotice } from "@/components/ui/notice";
import { LoadingRows, PageHeader } from "@/components/ui/page";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { formatDateTime, LANGUAGE_LABEL } from "@/lib/format";
import { useUser } from "@/lib/session";
import { SubmissionResult } from "./submission-result";

/** Chiều cao khung vừa với bài ngắn, và cuộn bên trong khi bài dài. */
const heightFor = (source: string) => `${Math.min(Math.max(source.split("\n").length * 22 + 28, 120), 640)}px`;

export function SubmissionDetail({ submissionId, basePath }: { submissionId: string; basePath: string }) {
  const user = useUser();
  const { data, error, loading, reload } = useResource(`submission:${submissionId}`, () => api.getSubmissionSource(submissionId));
  const isOwner = data?.user_id === user.id;
  const back = { href: basePath, label: user.role === "student" ? "Bài đã nộp" : "Bài nộp" };

  if (error) {
    return (
      <>
        <PageHeader title="Bài nộp" back={back} />
        <ApiErrorNotice error={error} onRetry={reload} />
      </>
    );
  }
  if (loading || !data) return <LoadingRows label="Đang tải bài nộp" />;

  return (
    <>
      <PageHeader
        title={data.problem_title}
        back={back}
        description={`${isOwner ? "Bạn" : data.user_name} nộp lúc ${formatDateTime(data.created_at)}, viết bằng ${LANGUAGE_LABEL[data.language]}.`}
        actions={
          isOwner && user.role === "student" ? (
            <ButtonLink
              variant="primary"
              href={`/student/problems/${data.problem_id}?from=${data.id}`}
              icon={<PencilLine aria-hidden className="size-4" />}
            >
              Sửa và nộp lại
            </ButtonLink>
          ) : undefined
        }
      />
      <div className="space-y-8">
        <SubmissionResult
          submissionId={data.id}
          compareHref={user.role === "student" ? undefined : `/lecturer/plagiarism?problem=${data.problem_id}`}
        />
        <section>
          <h2 className="mb-3 text-lg font-semibold">Mã nguồn đã nộp</h2>
          <div className="overflow-hidden rounded-sheet border border-rule bg-paper">
            <CodeEditor label="Mã nguồn đã nộp" language={data.language} value={data.source_code} height={heightFor(data.source_code)} />
          </div>
        </section>
      </div>
    </>
  );
}
