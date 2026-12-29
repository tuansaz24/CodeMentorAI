import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { SessionProvider } from "@/lib/session";
import { LoginForm } from "./login-form";

const replace = vi.fn();
const router = { replace };
vi.mock("next/navigation", () => ({ useRouter: () => router }));

async function logIn(email: string, password: string) {
  const user = userEvent.setup();
  render(
    <SessionProvider>
      <LoginForm />
    </SessionProvider>,
  );
  await user.type(screen.getByLabelText("Email"), email);
  await user.type(screen.getByLabelText("Mật khẩu"), password);
  await user.click(screen.getByRole("button", { name: "Đăng nhập" }));
}

beforeEach(() => {
  replace.mockClear();
  window.history.replaceState(null, "", "/login");
});

describe("Đăng nhập", () => {
  it.each([
    ["sv2@codementor.local", "Student@123", "/student"],
    ["lecturer@codementor.local", "Lecturer@123", "/lecturer"],
    ["admin@codementor.local", "Admin@123", "/admin"],
  ])("%s được đưa về đúng cổng", async (email, password, home) => {
    await logIn(email, password);
    await vi.waitFor(() => expect(replace).toHaveBeenCalledWith(home));
  });

  it("quay lại trang đang xem dở", async () => {
    window.history.replaceState(null, "", "/login?next=%2Fstudent%2Fsubmissions");
    await logIn("sv2@codementor.local", "Student@123");
    await vi.waitFor(() => expect(replace).toHaveBeenCalledWith("/student/submissions"));
  });

  it("báo lỗi rõ khi sai mật khẩu và giữ lại email đã gõ", async () => {
    await logIn("sv2@codementor.local", "sai-mat-khau");
    expect((await screen.findByRole("alert")).textContent).toContain("Email hoặc mật khẩu không đúng");
    expect((screen.getByLabelText("Email") as HTMLInputElement).value).toBe("sv2@codementor.local");
    expect(replace).not.toHaveBeenCalled();
  });
});
