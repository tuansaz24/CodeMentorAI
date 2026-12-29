"use client";

import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api } from "@/lib/api";
import { SESSION_EXPIRED_EVENT } from "@/lib/api/http";
import { tokenStore } from "@/lib/token";
import type { Role, User } from "@/lib/types";

type SessionState = { status: "loading" } | { status: "guest" } | { status: "ready"; user: User };

interface Session {
  state: SessionState;
  login: (email: string, password: string) => Promise<User>;
  logout: () => void;
}

const SessionContext = createContext<Session | null>(null);

export const HOME_BY_ROLE: Record<Role, string> = { student: "/student", lecturer: "/lecturer", admin: "/admin" };

/** Chỉ quay về đường dẫn nội bộ; bỏ qua địa chỉ ngoài cài trong ?next= để tránh bị lừa chuyển hướng. */
export function safeNext(next: string | null): string | null {
  return next && /^\/(?![/\\])/.test(next) ? next : null;
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<SessionState>({ status: "loading" });

  useEffect(() => {
    let active = true;
    const restore = tokenStore.get() ? api.me() : Promise.reject(new Error("Chưa đăng nhập"));
    restore.then(
      (user) => active && setState({ status: "ready", user }),
      () => active && setState({ status: "guest" }),
    );
    return () => {
      active = false;
    };
  }, []);

  // Token hết hạn hoặc tài khoản bị khóa giữa chừng: xóa phiên, <RequireRole> sẽ đưa về trang đăng nhập.
  useEffect(() => {
    const onExpired = () => {
      tokenStore.clear();
      setState({ status: "guest" });
    };
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  }, []);

  const session = useMemo<Session>(
    () => ({
      state,
      async login(email, password) {
        const result = await api.login(email, password);
        tokenStore.set(result.access_token);
        setState({ status: "ready", user: result.user });
        return result.user;
      },
      logout() {
        tokenStore.clear();
        setState({ status: "guest" });
      },
    }),
    [state],
  );

  return <SessionContext.Provider value={session}>{children}</SessionContext.Provider>;
}

export function useSession(): Session {
  const session = useContext(SessionContext);
  if (!session) throw new Error("useSession phải nằm trong <SessionProvider>.");
  return session;
}

/** Người dùng đang đăng nhập. Chỉ gọi bên trong <RequireRole>. */
export function useUser(): User {
  const { state } = useSession();
  if (state.status !== "ready") throw new Error("useUser phải nằm trong <RequireRole>.");
  return state.user;
}
