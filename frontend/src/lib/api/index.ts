import { mockApi } from "@/lib/mock/api";
import type { CodeMentorApi } from "./contract";
import { httpApi } from "./http";

/** Bật bằng NEXT_PUBLIC_USE_MOCK=true trong .env.local khi muốn dựng giao diện mà không cần Backend. */
export const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK === "true";

export const api: CodeMentorApi = USE_MOCK ? mockApi : httpApi;

export { ApiError, toApiError } from "./errors";
