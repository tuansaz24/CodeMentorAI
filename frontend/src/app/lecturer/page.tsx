import type { Metadata } from "next";
import { ClassList } from "@/features/lecturer/class-list";

export const metadata: Metadata = { title: "Lớp học" };

export default function LecturerHomePage() {
  return <ClassList />;
}
