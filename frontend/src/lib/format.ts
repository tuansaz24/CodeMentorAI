import type { Language, Role, Tier, Verdict } from "@/lib/types";

const number = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });
const dateTime = new Intl.DateTimeFormat("vi-VN", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

export const formatNumber = (value: number): string => number.format(value);

export const formatMs = (ms: number | null | undefined): string =>
  ms == null ? "Chưa đo" : ms < 1000 ? `${number.format(ms)} ms` : `${number.format(ms / 1000)} giây`;

export const formatKb = (kb: number | null | undefined): string =>
  kb == null ? "Chưa đo" : kb < 1024 ? `${number.format(kb)} KB` : `${number.format(kb / 1024)} MB`;

/** Phần trăm, làm tròn xuống để 49,6% không hiện thành 50% trong khi chưa chạm ngưỡng 50%. */
export const wholePercent = (ratio: number): number => Math.floor(ratio * 100 + 1e-6);
export const formatPercent = (ratio: number): string => `${wholePercent(ratio)}%`;

/** Backend trả giờ UTC; chuỗi thiếu múi giờ (SQLite khi kiểm thử) cũng được hiểu là UTC. */
export function formatDateTime(iso: string): string {
  const hasZone = /(?:Z|[+-]\d{2}:?\d{2})$/.test(iso);
  return dateTime.format(new Date(hasZone ? iso : `${iso}Z`));
}

export const ROLE_LABEL: Record<Role, string> = {
  admin: "Quản trị viên",
  lecturer: "Giảng viên",
  student: "Sinh viên",
};

export const LANGUAGE_LABEL: Record<Language, string> = {
  python: "Python",
  cpp: "C++",
  c: "C",
  java: "Java",
};

export const TIER_LABEL: Record<Tier, string> = {
  same_class: "Cùng lớp",
  historical: "Khóa trước",
  seed: "Mã mẫu",
};

export const VERDICT_LABEL: Record<Verdict, string> = {
  PENDING: "Đang chờ chấm",
  AC: "Đúng",
  WA: "Sai kết quả",
  TLE: "Quá thời gian",
  MLE: "Quá bộ nhớ",
  RE: "Lỗi khi chạy",
  CE: "Lỗi biên dịch",
};

/** Một câu nói cho sinh viên biết trạng thái đó nghĩa là gì và nên xem lại chỗ nào. */
export const VERDICT_MEANING: Record<Verdict, string> = {
  PENDING: "Bài đã vào hàng đợi. Kết quả sẽ tự hiện ở đây.",
  AC: "Chương trình cho kết quả đúng ở mọi test, trong giới hạn thời gian và bộ nhớ.",
  WA: "Chương trình chạy xong nhưng có test cho kết quả khác đáp án.",
  TLE: "Có test chạy lâu hơn giới hạn thời gian của bài.",
  MLE: "Có test dùng nhiều bộ nhớ hơn giới hạn của bài.",
  RE: "Chương trình dừng giữa chừng khi đang chạy, ví dụ chia cho 0 hoặc truy cập ngoài mảng.",
  CE: "Mã nguồn chưa biên dịch được nên chưa chạy test nào.",
};
