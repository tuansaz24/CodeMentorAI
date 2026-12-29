import type { ReactNode } from "react";
import { AppShell } from "@/components/app-shell";
import { RequireRole } from "@/components/require-role";

export default function AdminLayout({ children }: { children: ReactNode }) {
  return (
    <RequireRole roles={["admin"]}>
      <AppShell>{children}</AppShell>
    </RequireRole>
  );
}
