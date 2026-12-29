import type { Metadata } from "next";
import { Suspense } from "react";
import { LoadingRows } from "@/components/ui/page";
import { SubmissionTable } from "@/features/submission/submission-table";

export const metadata: Metadata = { title: "Bài nộp" };

export default function LecturerSubmissionsPage() {
  return (
    <Suspense fallback={<LoadingRows />}>
      <SubmissionTable
        title="Bài nộp"
        basePath="/lecturer/submissions"
        showStudent
        emptyHint="Khi sinh viên nộp bài trong các lớp bạn phụ trách, bài sẽ hiện ở đây."
      />
    </Suspense>
  );
}
