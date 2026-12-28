"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { HOME_BY_ROLE, useSession } from "@/lib/session";
import type { Role } from "@/lib/types";
import { ButtonLink } from "./ui/button";
import { EmptyState } from "./ui/page";

/**
 * Chặn trang theo vai trò ở phía giao diện để người dùng không lạc vào trang không dành cho mình.
 * Quyền thật sự do Backend kiểm tra lại ở từng endpoint (backend/app/deps.py).
 */
export function RequireRole({ roles, children }: { roles: Role[]; children: ReactNode }) {
  const { state } = useSession();
  const router = useRouter();
  const pathname = usePathname();
  const isGuest = state.status === "guest";

  useEffect(() => {
    if (isGuest) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
  }, [isGuest, pathname, router]);

  if (state.status !== "ready") {
    return (
      <p role="status" className="grid min-h-dvh place-items-center text-ink-soft">
        Đang mở trang…
      </p>
    );
  }
  if (!roles.includes(state.user.role)) {
    return (
      <main className="mx-auto max-w-2xl px-4 py-16">
        <EmptyState
          title="Trang này không dành cho tài khoản của bạn"
          action={
            <ButtonLink variant="primary" href={HOME_BY_ROLE[state.user.role]}>
              Về trang của tôi
            </ButtonLink>
          }
        >
          Hãy dùng tài khoản có quyền phù hợp, hoặc quay về trang chính của bạn.
        </EmptyState>
      </main>
    );
  }
  return children;
}
