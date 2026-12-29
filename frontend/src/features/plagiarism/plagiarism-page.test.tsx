import { beforeEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "@/lib/api";
import { dialog, renderAs, screen, waitFor, within } from "@/test/render";
import { PlagiarismPage } from "./plagiarism-page";

let query = "";
vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: vi.fn() }),
  usePathname: () => "/lecturer/plagiarism",
  useSearchParams: () => new URLSearchParams(query),
}));
vi.mock("@/components/code/code-editor", () => import("@/test/fake-editor"));

beforeEach(() => {
  query = "";
  vi.restoreAllMocks();
});

async function scanTwoSum() {
  query = "problem=two-sum";
  const user = renderAs("lecturer", <PlagiarismPage />);
  await user.click(await screen.findByRole("button", { name: "Quét đạo văn" }));
  const grid = await screen.findByRole("grid", {}, { timeout: 3000 });
  return { user, grid };
}

describe("Đối chiếu mã nguồn", () => {
  it("phải chọn bài tập rồi mới quét được", async () => {
    const user = renderAs("lecturer", <PlagiarismPage />);
    const start = await screen.findByRole("button", { name: "Quét đạo văn" });
    expect(start).toHaveProperty("disabled", true);
    await user.selectOptions(screen.getByLabelText("Bài tập"), "prime-check");
    await user.click(start);
    expect(await screen.findByText("Chưa đủ bài để so", {}, { timeout: 3000 })).toBeTruthy();
  });

  it("hiện ma trận, cặp vượt ngưỡng và bài không so được", async () => {
    const { grid } = await scanTwoSum();
    expect(screen.getByRole("status").textContent).toBe(
      "Đã so 9 bài trong lớp, 1 bài khóa trước và 1 mã mẫu. Có 5 cặp giống nhau từ 50% trở lên.",
    );
    expect(within(grid).getAllByRole("row")).toHaveLength(10);
    expect(within(grid).getByRole("button", { name: "Đỗ Khánh Linh và Khóa trước 1 giống nhau 96%, vượt ngưỡng" })).toBeTruthy();
    // Cặp giống nhau nhất đứng đầu danh sách cần xem
    const list = screen.getByRole("heading", { name: "Cặp cần xem" }).parentElement!;
    expect(within(list).getAllByRole("button")[0]!.textContent).toBe("96%Đỗ Khánh LinhKhóa trước 1");
    expect(screen.getByText("Vương Hải Nam:").parentElement!.textContent).toContain("lỗi biên dịch");
  });

  it("bấm một ô thì mở hai bài cạnh nhau và tô dòng trùng", async () => {
    const { user, grid } = await scanTwoSum();
    await user.click(within(grid).getByRole("button", { name: /^Lê Thu Hà và Nguyễn Minh An giống nhau/ }));
    const box = await dialog();
    expect(within(box).getByRole("heading", { level: 2 }).textContent).toBe("Lê Thu Hà và Nguyễn Minh An");
    const left = within(box).getByLabelText<HTMLTextAreaElement>("Mã nguồn của Lê Thu Hà");
    expect(left.value).toContain("def tim_hai_so");
    expect(left.dataset.marked).toMatch(/^\d+(,\d+)+$/);
    expect(within(box).getByLabelText<HTMLTextAreaElement>("Mã nguồn của Nguyễn Minh An").value).toContain("def solve");
    expect(within(box).getAllByRole("link", { name: /Mở bài nộp/ })[0]!.getAttribute("href")).toBe("/lecturer/submissions/bai-ha");
    await user.click(within(box).getByRole("button", { name: "Đóng" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  it("bài khóa trước giữ ẩn danh, không có đường dẫn tới bài nộp", async () => {
    const { user, grid } = await scanTwoSum();
    await user.click(within(grid).getByRole("button", { name: /^Đỗ Khánh Linh và Khóa trước 1/ }));
    const other = within(await dialog()).getByRole("region", { name: "Khóa trước 1" });
    expect(other.textContent).toContain("đã ẩn danh");
    expect(within(other).queryByRole("link")).toBeNull();
  });

  it("đi giữa các ô bằng phím mũi tên, bỏ qua ô trống trên đường chéo", async () => {
    const { user, grid } = await scanTwoSum();
    const cells = within(grid).getAllByRole("button");
    expect(cells.filter((cell) => cell.tabIndex === 0)).toHaveLength(1);
    cells[0]!.focus();
    expect(cells[0]!.dataset.cell).toBe("0:1");
    await user.keyboard("{ArrowDown}");
    expect(document.activeElement).toHaveProperty("dataset.cell", "2:1");
    await user.keyboard("{ArrowLeft}");
    expect(document.activeElement).toHaveProperty("dataset.cell", "2:0");
    await user.keyboard("{ArrowLeft}");
    expect(document.activeElement).toHaveProperty("dataset.cell", "2:0");
    expect(grid.querySelectorAll('[tabindex="0"]')).toHaveLength(1);
  });

  it("đổi bài tập thì bỏ kết quả của bài cũ", async () => {
    const { user } = await scanTwoSum();
    await user.selectOptions(screen.getByLabelText("Bài tập"), "a-plus-b");
    expect(screen.queryByRole("grid")).toBeNull();
  });

  it("máy chủ chưa có phần quét thì nói rõ là đang chờ", async () => {
    vi.spyOn(api, "scanPlagiarism").mockRejectedValue(new ApiError(501, "Sẽ có trên nhánh dev/tam."));
    query = "problem=two-sum";
    const user = renderAs("lecturer", <PlagiarismPage />);
    await user.click(await screen.findByRole("button", { name: "Quét đạo văn" }));
    expect(await screen.findByText("Phần này chưa có trên máy chủ")).toBeTruthy();
  });
});
