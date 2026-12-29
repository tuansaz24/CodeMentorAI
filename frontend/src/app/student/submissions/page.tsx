import type { Metadata } from "next";
import { Suspense } from "react";
import { LoadingRows } from "@/components/ui/page";
import { SubmissionTable } from "@/features/submission/submission-table";

export const metadata: Metadata = { title: "Bài đã nộp" };

export default function StudentSubmissionsPage() {
  return (
    <Suspense fallback={<LoadingRows />}>
      <SubmissionTable
        title="Bài đã nộp"
        basePath="/student/submissions"
        emptyHint="Chọn một bài trong mục Bài tập, viết lời giải rồi nộp. Kết quả từng lần nộp sẽ được giữ lại ở đây."
      />
    </Suspense>
  );
}
