"use client";

import { Eye, EyeOff } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { Wordmark } from "@/components/logo";
import { Button, IconButton } from "@/components/ui/button";
import { TextField } from "@/components/ui/field";
import { Notice } from "@/components/ui/notice";
import { useAction } from "@/hooks/use-action";
import { USE_MOCK } from "@/lib/api";
import { HOME_BY_ROLE, safeNext, useSession } from "@/lib/session";

const SAMPLE_ACCOUNTS = [
  { label: "Sinh viên", email: "sv2@codementor.local", password: "Student@123" },
  { label: "Giảng viên", email: "lecturer@codementor.local", password: "Lecturer@123" },
  { label: "Quản trị viên", email: "admin@codementor.local", password: "Admin@123" },
];

export function LoginForm() {
  const { state, login } = useSession();
  const router = useRouter();
  const { busy, error, run } = useAction();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [visible, setVisible] = useState(false);
  const user = state.status === "ready" ? state.user : null;

  useEffect(() => {
    if (!user) return;
    const next = safeNext(new URLSearchParams(window.location.search).get("next"));
    router.replace(next ?? HOME_BY_ROLE[user.role]);
  }, [user, router]);

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void run(() => login(email, password));
  }

  return (
    <div className="w-full max-w-sm">
      <Wordmark />
      <h1 className="mt-10 text-2xl font-bold tracking-[-0.015em]">Đăng nhập</h1>
      <p className="mt-1 text-ink-soft">Dùng email mà nhà trường đã cấp cho bạn trong hệ thống.</p>

      <form onSubmit={onSubmit} className="mt-6 space-y-5">
        {error && (
          <Notice tone="error">
            {error.message}
          </Notice>
        )}
        <TextField
          label="Email"
          type="email"
          name="email"
          autoComplete="username"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <div className="relative">
          <TextField
            label="Mật khẩu"
            type={visible ? "text" : "password"}
            name="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          <IconButton
            label={visible ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
            className="absolute right-0.5 bottom-0.5"
            onClick={() => setVisible((value) => !value)}
          >
            {visible ? <EyeOff aria-hidden className="size-5" /> : <Eye aria-hidden className="size-5" />}
          </IconButton>
        </div>
        <Button type="submit" variant="primary" busy={busy} className="w-full">
          Đăng nhập
        </Button>
      </form>

      {USE_MOCK && (
        <div className="mt-8 border-t border-rule pt-5">
          <p className="text-ink-soft">Đang dùng dữ liệu mẫu. Chọn một tài khoản để điền sẵn:</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {SAMPLE_ACCOUNTS.map((account) => (
              <Button
                key={account.email}
                size="sm"
                onClick={() => {
                  setEmail(account.email);
                  setPassword(account.password);
                }}
              >
                {account.label}
              </Button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
