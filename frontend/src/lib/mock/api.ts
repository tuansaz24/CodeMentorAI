import { ApiError } from "@/lib/api/errors";
import type { CodeMentorApi } from "@/lib/api/contract";
import { tokenStore } from "@/lib/token";
import type {
  AdminUser,
  ClassRoom,
  PlagiarismResult,
  PlagiarismScan,
  Problem,
  StatusCounts,
  SubmissionResult,
  SubmissionSummary,
  TestResult,
  Verdict,
} from "@/lib/types";
import { initialDb, MOCK_FEEDBACK, type MockDb, type MockProblem, type MockSubmission } from "./data";
import scan from "./scan.json";
import { TWO_SUM_REFERENCES, TWO_SUM_WORKS } from "./sources";

/** Đổi số ở cuối mỗi khi sửa dữ liệu mẫu, để thẻ trình duyệt đang mở không giữ dữ liệu cũ. */
const STORAGE_KEY = "codementor.mock.2";
const LATENCY_MS = 220;
const JUDGE_MS = 1800;
/** Kết quả của các lần nộp liên tiếp cho cùng một bài. Chế độ mẫu không chạy mã nguồn. */
const SCRIPT: Verdict[] = ["WA", "TLE", "AC"];

let db: MockDb | null = null;
let counter = 0;

function store(): MockDb {
  if (db) return db;
  try {
    const saved = window.sessionStorage.getItem(STORAGE_KEY);
    if (saved) return (db = JSON.parse(saved) as MockDb);
  } catch {
    // Không đọc được phiên cũ thì dựng lại từ đầu.
  }
  return (db = initialDb());
}

function save(): void {
  try {
    window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(store()));
  } catch {
    // Hết chỗ hoặc bị chặn: dữ liệu mẫu chỉ sống tới khi tải lại trang.
  }
}

/** Đưa dữ liệu mẫu về ban đầu. Dùng trong kiểm thử. */
export function resetMockDb(): void {
  db = initialDb();
  save();
}

const wait = (ms = LATENCY_MS) => new Promise<void>((resolve) => setTimeout(resolve, ms));
const newId = (prefix: string) => `${prefix}-${Date.now().toString(36)}-${counter++}`;
const missing = (what: string) => new ApiError(404, `Không tìm thấy ${what}.`);

function currentUser(): AdminUser {
  const id = tokenStore.get()?.replace(/^mock:/, "");
  const user = store().users.find((u) => u.id === id && !u.is_locked);
  if (!user) throw new ApiError(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn. Hãy đăng nhập lại.");
  return user;
}

function find<T extends { id: string }>(list: T[], id: string, what: string): T {
  const item = list.find((x) => x.id === id);
  if (!item) throw missing(what);
  return item;
}

const publicUser = ({ id, full_name, email, role }: AdminUser) => ({ id, full_name, email, role });
const adminUser = (user: AdminUser): AdminUser => ({ ...publicUser(user), is_locked: user.is_locked });

function classOut(room: MockDb["classes"][number]): ClassRoom {
  const { users, problems, submissions } = store();
  const ids = new Set(problems.filter((p) => p.class_id === room.id).map((p) => p.id));
  return {
    ...room,
    lecturer_name: users.find((u) => u.id === room.lecturer_id)?.full_name ?? "",
    problem_count: ids.size,
    submission_count: submissions.filter((s) => ids.has(s.problem_id)).length,
  };
}

function problemOut(problem: MockProblem): Problem {
  const tests = store().testCases.filter((t) => t.problem_id === problem.id);
  const open = tests.filter((t) => !t.is_hidden);
  return {
    ...problem,
    public_test_count: open.length,
    hidden_test_count: tests.length - open.length,
    sample_tests: open.map(({ id, input_data, expected_output }) => ({ id, input_data, expected_output })),
  };
}

function settle(submission: MockSubmission): MockSubmission {
  if (submission.status === "PENDING" && Date.now() >= submission.ready_at) {
    submission.status = submission.final_status;
    submission.runtime_ms = submission.status === "TLE" ? 1500 : 46;
    submission.memory_kb = 9400;
    save();
  }
  return submission;
}

function submissionOut(submission: MockSubmission): SubmissionSummary {
  const { problems, users } = store();
  const { id, problem_id, user_id, language, status, runtime_ms, memory_kb, created_at } = settle(submission);
  return {
    id,
    problem_id,
    user_id,
    language,
    status,
    runtime_ms,
    memory_kb,
    created_at,
    problem_title: problems.find((p) => p.id === problem_id)?.title ?? "",
    user_name: users.find((u) => u.id === user_id)?.full_name ?? "",
  };
}

/** Dựng bảng kết quả từng test khớp với trạng thái chung: test hỏng là test ẩn đầu tiên. */
function testResults(submission: MockSubmission): TestResult[] | null {
  const { status } = submission;
  if (status === "PENDING" || status === "CE") return null;
  const tests = store().testCases.filter((t) => t.problem_id === submission.problem_id);
  const failing = status === "AC" ? -1 : Math.max(tests.findIndex((t) => t.is_hidden), 0);
  return tests.map((t, i) => {
    const verdict: Verdict = i === failing ? status : "AC";
    return {
      index: i + 1,
      is_hidden: t.is_hidden,
      status: verdict,
      runtime_ms: verdict === "TLE" ? 1500 : 30 + i * 4,
      memory_kb: 9000 + i * 60,
      ...(t.is_hidden ? {} : { input_data: t.input_data, expected_output: t.expected_output, actual_output: t.expected_output }),
    };
  });
}

function count(submissions: MockSubmission[]): StatusCounts {
  const result: StatusCounts = {};
  for (const s of submissions) result[s.status] = (result[s.status] ?? 0) + 1;
  return result;
}

function guardDelete(submissions: number, what: string, force?: boolean): void {
  if (submissions && !force) {
    throw new ApiError(409, `${what} đã có ${submissions} bài nộp của sinh viên. Xóa sẽ mất toàn bộ các bài này.`);
  }
}

/** Kết quả quét bài Two Sum, tính sẵn bằng bộ phân tích AST thật (scripts/mock_scan.py). */
function twoSumScan(): Pick<PlagiarismScan, "entries" | "pairs" | "skipped"> {
  const skipped = new Set(scan.skipped.map((item) => item.submission_id));
  const entries = [
    ...TWO_SUM_WORKS.map((work) => ({ ...work, label: work.student, tier: "same_class" as const })),
    ...TWO_SUM_REFERENCES,
  ].map(({ key, label, language, tier, source }) => ({ submission_id: `bai-${key}`, label, language, tier, source_code: source }));
  return { ...(scan as unknown as Pick<PlagiarismScan, "pairs" | "skipped">), entries: entries.filter((entry) => !skipped.has(entry.submission_id)) };
}

/** Bài giống nhất, lấy từ kết quả quét mẫu. Giống máy chủ thật, sinh viên không nhận được phần này. */
function closestMatch(id: string): PlagiarismResult | null {
  if (currentUser().role === "student") return null;
  const [pair] = twoSumScan()
    .pairs.filter((item) => item.submission_a === id || item.submission_b === id)
    .sort((x, y) => y.similarity - x.similarity);
  if (!pair) return null;
  const other = pair.submission_a === id ? pair.submission_b : pair.submission_a;
  return { max_similarity: pair.similarity, matched_submission_id: other, tier: pair.tier };
}

export const mockApi: CodeMentorApi = {
  async login(email, password) {
    await wait();
    const user = store().users.find((u) => u.email === email.trim().toLowerCase());
    if (!user || user.password !== password || user.is_locked) {
      throw new ApiError(401, "Email hoặc mật khẩu không đúng, hoặc tài khoản đã bị khóa.");
    }
    return { access_token: `mock:${user.id}`, token_type: "bearer", role: user.role, user: publicUser(user) };
  },
  async me() {
    await wait(60);
    return publicUser(currentUser());
  },

  async listClasses() {
    await wait();
    const user = currentUser();
    return store()
      .classes.filter((c) => user.role === "admin" || c.lecturer_id === user.id)
      .map(classOut);
  },
  async getClass(id) {
    await wait();
    return classOut(find(store().classes, id, "lớp học"));
  },
  async createClass(input) {
    await wait();
    const user = currentUser();
    const room = {
      id: newId("lop"),
      name: input.name.trim(),
      semester: input.semester.trim(),
      lecturer_id: input.lecturer_id ?? user.id,
    };
    store().classes.push(room);
    save();
    return classOut(room);
  },
  async updateClass(id, input) {
    await wait();
    const room = Object.assign(find(store().classes, id, "lớp học"), input);
    save();
    return classOut(room);
  },
  async deleteClass(id, force) {
    await wait();
    const data = store();
    guardDelete(classOut(find(data.classes, id, "lớp học")).submission_count, "Lớp", force);
    const ids = new Set(data.problems.filter((p) => p.class_id === id).map((p) => p.id));
    data.classes = data.classes.filter((c) => c.id !== id);
    data.problems = data.problems.filter((p) => !ids.has(p.id));
    data.testCases = data.testCases.filter((t) => !ids.has(t.problem_id));
    data.submissions = data.submissions.filter((s) => !ids.has(s.problem_id));
    save();
  },
  async getClassStats(id) {
    await wait();
    const data = store();
    const problems = data.problems
      .filter((p) => p.class_id === id)
      .map((p) => {
        const list = data.submissions.filter((s) => s.problem_id === p.id);
        return {
          problem_id: p.id,
          title: p.title,
          submissions: list.length,
          status_counts: count(list),
          students_attempted: new Set(list.map((s) => s.user_id)).size,
          students_solved: new Set(list.filter((s) => s.status === "AC").map((s) => s.user_id)).size,
        };
      });
    const ids = new Set(problems.map((p) => p.problem_id));
    const all = data.submissions.filter((s) => ids.has(s.problem_id));
    return {
      class_id: id,
      submissions: all.length,
      students_attempted: new Set(all.map((s) => s.user_id)).size,
      status_counts: count(all),
      problems,
    };
  },

  async listProblems() {
    await wait();
    return store().problems.map(problemOut);
  },
  async listClassProblems(classId) {
    await wait();
    return store()
      .problems.filter((p) => p.class_id === classId)
      .map(problemOut);
  },
  async getProblem(id) {
    await wait();
    const problem = find(store().problems, id, "bài tập");
    const room = find(store().classes, problem.class_id, "lớp học");
    return { ...problemOut(problem), class_name: room.name, semester: room.semester };
  },
  async createProblem(classId, input) {
    await wait();
    const problem = { id: newId("bai-tap"), class_id: classId, ...input };
    store().problems.push(problem);
    save();
    return problemOut(problem);
  },
  async updateProblem(id, input) {
    await wait();
    const problem = Object.assign(find(store().problems, id, "bài tập"), input);
    save();
    return problemOut(problem);
  },
  async deleteProblem(id, force) {
    await wait();
    const data = store();
    find(data.problems, id, "bài tập");
    guardDelete(data.submissions.filter((s) => s.problem_id === id).length, "Bài tập", force);
    data.problems = data.problems.filter((p) => p.id !== id);
    data.testCases = data.testCases.filter((t) => t.problem_id !== id);
    data.submissions = data.submissions.filter((s) => s.problem_id !== id);
    save();
  },

  async listTestCases(problemId) {
    await wait();
    return store()
      .testCases.filter((t) => t.problem_id === problemId)
      .sort((a, b) => Number(a.is_hidden) - Number(b.is_hidden));
  },
  async createTestCase(problemId, input) {
    await wait();
    const item = { id: newId("test"), problem_id: problemId, ...input };
    store().testCases.push(item);
    save();
    return item;
  },
  async updateTestCase(id, input) {
    await wait();
    const item = Object.assign(find(store().testCases, id, "test-case"), input);
    save();
    return { ...item };
  },
  async deleteTestCase(id) {
    await wait();
    const data = store();
    find(data.testCases, id, "test-case");
    data.testCases = data.testCases.filter((t) => t.id !== id);
    save();
  },
  async addSeedCode() {
    await wait();
  },

  async submit(input) {
    await wait();
    const user = currentUser();
    const data = store();
    const earlier = data.submissions.filter((s) => s.problem_id === input.problem_id && s.user_id === user.id).length;
    const submission: MockSubmission = {
      id: newId("bai"),
      user_id: user.id,
      status: "PENDING",
      final_status: SCRIPT[earlier % SCRIPT.length] ?? "AC",
      ready_at: Date.now() + JUDGE_MS,
      runtime_ms: null,
      memory_kb: null,
      created_at: new Date().toISOString(),
      ...input,
    };
    data.submissions.push(submission);
    save();
    return { submission_id: submission.id, status: "PENDING" };
  },
  async getSubmission(id): Promise<SubmissionResult> {
    await wait();
    const submission = settle(find(store().submissions, id, "bài nộp"));
    return {
      submission_id: id,
      status: submission.status,
      runtime_ms: submission.runtime_ms,
      memory_kb: submission.memory_kb,
      plagiarism: submission.status === "PENDING" ? null : closestMatch(id),
      ai_feedback: null,
      test_results: testResults(submission),
      compile_output:
        submission.status === "CE" ? "  File \"main.py\", line 2\n    a = list(map(int, input().split())\n            ^\nSyntaxError: '(' was never closed\n" : null,
    };
  },
  async getAiFeedback(id) {
    await wait(900);
    const { status } = settle(find(store().submissions, id, "bài nộp"));
    if (status === "PENDING") throw new ApiError(409, "Bài đang chờ chấm nên chưa có nhận xét.");
    return MOCK_FEEDBACK[status];
  },
  async listSubmissions(filter = {}) {
    await wait();
    const user = currentUser();
    const { problems, submissions } = store();
    const inClass = new Set(problems.filter((p) => p.class_id === filter.class_id).map((p) => p.id));
    const items = submissions
      .filter((s) => user.role !== "student" || s.user_id === user.id)
      .filter((s) => !filter.problem_id || s.problem_id === filter.problem_id)
      .filter((s) => !filter.class_id || inClass.has(s.problem_id))
      .map(submissionOut)
      .filter((s) => !filter.status || s.status === filter.status)
      .sort((a, b) => b.created_at.localeCompare(a.created_at));
    const offset = filter.offset ?? 0;
    return { total: items.length, items: items.slice(offset, offset + (filter.limit ?? 50)) };
  },
  async getSubmissionSource(id) {
    await wait();
    const submission = find(store().submissions, id, "bài nộp");
    return { ...submissionOut(submission), source_code: submission.source_code };
  },
  async getMyProgress() {
    await wait();
    const user = currentUser();
    const mine = store().submissions.filter((s) => s.user_id === user.id).map(settle);
    return [...new Set(mine.map((s) => s.problem_id))].map((problem_id) => {
      const list = mine.filter((s) => s.problem_id === problem_id);
      const last = list.at(-1)!;
      return {
        problem_id,
        attempts: list.length,
        solved: list.some((s) => s.status === "AC"),
        last_status: last.status,
        last_submitted_at: last.created_at,
      };
    });
  },
  async scanPlagiarism(problemId) {
    await wait(900);
    const { plagiarism_threshold: threshold } = find(store().problems, problemId, "bài tập");
    return { problem_id: problemId, threshold, ...(problemId === "two-sum" ? twoSumScan() : { entries: [], pairs: [], skipped: [] }) };
  },

  async listUsers() {
    await wait();
    return store().users.map(adminUser);
  },
  async createUser(input) {
    await wait();
    const email = input.email.trim().toLowerCase();
    if (store().users.some((u) => u.email === email)) throw new ApiError(409, "Email này đã có tài khoản.");
    const user = { ...input, id: newId("tk"), email, is_locked: false };
    store().users.push(user);
    save();
    return adminUser(user);
  },
  async updateUser(id, patch) {
    await wait();
    const user = find(store().users, id, "tài khoản");
    if (user.id === currentUser().id && (patch.is_locked || (patch.role && patch.role !== user.role))) {
      throw new ApiError(409, "Bạn không thể tự khóa hoặc tự hạ quyền tài khoản đang dùng.");
    }
    Object.assign(user, patch);
    save();
    return adminUser(user);
  },
  async getSandboxConfig() {
    await wait();
    return { ...store().sandbox };
  },
  async updateSandboxConfig(limits) {
    await wait();
    const data = store();
    data.sandbox = { ...limits, updated_at: new Date().toISOString() };
    save();
    return { ...data.sandbox };
  },
  async getLlmQuota() {
    await wait();
    return { ...store().llm };
  },
  async updateLlmQuota({ api_key, ...rest }) {
    await wait();
    const data = store();
    data.llm = {
      ...data.llm,
      ...rest,
      ...(api_key ? { api_key_masked: `****${api_key.slice(-4)}` } : {}),
      updated_at: new Date().toISOString(),
    };
    save();
    return { ...data.llm };
  },
};
