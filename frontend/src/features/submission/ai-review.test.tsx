import { beforeEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "@/lib/api";
import type { AiFeedback } from "@/lib/types";
import { renderAs, screen } from "@/test/render";
import { AiReview } from "./ai-review";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn() }), usePathname: () => "/student" }));

const feedback: AiFeedback = {
  time_complexity: "O(n^2)",
  space_complexity: "O(1)",
  logic_flaws: ["Hai vòng lặp lồng nhau."],
  optimization_hint: "Có cách nào khỏi phải tìm lại từ đầu không?",
};

beforeEach(() => void vi.restoreAllMocks());

describe("Nhận xét của AI", () => {
  it("chỉ gọi AI khi bấm nút, rồi hiện đủ độ phức tạp, chỗ cần xem và câu gợi mở", async () => {
    const ask = vi.spyOn(api, "getAiFeedback").mockResolvedValue(feedback);
    const user = renderAs("student", <AiReview submissionId="bai-1" initial={null} />);
    const button = await screen.findByRole("button", { name: "Xem nhận xét AI" });
    expect(ask).not.toHaveBeenCalled();
    await user.click(button);
    expect(ask).toHaveBeenCalledWith("bai-1");
    const card = await screen.findByRole("region", { name: "Nhận xét của AI" });
    expect(card.querySelector("sup")!.textContent).toBe("2");
    expect(card.textContent).not.toContain("^");
    expect(card.textContent).toContain("Hai vòng lặp lồng nhau.");
    expect(card.textContent).toContain("Có cách nào khỏi phải tìm lại từ đầu không?");
    expect(card.textContent).toContain("có thể sai");
  });

  it("đã có nhận xét thì hiện luôn, không gọi lại", async () => {
    const ask = vi.spyOn(api, "getAiFeedback");
    renderAs("student", <AiReview submissionId="bai-1" initial={{ ...feedback, logic_flaws: [] }} />);
    expect(await screen.findByRole("region", { name: "Nhận xét của AI" })).toBeTruthy();
    expect(screen.queryByText("Chỗ nên xem lại")).toBeNull();
    expect(ask).not.toHaveBeenCalled();
  });

  it("hết lượt hoặc AI quá tải thì báo chờ chứ không báo hỏng, và cho thử lại", async () => {
    const ask = vi.spyOn(api, "getAiFeedback").mockRejectedValueOnce(new ApiError(503, "AI đang quá tải. Hãy thử lại sau ít phút."));
    const user = renderAs("student", <AiReview submissionId="bai-1" initial={null} />);
    await user.click(await screen.findByRole("button", { name: "Xem nhận xét AI" }));
    expect((await screen.findByText("AI đang quá tải. Hãy thử lại sau ít phút.")).closest("[role=status]")).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
    ask.mockResolvedValueOnce(feedback);
    await user.click(screen.getByRole("button", { name: "Thử lại" }));
    expect(await screen.findByRole("region", { name: "Nhận xét của AI" })).toBeTruthy();
  });
});
