import { mockApi } from "@/lib/mock/api";
import type { CodeMentorApi } from "./contract";

export const USE_MOCK = true;
export const api: CodeMentorApi = mockApi;

export { ApiError, toApiError } from "./errors";
