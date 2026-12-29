import { beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "@/lib/api";
import { renderAs, screen, waitFor, within } from "@/test/render";
import { SubmissionDetail } from "./submission-detail";
import { SubmissionTable } from "./submission-table";

const router = { replace: vi.fn() };
let query = "";
vi.mock("next/navigation", () => ({
  useRouter: () => router,
  usePathname: () => "/lecturer/submissions",
  useSearchParams: () => new URLSearchParams(query),
}));
vi.mock("@/components/code/code-editor", () => import("@/test/fake-editor"));

const rows = async () => within(await screen.findByRole("table")).getAllByRole("row").slice(1);

beforeEach(() => {
  query = "";
});

describe("Danh sách bài nộp", () => {
  it("giảng viên thấy cả lớp, lọc được theo kết quả", async () => {
    const user = renderAs("lecturer", <SubmissionTable title="Bài nộp" basePath="/lecturer/submissions" showStudent emptyHint="" />);
    expect(await rows()).toHaveLength(11);
    await user.selectOptions(screen.getByLabelText("Kết quả"), "Quá thời gian");
    await waitFor(async () => expect(await rows()).toHaveLength(2));
    await user.selectOptions(screen.getByLabelText("Kết quả"), "Quá bộ nhớ");
    expect(await screen.findByText("Không có bài nào khớp")).toBeTruthy();
  });

  it("mở từ trang bài tập thì lọc sẵn theo bài đó", async () => {
    query = "problem=a-plus-b";
    renderAs("lecturer", <SubmissionTable title="Bài nộp" basePath="/lecturer/submissions" showStudent emptyHint="" />);
    expect(await screen.findByText("Không có bài nào khớp")).toBeTruthy();
  });

  it("sinh viên chỉ thấy bài của mình", async () => {
    renderAs("student", <SubmissionTable title="Bài đã nộp" basePath="/student/submissions" emptyHint="" />);
    expect(await rows()).toHaveLength(1);
  });

  it("chuyển trang và quay về trang đầu khi đổi bộ lọc", async () => {
    localStorage.setItem("codementor.token", "mock:gv-hue");
    const { items } = await api.listSubmissions({ limit: 1 });
    const list = vi.spyOn(api, "listSubmissions").mockResolvedValue({ total: 45, items });
    const user = renderAs("lecturer", <SubmissionTable title="Bài nộp" basePath="/lecturer/submissions" showStudent emptyHint="" />);
    await user.click(await screen.findByRole("button", { name: "Trang sau" }));
    await screen.findByText("Trang 2 trên 3");
    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ offset: 20 }));
    await user.selectOptions(screen.getByLabelText("Kết quả"), "Đúng");
    await screen.findByText("Trang 1 trên 3");
    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ offset: 0, status: "AC" }));
  });
});

describe("Chi tiết bài nộp", () => {
  it("chủ bài có nút sửa và nộp lại", async () => {
    renderAs("student", <SubmissionDetail submissionId="bai-long" basePath="/student/submissions" />);
    const link = await screen.findByRole("link", { name: "Sửa và nộp lại" });
    expect(link.getAttribute("href")).toBe("/student/problems/two-sum?from=bai-long");
  });

  it("giảng viên thấy tên sinh viên, mã nguồn chỉ đọc và không có nút nộp lại", async () => {
    renderAs("lecturer", <SubmissionDetail submissionId="bai-long" basePath="/lecturer/submissions" />);
    expect(await screen.findByText(/Trần Đức Long nộp lúc/)).toBeTruthy();
    expect((screen.getByLabelText("Mã nguồn đã nộp") as HTMLTextAreaElement).readOnly).toBe(true);
    expect(screen.queryByRole("link", { name: "Sửa và nộp lại" })).toBeNull();
  });
});
