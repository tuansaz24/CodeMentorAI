"use client";

import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { SelectField, TextField } from "@/components/ui/field";
import { ApiErrorNotice } from "@/components/ui/notice";
import { useAction } from "@/hooks/use-action";
import { api } from "@/lib/api";
import { ROLE_LABEL } from "@/lib/format";
import type { AdminUser, Role } from "@/lib/types";

interface UserFormProps {
  /** Tài khoản đang sửa; bỏ trống khi thêm mới. */
  user?: AdminUser;
  /** Đang sửa chính mình thì không cho đổi vai trò. */
  isSelf: boolean;
  onClose: () => void;
  onSaved: (user: AdminUser) => void;
}

export function UserForm({ user, isSelf, onClose, onSaved }: UserFormProps) {
  const { busy, error, run } = useAction();
  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [role, setRole] = useState<Role>(user?.role ?? "student");
  const [password, setPassword] = useState("");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const full_name = fullName.trim();
    const result = await run(() =>
      user
        ? api.updateUser(user.id, { full_name, role, ...(password ? { password } : {}) })
        : api.createUser({ full_name, email: email.trim(), role, password }),
    );
    if (result.ok) onSaved(result.value);
  }

  return (
    <Dialog title={user ? "Sửa tài khoản" : "Thêm tài khoản"} onClose={onClose}>
      <form onSubmit={onSubmit} className="space-y-5">
        {error && <ApiErrorNotice error={error} />}
        <TextField
          label="Họ và tên"
          required
          maxLength={120}
          autoComplete="off"
          value={fullName}
          error={error?.fields.full_name}
          onChange={(event) => setFullName(event.target.value)}
        />
        <TextField
          label="Email"
          type="email"
          required
          maxLength={150}
          autoComplete="off"
          disabled={Boolean(user)}
          hint={user ? "Email dùng để đăng nhập nên không đổi được." : undefined}
          value={email}
          error={error?.fields.email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <SelectField
          label="Vai trò"
          value={role}
          disabled={isSelf}
          hint={isSelf ? "Bạn không thể tự đổi vai trò của mình." : undefined}
          error={error?.fields.role}
          onChange={(event) => setRole(event.target.value as Role)}
        >
          {Object.entries(ROLE_LABEL).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </SelectField>
        <TextField
          label={user ? "Mật khẩu mới" : "Mật khẩu"}
          type="password"
          autoComplete="new-password"
          required={!user}
          minLength={8}
          maxLength={72}
          hint={user ? "Để trống nếu không đổi. Mật khẩu mới cần ít nhất 8 ký tự." : "Ít nhất 8 ký tự."}
          value={password}
          error={error?.fields.password}
          onChange={(event) => setPassword(event.target.value)}
        />
        <div className="flex justify-end gap-3">
          <Button onClick={onClose}>Hủy</Button>
          <Button type="submit" variant="primary" busy={busy}>
            {user ? "Lưu tài khoản" : "Thêm tài khoản"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
