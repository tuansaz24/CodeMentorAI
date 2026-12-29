import path from "node:path";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": path.resolve(import.meta.dirname, "src") } },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
    restoreMocks: true,
    // Test giao diện chạy trên dữ liệu mẫu; lớp gọi API thật có test riêng (src/lib/api/http.test.ts).
    env: { NEXT_PUBLIC_USE_MOCK: "true" },
  },
});
