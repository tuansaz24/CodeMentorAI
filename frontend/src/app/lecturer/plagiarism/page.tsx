import type { Metadata } from "next";
import { Suspense } from "react";
import { LoadingRows } from "@/components/ui/page";
import { PlagiarismPage } from "@/features/plagiarism/plagiarism-page";

export const metadata: Metadata = { title: "Đối chiếu mã nguồn" };

export default function LecturerPlagiarismPage() {
  return (
    <Suspense fallback={<LoadingRows />}>
      <PlagiarismPage />
    </Suspense>
  );
}
