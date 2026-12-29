import type { ReactNode } from "react";
import { AppShell } from "@/components/app-shell";
import { RequireRole } from "@/components/require-role";

export default function StudentLayout({ children }: { children: ReactNode }) {
  return (
    <RequireRole roles={["student"]}>
      <AppShell>{children}</AppShell>
    </RequireRole>
  );
}
