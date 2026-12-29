import type { Metadata } from "next";
import { UserList } from "@/features/admin/user-list";

export const metadata: Metadata = { title: "Tài khoản" };

export default function AdminHomePage() {
  return <UserList />;
}
