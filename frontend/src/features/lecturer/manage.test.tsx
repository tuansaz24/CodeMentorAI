import { beforeEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "@/lib/api";
import { dialog, renderAs, screen, waitFor, within } from "@/test/render";
import { ClassDetail } from "./class-detail";
import { ClassList } from "./class-list";
import { ProblemDetailPage } from "./problem-detail";

const router = { replace: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router, usePathname: () => "/lecturer" }));

const CLASS_NAME = "Lập trình C++/Python nâng cao - K19";

describe("Quản lý lớp", () => {
  it("thêm, sửa rồi xóa một lớp", async () => {
    const user = renderAs("lecturer", <ClassList />);
    await user.click(await screen.findByRole("button", { name: "Thêm lớp" }));
    await user.type(screen.getByLabelText("Tên lớp"), "Cấu trúc dữ liệu");
    await user.type(screen.getByLabelText("Học kỳ"), "HK2_2026_2027");
    await user.click(within(await dialog()).getByRole("button", { name: "Thêm lớp" }));
    expect(await screen.findByRole("link", { name: "Cấu trúc dữ liệu" })).toBeTruthy();

    await user.click(screen.getByRole("button", { name: "Sửa lớp Cấu trúc dữ liệu" }));
    const name = within(await dialog()).getByLabelText("Tên lớp");
    await user.clear(name);
    await user.type(name, "CTDL nâng cao");
    await user.click(screen.getByRole("button", { name: "Lưu lớp" }));
    expect(await screen.findByRole("link", { name: "CTDL nâng cao" })).toBeTruthy();

    await user.click(screen.getByRole("button", { name: "Xóa lớp CTDL nâng cao" }));
    await user.click(within(await dialog()).getByRole("button", { name: "Xóa lớp" }));
    await waitFor(() => expect(screen.queryByRole("link", { name: "CTDL nâng cao" })).toBeNull());
  });

  it("xóa lớp có bài nộp phải cảnh báo số bài sẽ mất, bấm Giữ lại thì không xóa", async () => {
    const user = renderAs("lecturer", <ClassList />);
    await user.click(await screen.findByRole("button", { name: `Xóa lớp ${CLASS_NAME}` }));
    expect((await dialog()).textContent).toContain("11 bài nộp của sinh viên");
    await user.click(screen.getByRole("button", { name: "Giữ lại" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(await api.listClasses()).toHaveLength(1);
  });

  it("máy chủ báo sai ô nào thì hiện lỗi ở đúng ô đó và giữ nguyên chữ đã gõ", async () => {
    vi.spyOn(api, "createClass").mockRejectedValue(new ApiError(422, "Có mục chưa hợp lệ.", { semester: "Tối đa 50 ký tự." }));
    const user = renderAs("lecturer", <ClassList />);
    await user.click(await screen.findByRole("button", { name: "Thêm lớp" }));
    await user.type(screen.getByLabelText("Tên lớp"), "A");
    await user.type(screen.getByLabelText("Học kỳ"), "HK");
    await user.click(within(await dialog()).getByRole("button", { name: "Thêm lớp" }));
    const field = await screen.findByLabelText("Học kỳ");
    await waitFor(() => expect(field.getAttribute("aria-invalid")).toBe("true"));
    expect(screen.getByText("Tối đa 50 ký tự.")).toBeTruthy();
    expect((field as HTMLInputElement).value).toBe("HK");
  });
});

describe("Bài tập của lớp", () => {
  it("đổi MB và phần trăm sang đơn vị của API khi lưu", async () => {
    const create = vi.spyOn(api, "createProblem");
    const user = renderAs("lecturer", <ClassDetail classId="lop-k19" />);
    await user.click(await screen.findByRole("button", { name: "Thêm bài tập" }));
    await user.type(screen.getByLabelText("Tên bài tập"), "Fibonacci");
    await user.type(screen.getByLabelText("Đề bài"), "In ra F(n).");
    const memory = screen.getByLabelText("Giới hạn bộ nhớ");
    await user.clear(memory);
    await user.type(memory, "128");
    const threshold = screen.getByLabelText("Ngưỡng cảnh báo giống nhau");
    await user.clear(threshold);
    await user.type(threshold, "72.5");
    await user.click(within(await dialog()).getByRole("button", { name: "Thêm bài tập" }));
    expect(await screen.findByRole("link", { name: "Fibonacci" })).toBeTruthy();
    expect(create).toHaveBeenCalledWith("lop-k19", {
      title: "Fibonacci",
      description: "In ra F(n).",
      time_limit_ms: 1000,
      memory_limit_kb: 131072,
      plagiarism_threshold: 0.725,
    });
  });
});

describe("Test-case", () => {
  beforeEach(() => router.replace.mockClear());

  it("thêm test ẩn, đổi thành công khai rồi xóa", async () => {
    const user = renderAs("lecturer", <ProblemDetailPage problemId="two-sum" />);
    const table = await screen.findByRole("table");
    expect(within(table).getAllByText("Ẩn")).toHaveLength(2);

    await user.click(screen.getByRole("button", { name: "Thêm test" }));
    const form = within(await dialog());
    await user.type(form.getByLabelText("Dữ liệu vào"), "2 5");
    await user.type(form.getByLabelText("Kết quả đúng"), "0 1");
    await user.click(form.getByLabelText("Test ẩn"));
    await user.click(form.getByRole("button", { name: "Thêm test" }));
    await waitFor(() => expect(within(screen.getByRole("table")).getAllByText("Ẩn")).toHaveLength(3));

    await user.click(screen.getByRole("button", { name: "Sửa test 5" }));
    await user.click(within(await dialog()).getByLabelText("Test ẩn"));
    await user.click(screen.getByRole("button", { name: "Lưu test" }));
    await waitFor(() => expect(within(screen.getByRole("table")).getAllByText("Công khai")).toHaveLength(3));

    await user.click(screen.getByRole("button", { name: "Xóa test 3" }));
    await user.click(within(await dialog()).getByRole("button", { name: "Xóa test" }));
    await waitFor(() => expect(within(screen.getByRole("table")).getAllByRole("row")).toHaveLength(5));
  });

  it("nạp mã mẫu từ tệp tự nhận ra ngôn ngữ; nhánh AI chưa có thì báo đang chờ", async () => {
    const seed = vi.spyOn(api, "addSeedCode").mockRejectedValue(new ApiError(501, "Sẽ có trên nhánh dev/tam."));
    const user = renderAs("lecturer", <ProblemDetailPage problemId="two-sum" />);
    await user.click(await screen.findByRole("button", { name: "Nạp mã mẫu" }));
    const form = within(await dialog());
    await user.upload(form.getByLabelText("Tệp mã nguồn"), new File(["class A {}"], "A.java"));
    await waitFor(() => expect((form.getByLabelText("Mã nguồn") as HTMLTextAreaElement).value).toBe("class A {}"));
    await user.click(form.getByRole("button", { name: "Nạp mã mẫu" }));
    expect(seed).toHaveBeenCalledWith("two-sum", "java", "class A {}");
    expect(await form.findByText("Phần này chưa có trên máy chủ")).toBeTruthy();
  });
});
