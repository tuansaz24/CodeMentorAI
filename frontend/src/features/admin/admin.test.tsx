import { describe, expect, it, vi } from "vitest";
import { api } from "@/lib/api";
import { ApiError } from "@/lib/api/errors";
import { dialog, renderAs, screen, waitFor, within } from "@/test/render";
import { SystemSettings } from "./system-settings";
import { UserList } from "./user-list";

const router = { replace: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router, usePathname: () => "/admin" }));

describe("Tài khoản", () => {
  it("tìm không dấu và lọc theo vai trò", async () => {
    const user = renderAs("admin", <UserList />);
    await user.type(await screen.findByLabelText("Tìm theo tên hoặc email"), "tran duc");
    const rows = () => within(screen.getByRole("table")).getAllByRole("row").slice(1);
    expect(rows()).toHaveLength(1);
    expect(rows()[0]!.textContent).toContain("Trần Đức Long");
    await user.selectOptions(screen.getByLabelText("Vai trò"), "Giảng viên");
    expect(screen.getByText("Không có tài khoản nào khớp")).toBeTruthy();
  });

  it("khóa một tài khoản, và không có nút tự khóa mình", async () => {
    const user = renderAs("admin", <UserList />);
    await user.click(await screen.findByRole("button", { name: "Khóa tài khoản Trần Đức Long" }));
    await user.click(within(await dialog()).getByRole("button", { name: "Khóa tài khoản" }));
    expect(await screen.findByRole("button", { name: "Mở khóa tài khoản Trần Đức Long" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Khóa tài khoản Quản trị viên Hệ thống" })).toBeNull();
    await expect(api.login("sv2@codementor.local", "Student@123")).rejects.toThrow("bị khóa");
  });

  it("thêm tài khoản trùng email thì báo lỗi trong hộp thoại", async () => {
    const user = renderAs("admin", <UserList />);
    await user.click(await screen.findByRole("button", { name: "Thêm tài khoản" }));
    const form = within(await dialog());
    await user.type(form.getByLabelText("Họ và tên"), "Người Mới");
    await user.type(form.getByLabelText("Email"), "sv2@codementor.local");
    await user.type(form.getByLabelText("Mật khẩu"), "12345678");
    await user.click(form.getByRole("button", { name: "Thêm tài khoản" }));
    expect((await form.findByRole("alert")).textContent).toContain("Email này đã có tài khoản");
  });
});

describe("Cấu hình hệ thống", () => {
  it("lưu khóa API mới rồi xóa trắng ô nhập, chỉ còn khóa đã che", async () => {
    const user = renderAs("admin", <SystemSettings />);
    const key = (await screen.findByLabelText("Khóa API")) as HTMLInputElement;
    await user.type(key, "khoa-thu-1234");
    await user.click(screen.getByRole("button", { name: "Lưu cấu hình trợ lý AI" }));
    await waitFor(() => expect(key.value).toBe(""));
    expect(screen.getByText(/Đang dùng khóa \*\*\*\*1234/)).toBeTruthy();
  });

  it("đường dẫn trong câu báo lỗi của máy chủ bấm được", async () => {
    const link = "https://aistudio.google.com/verify?project=123456";
    vi.spyOn(api, "updateLlmQuota").mockRejectedValueOnce(new ApiError(422, `Chưa lưu cấu hình. Mở ${link}, quét mã QR rồi thử lại.`));
    const user = renderAs("admin", <SystemSettings />);
    await user.type(await screen.findByLabelText("Khóa API"), "khoa-thu-1234");
    await user.click(screen.getByRole("button", { name: "Lưu cấu hình trợ lý AI" }));
    expect((await screen.findByRole("link", { name: link })).getAttribute("href")).toBe(link);
    expect(screen.getByRole("alert").textContent).toBe(`Chưa lưu cấu hình. Mở ${link}, quét mã QR rồi thử lại.`);
  });

  it("chuyển sang Ollama thì đổi tên mô hình, ẩn ô khóa và không gửi khóa", async () => {
    const save = vi.spyOn(api, "updateLlmQuota");
    const user = renderAs("admin", <SystemSettings />);
    await user.selectOptions(await screen.findByLabelText("Nơi chạy mô hình"), "ollama");
    expect(screen.queryByLabelText("Khóa API")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Lưu cấu hình trợ lý AI" }));
    await waitFor(() => expect(save).toHaveBeenCalledWith({ provider: "ollama", model: "qwen2.5-coder", daily_limit: 500 }));
  });
});
