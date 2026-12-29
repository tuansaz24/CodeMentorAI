import type { Metadata } from "next";
import { ProblemList } from "@/features/student/problem-list";

export const metadata: Metadata = { title: "Bài tập" };

export default function StudentHomePage() {
  return <ProblemList />;
}
