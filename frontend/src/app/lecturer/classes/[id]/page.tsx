import type { Metadata } from "next";
import { ClassDetail } from "@/features/lecturer/class-detail";

export const metadata: Metadata = { title: "Bài tập của lớp" };

export default async function ClassPage({ params }: PageProps<"/lecturer/classes/[id]">) {
  return <ClassDetail classId={(await params).id} />;
}
