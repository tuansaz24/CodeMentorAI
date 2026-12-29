import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { RequireRole } from "@/components/require-role";
import { ToastProvider } from "@/components/ui/toast";
import { SessionProvider } from "@/lib/session";
import { tokenStore } from "@/lib/token";

/** Mã tài khoản trong dữ liệu mẫu (src/lib/mock/data.ts). */
const ACCOUNT = { student: "sv-long", lecturer: "gv-hue", admin: "admin" } as const;

/** Dựng một màn hình như khi người dùng thuộc vai trò đó đang đăng nhập. */
export function renderAs(role: keyof typeof ACCOUNT, page: ReactNode) {
  tokenStore.set(`mock:${ACCOUNT[role]}`);
  render(
    <SessionProvider>
      <ToastProvider>
        <RequireRole roles={[role]}>{page}</RequireRole>
      </ToastProvider>
    </SessionProvider>,
  );
  return userEvent.setup();
}

export { screen, within, waitFor } from "@testing-library/react";
export const dialog = () => screen.findByRole("dialog");
