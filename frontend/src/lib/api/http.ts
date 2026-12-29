import { tokenStore } from "@/lib/token";
import type { CodeMentorApi } from "./contract";
import { ApiError } from "./errors";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/+$/, "");

/** Phát ra khi máy chủ từ chối token giữa chừng (hết hạn, tài khoản bị khóa) để giao diện quay về trang đăng nhập. */
export const SESSION_EXPIRED_EVENT = "codementor:session-expired";

interface ValidationIssue {
  loc: (string | number)[];
  type: string;
  ctx?: Record<string, unknown>;
}

/** Lời giải thích tiếng Việt cho các lỗi kiểm tra dữ liệu thường gặp của Pydantic. */
function explainIssue({ type, ctx = {} }: ValidationIssue): string {
  switch (type) {
    case "missing":
      return "Cần điền mục này.";
    case "string_too_short":
      return ctx.min_length === 1 ? "Không được để trống." : `Cần ít nhất ${String(ctx.min_length)} ký tự.`;
    case "string_too_long":
      return `Tối đa ${String(ctx.max_length)} ký tự.`;
    case "string_pattern_mismatch":
      return "Chưa đúng định dạng.";
    case "greater_than":
      return `Phải lớn hơn ${String(ctx.gt)}.`;
    case "greater_than_equal":
      return `Nhỏ nhất là ${String(ctx.ge)}.`;
    case "less_than_equal":
      return `Lớn nhất là ${String(ctx.le)}.`;
    case "int_parsing":
    case "int_type":
    case "int_from_float":
      return "Phải là số nguyên.";
    case "float_parsing":
    case "float_type":
      return "Phải là số.";
    default:
      return "Giá trị chưa hợp lệ.";
  }
}

async function readError(response: Response): Promise<ApiError> {
  const body: unknown = await response.json().catch(() => null);
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return new ApiError(response.status, detail);
  if (Array.isArray(detail)) {
    const fields: Record<string, string> = {};
    for (const issue of detail as ValidationIssue[]) fields[String(issue.loc.at(-1))] ??= explainIssue(issue);
    return new ApiError(response.status, "Có mục chưa hợp lệ. Hãy sửa các mục được đánh dấu.", fields);
  }
  return new ApiError(response.status, `Máy chủ gặp lỗi (mã ${response.status}). Hãy thử lại sau ít phút.`);
}

type Query = Record<string, string | number | boolean | undefined>;

async function request<T>(method: string, path: string, options: { body?: unknown; query?: Query } = {}): Promise<T> {
  const url = new URL(API_URL + path);
  for (const [key, value] of Object.entries(options.query ?? {})) {
    if (value !== undefined) url.searchParams.set(key, String(value));
  }
  const token = tokenStore.get();
  let response: Response;
  try {
    response = await fetch(url, {
      method,
      headers: {
        ...(options.body === undefined ? {} : { "Content-Type": "application/json" }),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    });
  } catch {
    throw new ApiError(0, `Không kết nối được máy chủ ${API_URL}. Hãy kiểm tra Backend đã bật chưa rồi thử lại.`);
  }
  if (!response.ok) {
    const error = await readError(response);
    // Token đã gửi mà bị từ chối thì phiên hỏng; sai mật khẩu ở trang đăng nhập không kèm token nên không vào đây.
    if (error.kind === "unauthorized" && token) window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
    throw error;
  }
  return response.status === 204 ? (undefined as T) : ((await response.json()) as T);
}

const id = encodeURIComponent;

export const httpApi: CodeMentorApi = {
  login: (email, password) => request("POST", "/api/auth/login", { body: { email, password } }),
  me: () => request("GET", "/api/auth/me"),

  listClasses: () => request("GET", "/api/classes"),
  getClass: (classId) => request("GET", `/api/classes/${id(classId)}`),
  createClass: (input) => request("POST", "/api/classes", { body: input }),
  updateClass: (classId, input) => request("PUT", `/api/classes/${id(classId)}`, { body: input }),
  deleteClass: (classId, force) => request("DELETE", `/api/classes/${id(classId)}`, { query: { force } }),
  getClassStats: (classId) => request("GET", `/api/classes/${id(classId)}/stats`),

  listProblems: () => request("GET", "/api/problems"),
  listClassProblems: (classId) => request("GET", `/api/classes/${id(classId)}/problems`),
  getProblem: (problemId) => request("GET", `/api/problems/${id(problemId)}`),
  createProblem: (classId, input) => request("POST", `/api/classes/${id(classId)}/problems`, { body: input }),
  updateProblem: (problemId, input) => request("PUT", `/api/problems/${id(problemId)}`, { body: input }),
  deleteProblem: (problemId, force) => request("DELETE", `/api/problems/${id(problemId)}`, { query: { force } }),

  listTestCases: (problemId) => request("GET", `/api/problems/${id(problemId)}/test-cases`),
  createTestCase: (problemId, input) => request("POST", `/api/problems/${id(problemId)}/test-cases`, { body: input }),
  updateTestCase: (testId, input) => request("PUT", `/api/test-cases/${id(testId)}`, { body: input }),
  deleteTestCase: (testId) => request("DELETE", `/api/test-cases/${id(testId)}`),
  addSeedCode: (problemId, language, source_code) =>
    request("POST", `/api/problems/${id(problemId)}/seed-code`, { body: { language, source_code } }),

  submit: (input) => request("POST", "/api/submissions", { body: input }),
  getSubmission: (submissionId) => request("GET", `/api/submissions/${id(submissionId)}`),
  getAiFeedback: (submissionId) => request("GET", `/api/submissions/${id(submissionId)}/ai-feedback`),
  listSubmissions: (filter = {}) => request("GET", "/api/submissions", { query: { ...filter } }),
  getSubmissionSource: (submissionId) => request("GET", `/api/submissions/${id(submissionId)}/source`),
  getMyProgress: () => request("GET", "/api/me/progress"),
  scanPlagiarism: (problemId) => request("POST", `/api/problems/${id(problemId)}/plagiarism/scan`),

  listUsers: () => request("GET", "/api/admin/users"),
  createUser: (input) => request("POST", "/api/admin/users", { body: input }),
  updateUser: (userId, patch) => request("PUT", `/api/admin/users/${id(userId)}`, { body: patch }),
  getSandboxConfig: () => request("GET", "/api/admin/sandbox-config"),
  updateSandboxConfig: (config) => request("PUT", "/api/admin/sandbox-config", { body: config }),
  getLlmQuota: () => request("GET", "/api/admin/llm-quota"),
  updateLlmQuota: (input) => request("PUT", "/api/admin/llm-quota", { body: input }),
};
