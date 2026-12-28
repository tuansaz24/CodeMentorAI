"use client";

import { ApiErrorNotice } from "@/components/ui/notice";
import { LoadingRows, PageHeader } from "@/components/ui/page";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { ROLE_LABEL } from "@/lib/format";

export function UserList() {
  const { data, error, loading, reload } = useResource("users", api.listUsers);
  return (
    <>
      <PageHeader title="Tài khoản" />
      {loading && <LoadingRows label="Đang tải danh sách tài khoản" />}
      {error && <ApiErrorNotice error={error} onRetry={reload} />}
      {data && (
        <ul className="divide-y divide-rule rounded-sheet border border-rule bg-paper">
          {data.map((user) => (
            <li key={user.id} className="flex flex-wrap justify-between gap-x-6 px-6 py-3">
              <p>
                <span className="font-semibold">{user.full_name}</span> <span className="text-ink-soft">{user.email}</span>
              </p>
              <p>{ROLE_LABEL[user.role]}</p>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
