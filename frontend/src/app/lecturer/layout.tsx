import type { ReactNode } from "react";
import { AppShell } from "@/components/app-shell";
import { RequireRole } from "@/components/require-role";

export default function LecturerLayout({ children }: { children: ReactNode }) {
  return (
    <RequireRole roles={["lecturer", "admin"]}>
      <AppShell>{children}</AppShell>
    </RequireRole>
  );
}
