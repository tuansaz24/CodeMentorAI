import type {
  AdminUser,
  AiFeedback,
  ClassInput,
  ClassRoom,
  ClassStats,
  Language,
  LlmQuota,
  LlmQuotaInput,
  LoginResult,
  PlagiarismScan,
  Problem,
  ProblemDetail,
  ProblemInput,
  ProblemProgress,
  SandboxConfig,
  SandboxLimits,
  SubmissionAccepted,
  SubmissionFilter,
  SubmissionInput,
  SubmissionPage,
  SubmissionResult,
  SubmissionSource,
  TestCase,
  TestCaseInput,
  User,
  UserInput,
  UserPatch,
} from "@/lib/types";

/**
 * Mọi thao tác mà giao diện cần. Có hai bản cài đặt cùng tuân theo kiểu này:
 *   - http.ts : gọi Backend FastAPI
 *   - mock.ts : dữ liệu mẫu trong trình duyệt, để dựng và kiểm thử giao diện khi Backend chưa sẵn sàng
 */
export interface CodeMentorApi {
  login(email: string, password: string): Promise<LoginResult>;
  me(): Promise<User>;

  listClasses(): Promise<ClassRoom[]>;
  getClass(id: string): Promise<ClassRoom>;
  createClass(input: ClassInput): Promise<ClassRoom>;
  updateClass(id: string, input: ClassInput): Promise<ClassRoom>;
  deleteClass(id: string, force?: boolean): Promise<void>;
  getClassStats(id: string): Promise<ClassStats>;

  listProblems(): Promise<Problem[]>;
  listClassProblems(classId: string): Promise<Problem[]>;
  getProblem(id: string): Promise<ProblemDetail>;
  createProblem(classId: string, input: ProblemInput): Promise<Problem>;
  updateProblem(id: string, input: ProblemInput): Promise<Problem>;
  deleteProblem(id: string, force?: boolean): Promise<void>;

  listTestCases(problemId: string): Promise<TestCase[]>;
  createTestCase(problemId: string, input: TestCaseInput): Promise<TestCase>;
  updateTestCase(id: string, input: TestCaseInput): Promise<TestCase>;
  deleteTestCase(id: string): Promise<void>;
  addSeedCode(problemId: string, language: Language, sourceCode: string): Promise<void>;

  submit(input: SubmissionInput): Promise<SubmissionAccepted>;
  getSubmission(id: string): Promise<SubmissionResult>;
  getAiFeedback(id: string): Promise<AiFeedback>;
  listSubmissions(filter?: SubmissionFilter): Promise<SubmissionPage>;
  getSubmissionSource(id: string): Promise<SubmissionSource>;
  getMyProgress(): Promise<ProblemProgress[]>;
  scanPlagiarism(problemId: string): Promise<PlagiarismScan>;

  listUsers(): Promise<AdminUser[]>;
  createUser(input: UserInput): Promise<AdminUser>;
  updateUser(id: string, patch: UserPatch): Promise<AdminUser>;
  getSandboxConfig(): Promise<SandboxConfig>;
  updateSandboxConfig(limits: SandboxLimits): Promise<SandboxConfig>;
  getLlmQuota(): Promise<LlmQuota>;
  updateLlmQuota(input: LlmQuotaInput): Promise<LlmQuota>;
}
