import { beforeEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "@/lib/api";
import type { SubmissionResult } from "@/lib/types";
import { renderAs, screen, waitFor, within } from "@/test/render";
import { ProblemWorkspace } from "./problem-workspace";

const router = { replace: vi.fn() };
vi.mock("next/navigation", () => ({ useRouter: () => router, usePathname: () => "/student" }));
vi.mock("@/components/code/code-editor", () => import("@/test/fake-editor"));

const editor = () => screen.findByLabelText("Mã nguồn của bạn") as Promise<HTMLTextAreaElement>;
const graded = (patch: Partial<SubmissionResult>): SubmissionResult => ({
  submission_id: "1",
  status: "AC",
  runtime_ms: 20,
  memory_kb: 2048,
  plagiarism: null,
  ai_feedback: null,
  ...patch,
});

beforeEach(() => {
  Element.prototype.scrollIntoView = vi.fn();
});

describe("Làm bài và nộp bài", () => {
  it("nộp đúng mã nguồn, chờ chấm rồi hiện kết quả từng test", async () => {
    const submit = vi.spyOn(api, "submit").mockResolvedValue({ submission_id: "1", status: "PENDING" });
    vi.spyOn(api, "getSubmission")
      .mockResolvedValueOnce(graded({ status: "PENDING", runtime_ms: null, memory_kb: null }))
      .mockResolvedValue(
        graded({
          status: "WA",
          test_results: [
            { index: 1, is_hidden: false, status: "WA", runtime_ms: 5, memory_kb: 900, input_data: "7\n", expected_output: "YES\nXONG\n", actual_output: "NO\nXONG\n" },
            { index: 2, is_hidden: true, status: "AC", runtime_ms: 6, memory_kb: 900 },
          ],
        }),
      );
    const user = renderAs("student", <ProblemWorkspace problemId="prime-check" />);
    await user.clear(await editor());
    await user.type(await editor(), "print('NO')");
    await user.click(screen.getByRole("button", { name: "Nộp bài" }));

    expect(await screen.findByText("Đang chấm bài của bạn…")).toBeTruthy();
    expect(submit).toHaveBeenCalledWith({ problem_id: "prime-check", language: "python", source_code: "print('NO')" });

    const verdict = await screen.findByRole("region", { name: "Kết quả" }, { timeout: 3000 });
    expect(verdict.textContent).toContain("Đúng 1 trên 2 test.");
    // Chỉ dòng in sai được gạch đỏ
    expect(screen.getByText("NO", { selector: "pre span" }).className).toContain("decoration-pen");
    expect(screen.getAllByText("XONG").every((line) => !line.className.includes("decoration-pen"))).toBe(true);
    expect(screen.getByText("Test ẩn")).toBeTruthy();
  });

  it("lỗi biên dịch thì hiện lời của trình biên dịch và không nói về từng test", async () => {
    vi.spyOn(api, "submit").mockResolvedValue({ submission_id: "1", status: "PENDING" });
    vi.spyOn(api, "getSubmission").mockResolvedValue(
      graded({ status: "CE", runtime_ms: null, memory_kb: null, compile_output: "main.c:4: error: expected ';'" }),
    );
    const user = renderAs("student", <ProblemWorkspace problemId="prime-check" />);
    await editor();
    await user.click(screen.getByRole("button", { name: "Nộp bài" }));
    expect(await screen.findByText(/expected ';'/)).toBeTruthy();
    expect(screen.queryByText(/chưa có kết quả chi tiết/)).toBeNull();
  });

  it("máy chấm chưa trả kết quả từng test thì nói rõ, không tự bịa", async () => {
    vi.spyOn(api, "submit").mockResolvedValue({ submission_id: "1", status: "PENDING" });
    vi.spyOn(api, "getSubmission").mockResolvedValue(graded({ status: "TLE" }));
    const user = renderAs("student", <ProblemWorkspace problemId="prime-check" />);
    await editor();
    await user.click(screen.getByRole("button", { name: "Nộp bài" }));
    expect(await screen.findByText("Bài này chưa có kết quả chi tiết của từng test.")).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Kết quả từng test" })).toBeNull();
  });

  it("nhánh chấm bài chưa gộp (501) thì báo đang chờ và giữ nguyên bài đang viết", async () => {
    vi.spyOn(api, "submit").mockRejectedValue(new ApiError(501, "Sẽ có trên nhánh dev/tuan."));
    const user = renderAs("student", <ProblemWorkspace problemId="prime-check" />);
    await user.clear(await editor());
    await user.type(await editor(), "x = 1");
    await user.click(screen.getByRole("button", { name: "Nộp bài" }));
    expect(await screen.findByText("Phần này chưa có trên máy chủ")).toBeTruthy();
    expect((await editor()).value).toBe("x = 1");
  });

  it("mỗi ngôn ngữ giữ một bài nháp riêng và tự lưu trên máy", async () => {
    const user = renderAs("student", <ProblemWorkspace problemId="prime-check" />);
    await user.clear(await editor());
    await user.type(await editor(), "a = 1");
    await user.selectOptions(screen.getByLabelText("Ngôn ngữ"), "java");
    expect((await editor()).value).toContain("public class Main");
    await user.selectOptions(screen.getByLabelText("Ngôn ngữ"), "python");
    expect((await editor()).value).toBe("a = 1");
    await waitFor(() => expect(localStorage.getItem("codementor.draft.sv-long.prime-check.python")).toBe("a = 1"));
  });

  it("mở lại bài đã nộp để sửa tiếp", async () => {
    renderAs("student", <ProblemWorkspace problemId="two-sum" resumeFrom="bai-long" />);
    await waitFor(async () => expect((await editor()).value).toContain("vi_tri_cuoi = {x: i"));
  });

  it("đề bài chỉ hiện test công khai và cho biết còn bao nhiêu test ẩn", async () => {
    renderAs("student", <ProblemWorkspace problemId="two-sum" />);
    const statement = within(await screen.findByRole("region", { name: "Đề bài" }));
    expect(statement.getAllByRole("heading").map((h) => h.textContent)).toEqual(["Ví dụ 1", "Ví dụ 2"]);
    expect(statement.getByText(/2 test ẩn/)).toBeTruthy();
  });
});
