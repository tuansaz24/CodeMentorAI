"use client";

import { Pencil, Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Button, IconButton } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/dialog";
import { ApiErrorNotice } from "@/components/ui/notice";
import { EmptyState, LoadingRows, PageHeader } from "@/components/ui/page";
import { useToast } from "@/components/ui/toast";
import { useAction } from "@/hooks/use-action";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { useUser } from "@/lib/session";
import type { ClassRoom } from "@/lib/types";
import { ClassForm } from "./class-form";

type Open = { kind: "create" } | { kind: "edit" | "delete"; room: ClassRoom } | null;

function groupBySemester(rooms: ClassRoom[]): [string, ClassRoom[]][] {
  const groups = new Map<string, ClassRoom[]>();
  for (const room of rooms) groups.set(room.semester, [...(groups.get(room.semester) ?? []), room]);
  return [...groups];
}

export function ClassList() {
  const isAdmin = useUser().role === "admin";
  const { data, error, loading, reload } = useResource("classes", api.listClasses);
  const [open, setOpen] = useState<Open>(null);
  const notify = useToast();

  const addButton = (
    <Button variant="primary" icon={<Plus aria-hidden className="size-4" />} onClick={() => setOpen({ kind: "create" })}>
      Thêm lớp
    </Button>
  );

  function finish(message: string) {
    setOpen(null);
    notify(message);
    reload();
  }

  return (
    <>
      <PageHeader title="Lớp học" actions={data && data.length > 0 ? addButton : undefined} />
      {loading && <LoadingRows label="Đang tải danh sách lớp" />}
      {error && <ApiErrorNotice error={error} onRetry={reload} />}
      {data && data.length === 0 && (
        <EmptyState title="Chưa có lớp học nào" action={addButton}>
          Thêm lớp trước, rồi giao bài tập và test-case cho lớp đó.
        </EmptyState>
      )}
      <div className="space-y-8">
        {groupBySemester(data ?? []).map(([semester, rooms]) => (
          <section key={semester}>
            <h2 className="mb-2 font-semibold text-ink-soft">{semester}</h2>
            <ul className="divide-y divide-rule rounded-sheet border border-rule bg-paper">
              {rooms.map((room) => (
                <li key={room.id} className="flex items-center gap-4 px-4 py-4 sm:px-6">
                  <div className="min-w-0 flex-1">
                    <Link href={`/lecturer/classes/${room.id}`} className="text-lg font-semibold hover:text-violet-700 hover:underline">
                      {room.name}
                    </Link>
                    <p className="text-ink-soft">
                      {room.problem_count} bài tập, {room.submission_count} bài nộp
                      {isAdmin && `. Phụ trách: ${room.lecturer_name}`}
                    </p>
                  </div>
                  <div className="flex shrink-0">
                    <IconButton label={`Sửa lớp ${room.name}`} onClick={() => setOpen({ kind: "edit", room })}>
                      <Pencil aria-hidden className="size-[1.125rem]" />
                    </IconButton>
                    <IconButton label={`Xóa lớp ${room.name}`} onClick={() => setOpen({ kind: "delete", room })}>
                      <Trash2 aria-hidden className="size-[1.125rem]" />
                    </IconButton>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>

      {(open?.kind === "create" || open?.kind === "edit") && (
        <ClassForm
          room={open.kind === "edit" ? open.room : undefined}
          onClose={() => setOpen(null)}
          onSaved={(room) => finish(open.kind === "edit" ? `Đã lưu lớp ${room.name}.` : `Đã thêm lớp ${room.name}.`)}
        />
      )}
      {open?.kind === "delete" && (
        <DeleteClass room={open.room} onClose={() => setOpen(null)} onDeleted={() => finish(`Đã xóa lớp ${open.room.name}.`)} />
      )}
    </>
  );
}

function DeleteClass({ room, onClose, onDeleted }: { room: ClassRoom; onClose: () => void; onDeleted: () => void }) {
  const { busy, error, run } = useAction();
  const hasWork = room.submission_count > 0;
  return (
    <ConfirmDialog
      title="Xóa lớp này?"
      confirmLabel="Xóa lớp"
      busy={busy}
      onClose={onClose}
      onConfirm={async () => {
        if ((await run(() => api.deleteClass(room.id, hasWork))).ok) onDeleted();
      }}
    >
      {error && <ApiErrorNotice error={error} />}
      <p>
        Lớp <strong>{room.name}</strong> sẽ bị xóa cùng {room.problem_count} bài tập và toàn bộ test-case.
      </p>
      {hasWork && (
        <p className="font-medium text-pen">
          {room.submission_count} bài nộp của sinh viên trong lớp cũng mất và không khôi phục được.
        </p>
      )}
    </ConfirmDialog>
  );
}
