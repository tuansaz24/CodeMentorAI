import type { AdminUser, AiFeedback, ClassRoom, LlmQuota, SandboxConfig, TestCase, Verdict } from "@/lib/types";
import { TWO_SUM_WORKS } from "./sources";

export interface MockProblem {
  id: string;
  class_id: string;
  title: string;
  description: string;
  time_limit_ms: number;
  memory_limit_kb: number;
  plagiarism_threshold: number;
}

export interface MockSubmission {
  id: string;
  problem_id: string;
  user_id: string;
  language: "c" | "cpp" | "java" | "python";
  status: Verdict;
  final_status: Verdict;
  ready_at: number;
  runtime_ms: number | null;
  memory_kb: number | null;
  created_at: string;
  source_code: string;
}

export interface MockDb {
  users: (AdminUser & { password: string })[];
  classes: Omit<ClassRoom, "lecturer_name" | "problem_count" | "submission_count">[];
  problems: MockProblem[];
  testCases: TestCase[];
  submissions: MockSubmission[];
  sandbox: SandboxConfig;
  llm: LlmQuota;
}

const CLASS_ID = "lop-k19";
const LECTURER_ID = "gv-hue";

const test = (problem_id: string, n: number, input_data: string, expected_output: string, is_hidden: boolean): TestCase => ({
  id: `${problem_id}-test-${n}`,
  problem_id,
  input_data,
  expected_output,
  is_hidden,
});

/** Dữ liệu mẫu giống bộ seed của Backend (backend/app/seed_data.py), thêm một số sinh viên đặt ra để minh họa. */
export function initialDb(): MockDb {
  const account = (id: string, full_name: string, email: string, role: AdminUser["role"], password: string) => ({
    id,
    full_name,
    email,
    role,
    password,
    is_locked: false,
  });
  const students = TWO_SUM_WORKS.map((work, i) =>
    account(
      `sv-${work.key}`,
      work.student,
      work.key === "tuan" ? "sv1@codementor.local" : work.key === "long" ? "sv2@codementor.local" : `sv${i + 1}@codementor.local`,
      "student",
      "Student@123",
    ),
  );

  return {
    users: [
      account("admin", "Quản trị viên Hệ thống", "admin@codementor.local", "admin", "Admin@123"),
      account(LECTURER_ID, "ThS. Trần Thị Huệ", "lecturer@codementor.local", "lecturer", "Lecturer@123"),
      ...students,
    ],
    classes: [
      { id: CLASS_ID, name: "Lập trình C++/Python nâng cao - K19", semester: "HK1_2026_2027", lecturer_id: LECTURER_ID },
    ],
    problems: [
      {
        id: "a-plus-b",
        class_id: CLASS_ID,
        title: "Tính tổng hai số nguyên (A + B)",
        description:
          "Cho hai số nguyên A và B (-10^9 <= A, B <= 10^9). Hãy in ra tổng A + B trên một dòng duy nhất.",
        time_limit_ms: 1000,
        memory_limit_kb: 65536,
        plagiarism_threshold: 0.85,
      },
      {
        id: "two-sum",
        class_id: CLASS_ID,
        title: "Two Sum — Tìm cặp chỉ số có tổng bằng K",
        description:
          "Dòng 1 gồm số nguyên dương n (2 <= n <= 10^5) và số nguyên target. Dòng 2 gồm n số nguyên a[0..n-1]. In ra hai chỉ số i j (0 <= i < j < n) sao cho a[i] + a[j] == target.",
        time_limit_ms: 1500,
        memory_limit_kb: 131072,
        plagiarism_threshold: 0.5,
      },
      {
        id: "prime-check",
        class_id: CLASS_ID,
        title: "Kiểm tra số nguyên tố",
        description:
          "Cho số nguyên không âm n (0 <= n <= 10^12). In ra YES nếu n là số nguyên tố, ngược lại in ra NO.",
        time_limit_ms: 1000,
        memory_limit_kb: 65536,
        plagiarism_threshold: 0.8,
      },
    ],
    testCases: [
      test("a-plus-b", 1, "3 5\n", "8\n", false),
      test("a-plus-b", 2, "-10 4\n", "-6\n", false),
      test("a-plus-b", 3, "1000000000 1000000000\n", "2000000000\n", true),
      test("a-plus-b", 4, "0 0\n", "0\n", true),
      test("two-sum", 1, "4 9\n2 7 11 15\n", "0 1\n", false),
      test("two-sum", 2, "3 6\n3 2 4\n", "1 2\n", false),
      test("two-sum", 3, "5 0\n-3 4 3 90 1\n", "0 2\n", true),
      test("two-sum", 4, "2 6\n3 3\n", "0 1\n", true),
      test("prime-check", 1, "7\n", "YES\n", false),
      test("prime-check", 2, "10\n", "NO\n", false),
      test("prime-check", 3, "1\n", "NO\n", true),
      test("prime-check", 4, "999999937\n", "YES\n", true),
    ],
    submissions: TWO_SUM_WORKS.map((work, i) => ({
      id: `bai-${work.key}`,
      problem_id: "two-sum",
      user_id: `sv-${work.key}`,
      language: work.language,
      status: work.status,
      final_status: work.status,
      ready_at: 0,
      runtime_ms: work.status === "CE" ? null : work.status === "TLE" ? 1500 : 38 + i * 3,
      memory_kb: work.status === "CE" ? null : 9100 + i * 140,
      created_at: new Date(Date.UTC(2026, 11, 21, 2, 15 + i * 23)).toISOString(),
      source_code: work.source,
    })),
    sandbox: { cpu_limit: 1, memory_limit_mb: 128, timeout_ms: 2000, pids_limit: 64 },
    llm: { provider: "gemini", model: "gemini-3.5-flash-lite", daily_limit: 500, api_key_masked: "", used_today: 0 },
  };
}

/** Lời phê mẫu cho từng trạng thái, viết theo đúng định dạng JSON Socratic trong hợp đồng. */
export const MOCK_FEEDBACK: Record<Exclude<Verdict, "PENDING">, AiFeedback> = {
  AC: {
    time_complexity: "O(n)",
    space_complexity: "O(n)",
    logic_flaws: [],
    optimization_hint:
      "Bài đã đúng. Nếu bộ nhớ chỉ đủ chứa thêm vài biến, bạn sẽ đổi điều gì, và khi đó thời gian chạy tăng lên bao nhiêu?",
  },
  WA: {
    time_complexity: "O(n^2)",
    space_complexity: "O(1)",
    logic_flaws: [
      "Khi phần tử cần tìm trùng với chính phần tử đang xét, chương trình có thể ghép một vị trí với chính nó.",
      "Thứ tự hai chỉ số in ra chưa được bảo đảm là i < j.",
    ],
    optimization_hint:
      "Hãy chạy tay với dãy 3 2 4 và target 6. Chương trình của bạn ghép vị trí nào với vị trí nào, và đề bài có cho phép không?",
  },
  TLE: {
    time_complexity: "O(n^2)",
    space_complexity: "O(1)",
    logic_flaws: ["Hai vòng lặp lồng nhau phải thử khoảng n²/2 cặp, tức năm tỉ cặp khi n = 10^5."],
    optimization_hint:
      "Với mỗi phần tử, bạn đang tìm lại từ đầu xem số còn thiếu nằm ở đâu. Có cách nào ghi nhớ những số đã đi qua để khỏi phải tìm lại không?",
  },
  MLE: {
    time_complexity: "O(n)",
    space_complexity: "O(n^2)",
    logic_flaws: ["Chương trình lưu mọi cặp trung gian dù mỗi bước chỉ dùng tới một cặp."],
    optimization_hint: "Ở mỗi bước, bạn thật sự cần giữ lại những giá trị nào?",
  },
  RE: {
    time_complexity: "O(n)",
    space_complexity: "O(1)",
    logic_flaws: ["Có lúc chỉ số vượt quá cuối dãy khi không tìm thấy đáp án."],
    optimization_hint: "Vòng lặp của bạn dừng khi nào nếu không có cặp nào thỏa mãn?",
  },
  CE: {
    time_complexity: "O(n^2)",
    space_complexity: "O(n)",
    logic_flaws: ["Có dấu ngoặc mở mà chưa đóng, và một vòng lặp còn thiếu dấu bắt đầu khối lệnh."],
    optimization_hint: "Trình biên dịch báo lỗi ở dòng nào? Hãy đếm lại số dấu ngoặc mở và đóng ngay trước dòng đó.",
  },
};
