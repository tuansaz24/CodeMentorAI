// Kiểu dữ liệu theo hợp đồng API (Bảng 2.14, docs/API_CONTRACT.md). UUID và thời gian đi qua JSON là chuỗi.

export type Role = "admin" | "lecturer" | "student";
export type Language = "c" | "cpp" | "java" | "python";
export type Verdict = "PENDING" | "AC" | "WA" | "TLE" | "MLE" | "CE" | "RE";
export type Tier = "same_class" | "historical" | "seed";
export type LlmProvider = "gemini" | "ollama";

// --- Tài khoản ---
export interface User {
  id: string;
  full_name: string;
  email: string;
  role: Role;
}

export interface LoginResult {
  access_token: string;
  token_type: string;
  role: Role;
  user: User;
}

export interface AdminUser extends User {
  is_locked: boolean;
}

export interface UserInput {
  full_name: string;
  email: string;
  password: string;
  role: Role;
}

export type UserPatch = Partial<{ full_name: string; role: Role; is_locked: boolean; password: string }>;

// --- Lớp học, bài tập, test-case ---
export interface ClassRoom {
  id: string;
  name: string;
  semester: string;
  lecturer_id: string;
  lecturer_name: string;
  problem_count: number;
  submission_count: number;
}

export interface ClassInput {
  name: string;
  semester: string;
  lecturer_id?: string;
}

export interface SampleTest {
  id: string;
  input_data: string;
  expected_output: string;
}

export interface Problem {
  id: string;
  class_id: string;
  title: string;
  description: string;
  time_limit_ms: number;
  memory_limit_kb: number;
  plagiarism_threshold: number;
  public_test_count: number;
  hidden_test_count: number;
  sample_tests: SampleTest[];
}

export interface ProblemDetail extends Problem {
  class_name: string;
  semester: string;
}

export interface ProblemInput {
  title: string;
  description: string;
  time_limit_ms: number;
  memory_limit_kb: number;
  plagiarism_threshold: number;
}

export interface TestCase extends SampleTest {
  problem_id: string;
  is_hidden: boolean;
}

export interface TestCaseInput {
  input_data: string;
  expected_output: string;
  is_hidden: boolean;
}

export type StatusCounts = Partial<Record<Verdict, number>>;

export interface ProblemStats {
  problem_id: string;
  title: string;
  submissions: number;
  status_counts: StatusCounts;
  students_attempted: number;
  students_solved: number;
}

export interface ClassStats {
  class_id: string;
  submissions: number;
  students_attempted: number;
  status_counts: StatusCounts;
  problems: ProblemStats[];
}

// --- Bài nộp ---
export interface SubmissionInput {
  problem_id: string;
  language: Language;
  source_code: string;
}

export interface SubmissionAccepted {
  submission_id: string;
  status: Verdict;
}

export interface PlagiarismResult {
  max_similarity: number;
  matched_submission_id: string | null;
  tier: Tier | null;
}

export interface AiFeedback {
  time_complexity: string;
  space_complexity: string;
  logic_flaws: string[];
  optimization_hint: string;
}

/**
 * Kết quả của từng test-case. Hợp đồng hiện tại chưa có phần này (xem mục "Đề xuất bổ sung" trong
 * docs/API_CONTRACT.md); giao diện hiện bảng chi tiết khi máy chấm trả về và báo rõ khi chưa có.
 * Test ẩn chỉ có trạng thái, không kèm dữ liệu.
 */
export interface TestResult {
  index: number;
  is_hidden: boolean;
  status: Verdict;
  runtime_ms: number | null;
  memory_kb: number | null;
  input_data?: string | null;
  expected_output?: string | null;
  actual_output?: string | null;
}

export interface SubmissionResult {
  submission_id: string;
  status: Verdict;
  runtime_ms: number | null;
  memory_kb: number | null;
  plagiarism: PlagiarismResult | null;
  ai_feedback: AiFeedback | null;
  test_results?: TestResult[] | null;
  compile_output?: string | null;
}

export interface SubmissionSummary {
  id: string;
  problem_id: string;
  problem_title: string;
  user_id: string;
  user_name: string;
  language: Language;
  status: Verdict;
  runtime_ms: number | null;
  memory_kb: number | null;
  created_at: string;
}

export interface SubmissionSource extends SubmissionSummary {
  source_code: string;
}

export interface SubmissionFilter {
  problem_id?: string;
  class_id?: string;
  status?: Verdict;
  limit?: number;
  offset?: number;
}

export interface SubmissionPage {
  total: number;
  items: SubmissionSummary[];
}

export interface ProblemProgress {
  problem_id: string;
  attempts: number;
  solved: boolean;
  last_status: Verdict;
  last_submitted_at: string;
}

// --- Đạo văn ---
/** Cặp dòng khớp nhau: [dòng trong bài A, dòng trong bài B], đánh số từ 1. */
export type LinePair = [number, number];

export interface PlagiarismPair {
  submission_a: string;
  submission_b: string;
  similarity: number;
  tier: Tier;
  matched_lines: LinePair[];
}

/** Một bài trong lần quét. Bài khóa trước và mã mẫu chỉ có nhãn ẩn danh, không kèm tên người nộp. */
export interface ScanEntry {
  submission_id: string;
  label: string;
  language: Language;
  tier: Tier;
  source_code: string;
}

/** Bài không so được: lỗi biên dịch hoặc quá ngắn. */
export interface SkippedEntry {
  submission_id: string;
  label: string;
  reason: string;
}

export interface PlagiarismScan {
  problem_id: string;
  threshold: number;
  entries: ScanEntry[];
  pairs: PlagiarismPair[];
  skipped: SkippedEntry[];
}

// --- Cấu hình hệ thống ---
export interface SandboxLimits {
  cpu_limit: number;
  memory_limit_mb: number;
  timeout_ms: number;
  pids_limit: number;
}

export interface SandboxConfig extends SandboxLimits {
  /** Lần cuối quản trị viên lưu cấu hình. Chưa lưu lần nào thì máy chủ dùng giá trị trong tệp .env. */
  updated_at?: string | null;
}

export interface LlmQuota {
  provider: LlmProvider;
  model: string;
  daily_limit: number;
  /** Khóa đã che bớt do máy chủ trả về, chỉ để nhận ra khóa nào đang dùng. */
  api_key_masked: string;
  /** Số lượt đã gọi trong ngày, nếu máy chủ có thống kê. */
  used_today?: number | null;
  /** Lần cuối quản trị viên lưu cấu hình. Chưa lưu lần nào thì máy chủ dùng giá trị trong tệp .env. */
  updated_at?: string | null;
}

export interface LlmQuotaInput {
  provider: LlmProvider;
  model: string;
  daily_limit: number;
  /** Khóa mới. Bỏ trống nghĩa là giữ nguyên khóa đang dùng. */
  api_key?: string;
}
