import { beforeEach, describe, expect, it, vi } from "vitest";
import { tokenStore } from "@/lib/token";
import { ApiError } from "./errors";
import { API_URL, httpApi, SESSION_EXPIRED_EVENT } from "./http";

const fetchMock = vi.fn<typeof fetch>();
const reply = (status: number, body?: unknown) =>
  fetchMock.mockResolvedValueOnce(new Response(body === undefined ? null : JSON.stringify(body), { status }));
const failure = (promise: Promise<unknown>) => promise.then(() => null, (error: unknown) => error as ApiError);

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

describe("httpApi", () => {
  it("gửi token, thân JSON và đúng đường dẫn trong hợp đồng", async () => {
    tokenStore.set("jwt-thu");
    reply(200, { id: "1" });
    await httpApi.createClass({ name: "K19", semester: "HK1" });
    const [url, init] = fetchMock.mock.calls[0]!;
    expect(String(url)).toBe(`${API_URL}/api/classes`);
    expect(init?.method).toBe("POST");
    expect(init?.headers).toMatchObject({ Authorization: "Bearer jwt-thu", "Content-Type": "application/json" });
    expect(init?.body).toBe('{"name":"K19","semester":"HK1"}');
  });

  it("bỏ bộ lọc trống khỏi địa chỉ", async () => {
    reply(200, { total: 0, items: [] });
    await httpApi.listSubmissions({ status: "AC", problem_id: undefined, limit: 20 });
    expect(new URL(String(fetchMock.mock.calls[0]![0])).search).toBe("?status=AC&limit=20");
  });

  it("xóa thành công trả 204 không có nội dung", async () => {
    reply(204);
    await expect(httpApi.deleteTestCase("a/b")).resolves.toBeUndefined();
    expect(String(fetchMock.mock.calls[0]![0])).toContain("/api/test-cases/a%2Fb");
  });

  it("đổi lỗi 422 của FastAPI thành lời tiếng Việt theo từng ô", async () => {
    reply(422, {
      detail: [
        { loc: ["body", "title"], type: "string_too_short", msg: "x", ctx: { min_length: 1 } },
        { loc: ["body", "time_limit_ms"], type: "greater_than", msg: "x", ctx: { gt: 0 } },
      ],
    });
    const error = await failure(httpApi.createProblem("1", {} as never));
    expect(error?.kind).toBe("invalid");
    expect(error?.fields).toEqual({ title: "Không được để trống.", time_limit_ms: "Phải lớn hơn 0." });
  });

  it("endpoint chưa cài đặt (501) là 'đang chờ', giữ nguyên lời của máy chủ", async () => {
    reply(501, { detail: "POST /api/submissions sẽ được triển khai ở Giai đoạn 2 trên nhánh dev/tuan." });
    const error = await failure(httpApi.submit({ problem_id: "1", language: "c", source_code: "x" }));
    expect(error?.kind).toBe("pending");
    expect(error?.message).toContain("dev/tuan");
  });

  it("máy chủ tắt thì nói rõ cách xử lý", async () => {
    fetchMock.mockRejectedValueOnce(new TypeError("Failed to fetch"));
    const error = await failure(httpApi.listProblems());
    expect(error?.kind).toBe("network");
    expect(error?.message).toContain("Backend");
  });

  it("lỗi 500 không phải JSON vẫn có lời báo", async () => {
    fetchMock.mockResolvedValueOnce(new Response("<h1>oops</h1>", { status: 500 }));
    expect((await failure(httpApi.listProblems()))?.message).toContain("mã 500");
  });

  it("token hết hạn thì phát sự kiện, sai mật khẩu thì không", async () => {
    const onExpired = vi.fn();
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    reply(401, { detail: "Email hoặc mật khẩu không đúng" });
    await failure(httpApi.login("a@b.c", "x"));
    expect(onExpired).not.toHaveBeenCalled();
    tokenStore.set("het-han");
    reply(401, { detail: "Phiên đăng nhập không hợp lệ" });
    await failure(httpApi.me());
    expect(onExpired).toHaveBeenCalledOnce();
    window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  });
});
