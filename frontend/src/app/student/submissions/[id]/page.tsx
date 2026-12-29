import type { Metadata } from "next";
import { SubmissionDetail } from "@/features/submission/submission-detail";

export const metadata: Metadata = { title: "Chi tiết bài nộp" };

export default async function StudentSubmissionPage({ params }: PageProps<"/student/submissions/[id]">) {
  return <SubmissionDetail submissionId={(await params).id} basePath="/student/submissions" />;
}
