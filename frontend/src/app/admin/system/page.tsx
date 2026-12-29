import type { Metadata } from "next";
import { SystemSettings } from "@/features/admin/system-settings";

export const metadata: Metadata = { title: "Cấu hình hệ thống" };

export default function SystemPage() {
  return <SystemSettings />;
}
