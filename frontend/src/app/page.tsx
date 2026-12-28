"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { HOME_BY_ROLE, useSession } from "@/lib/session";

/** Địa chỉ gốc chỉ dẫn đường: đã đăng nhập thì về trang của vai trò, chưa thì sang trang đăng nhập. */
export default function HomePage() {
  const { state } = useSession();
  const router = useRouter();

  useEffect(() => {
    if (state.status === "guest") router.replace("/login");
    if (state.status === "ready") router.replace(HOME_BY_ROLE[state.user.role]);
  }, [state, router]);

  return (
    <p role="status" className="grid min-h-dvh place-items-center text-ink-soft">
      Đang mở trang…
    </p>
  );
}
