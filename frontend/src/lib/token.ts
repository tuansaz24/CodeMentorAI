const KEY = "codementor.token";

/** Chỉ dùng khi trình duyệt chặn localStorage (chế độ riêng tư): phiên khi đó sống tới lúc đóng tab. */
let memory: string | null = null;

/** Nơi giữ JWT giữa các lần tải trang. Luôn đọc lại từ localStorage để đăng xuất ở một tab có hiệu lực ở mọi tab. */
export const tokenStore = {
  get(): string | null {
    try {
      return window.localStorage.getItem(KEY);
    } catch {
      return memory;
    }
  },
  set(token: string): void {
    try {
      window.localStorage.setItem(KEY, token);
    } catch {
      memory = token;
    }
  },
  clear(): void {
    memory = null;
    try {
      window.localStorage.removeItem(KEY);
    } catch {
      // Không có gì để xóa.
    }
  },
};
