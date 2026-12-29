"use client";

import { Lock, LockOpen, Pencil, UserPlus } from "lucide-react";
import { useState } from "react";
import { Button, IconButton } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/dialog";
import { SelectField, TextField } from "@/components/ui/field";
import { ApiErrorNotice } from "@/components/ui/notice";
import { EmptyState, LoadingRows, PageHeader } from "@/components/ui/page";
import { Table, Td, Th, Tr } from "@/components/ui/table";
import { useToast } from "@/components/ui/toast";
import { useAction } from "@/hooks/use-action";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { ROLE_LABEL } from "@/lib/format";
import { searchable } from "@/lib/search";
import { useUser } from "@/lib/session";
import type { AdminUser, Role } from "@/lib/types";
import { UserForm } from "./user-form";

type Open = { kind: "create" } | { kind: "edit" | "lock"; user: AdminUser } | null;

export function UserList() {
  const me = useUser();
  const { data, error, loading, reload } = useResource("users", api.listUsers);
  const [query, setQuery] = useState("");
  const [role, setRole] = useState<Role | "">("");
  const [open, setOpen] = useState<Open>(null);
  const notify = useToast();

  const needle = searchable(query);
  const shown = (data ?? []).filter(
    (user) => (!role || user.role === role) && searchable(`${user.full_name} ${user.email}`).includes(needle),
  );

  function finish(message: string) {
    setOpen(null);
    notify(message);
    reload();
  }

  return (
    <>
      <PageHeader
        title="Tài khoản"
        description={data && `${data.length} tài khoản trong hệ thống.`}
        actions={
          <Button variant="primary" icon={<UserPlus aria-hidden className="size-4" />} onClick={() => setOpen({ kind: "create" })}>
            Thêm tài khoản
          </Button>
        }
      />
      {loading && <LoadingRows label="Đang tải danh sách tài khoản" />}
      {error && <ApiErrorNotice error={error} onRetry={reload} />}
      {data && (
        <>
          <div className="mb-4 flex flex-wrap gap-4">
            <TextField
              label="Tìm theo tên hoặc email"
              type="search"
              className="min-w-64 flex-1"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
            <SelectField label="Vai trò" value={role} onChange={(event) => setRole(event.target.value as Role | "")}>
              <option value="">Tất cả</option>
              {Object.entries(ROLE_LABEL).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </SelectField>
          </div>
          {shown.length === 0 ? (
            <EmptyState title="Không có tài khoản nào khớp">Thử bớt chữ trong ô tìm, hoặc chọn vai trò Tất cả.</EmptyState>
          ) : (
            <Table label="Danh sách tài khoản">
              <thead>
                <tr>
                  <Th>Họ và tên</Th>
                  <Th>Email</Th>
                  <Th>Vai trò</Th>
                  <Th>Tình trạng</Th>
                  <Th>
                    <span className="sr-only">Thao tác</span>
                  </Th>
                </tr>
              </thead>
              <tbody>
                {shown.map((user) => (
                  <Tr key={user.id}>
                    <Td className="font-semibold whitespace-nowrap">
                      {user.full_name}
                      {user.id === me.id && <span className="font-normal text-ink-soft"> (bạn)</span>}
                    </Td>
                    <Td>{user.email}</Td>
                    <Td className="whitespace-nowrap">{ROLE_LABEL[user.role]}</Td>
                    <Td className="whitespace-nowrap">
                      {user.is_locked ? (
                        <span className="inline-flex items-center gap-1.5 font-medium text-pen">
                          <Lock aria-hidden className="size-4" />
                          Đã khóa
                        </span>
                      ) : (
                        "Đang dùng"
                      )}
                    </Td>
                    <Td className="py-1.5">
                      <div className="flex justify-end">
                        <IconButton label={`Sửa tài khoản ${user.full_name}`} onClick={() => setOpen({ kind: "edit", user })}>
                          <Pencil aria-hidden className="size-[1.125rem]" />
                        </IconButton>
                        {user.id !== me.id && (
                          <IconButton
                            label={`${user.is_locked ? "Mở khóa" : "Khóa"} tài khoản ${user.full_name}`}
                            onClick={() => setOpen({ kind: "lock", user })}
                          >
                            {user.is_locked ? (
                              <LockOpen aria-hidden className="size-[1.125rem]" />
                            ) : (
                              <Lock aria-hidden className="size-[1.125rem]" />
                            )}
                          </IconButton>
                        )}
                      </div>
                    </Td>
                  </Tr>
                ))}
              </tbody>
            </Table>
          )}
        </>
      )}

      {(open?.kind === "create" || open?.kind === "edit") && (
        <UserForm
          user={open.kind === "edit" ? open.user : undefined}
          isSelf={open.kind === "edit" && open.user.id === me.id}
          onClose={() => setOpen(null)}
          onSaved={(user) => finish(open.kind === "edit" ? `Đã lưu tài khoản ${user.full_name}.` : `Đã thêm tài khoản ${user.full_name}.`)}
        />
      )}
      {open?.kind === "lock" && (
        <ToggleLock
          user={open.user}
          onClose={() => setOpen(null)}
          onDone={() => finish(open.user.is_locked ? `Đã mở khóa ${open.user.full_name}.` : `Đã khóa ${open.user.full_name}.`)}
        />
      )}
    </>
  );
}

function ToggleLock({ user, onClose, onDone }: { user: AdminUser; onClose: () => void; onDone: () => void }) {
  const { busy, error, run } = useAction();
  return (
    <ConfirmDialog
      title={user.is_locked ? "Mở khóa tài khoản này?" : "Khóa tài khoản này?"}
      confirmLabel={user.is_locked ? "Mở khóa" : "Khóa tài khoản"}
      busy={busy}
      onClose={onClose}
      onConfirm={async () => {
        if ((await run(() => api.updateUser(user.id, { is_locked: !user.is_locked }))).ok) onDone();
      }}
    >
      {error && <ApiErrorNotice error={error} />}
      <p>
        {user.is_locked
          ? `${user.full_name} sẽ đăng nhập lại được bằng mật khẩu đang có.`
          : `${user.full_name} bị đăng xuất ngay và không đăng nhập lại được. Bài đã nộp vẫn giữ nguyên.`}
      </p>
    </ConfirmDialog>
  );
}
