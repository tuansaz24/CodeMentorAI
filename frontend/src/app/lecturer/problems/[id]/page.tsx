import type { Metadata } from "next";
import { ProblemDetailPage } from "@/features/lecturer/problem-detail";

export const metadata: Metadata = { title: "Quản lý bài tập" };

export default async function LecturerProblemPage({ params }: PageProps<"/lecturer/problems/[id]">) {
  return <ProblemDetailPage problemId={(await params).id} />;
}
