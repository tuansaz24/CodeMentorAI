import type { Metadata } from "next";
import { LoginForm } from "@/features/auth/login-form";
import { SamplePage } from "@/features/auth/sample-page";

export const metadata: Metadata = { title: "Đăng nhập" };

export default function LoginPage() {
  return (
    <main className="grid min-h-dvh grid-cols-1 lg:grid-cols-[minmax(26rem,2fr)_3fr]">
      <div className="flex items-center justify-center bg-paper px-6 py-12">
        <LoginForm />
      </div>
      <div className="flex items-center justify-center border-t border-rule px-6 py-12 lg:border-t-0 lg:border-l lg:px-12">
        <SamplePage />
      </div>
    </main>
  );
}
