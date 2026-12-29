import type { Metadata } from "next";
import { ProblemWorkspace } from "@/features/student/problem-workspace";

export const metadata: Metadata = { title: "Làm bài" };

export default async function StudentProblemPage({ params, searchParams }: PageProps<"/student/problems/[id]">) {
  const { from } = await searchParams;
  return <ProblemWorkspace problemId={(await params).id} resumeFrom={typeof from === "string" ? from : undefined} />;
}
