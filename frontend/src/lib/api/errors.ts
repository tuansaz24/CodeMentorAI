export type ApiErrorKind = "network" | "unauthorized" | "forbidden" | "conflict" | "invalid" | "busy" | "pending" | "server" | "other";

const KIND_BY_STATUS: Record<number, ApiErrorKind> = {
  0: "network",
  401: "unauthorized",
  403: "forbidden",
  409: "conflict",
  422: "invalid",
  429: "busy",
  501: "pending",
  503: "busy",
};

/**
 * Lỗi từ API. `kind = "pending"` là endpoint đã có trong hợp đồng nhưng nhánh phụ trách chưa cài đặt (501);
 * `kind = "busy"` là hết lượt hoặc dịch vụ đang quá tải (429, 503), chờ một lúc rồi thử lại là được.
 */
export class ApiError extends Error {
  readonly status: number;
  readonly kind: ApiErrorKind;
  /** Lỗi theo từng trường, lấy từ phản hồi 422 của FastAPI. */
  readonly fields: Record<string, string>;

  constructor(status: number, message: string, fields: Record<string, string> = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.kind = KIND_BY_STATUS[status] ?? (status >= 500 ? "server" : "other");
    this.fields = fields;
  }
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;
  return new ApiError(500, error instanceof Error ? error.message : "Có lỗi chưa xác định.");
}
