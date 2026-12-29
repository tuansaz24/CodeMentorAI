"use client";

import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { SelectField, TextField } from "@/components/ui/field";
import { ApiErrorNotice } from "@/components/ui/notice";
import { useAction } from "@/hooks/use-action";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { useUser } from "@/lib/session";
import type { ClassRoom } from "@/lib/types";

interface ClassFormProps {
  /** Lớp đang sửa; bỏ trống khi thêm lớp mới. */
  room?: ClassRoom;
  onClose: () => void;
  onSaved: (room: ClassRoom) => void;
}

const loadLecturers = async () => (await api.listUsers()).filter((user) => user.role === "lecturer" && !user.is_locked);

export function ClassForm({ room, onClose, onSaved }: ClassFormProps) {
  const isAdmin = useUser().role === "admin";
  const lecturers = useResource(isAdmin ? "lecturers" : null, loadLecturers);
  const { busy, error, run } = useAction();
  const [name, setName] = useState(room?.name ?? "");
  const [semester, setSemester] = useState(room?.semester ?? "");
  const [lecturerId, setLecturerId] = useState(room?.lecturer_id ?? "");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const input = { name: name.trim(), semester: semester.trim(), ...(isAdmin ? { lecturer_id: lecturerId } : {}) };
    const result = await run(() => (room ? api.updateClass(room.id, input) : api.createClass(input)));
    if (result.ok) onSaved(result.value);
  }

  return (
    <Dialog title={room ? "Sửa lớp" : "Thêm lớp"} onClose={onClose}>
      <form onSubmit={onSubmit} className="space-y-5">
        {error && <ApiErrorNotice error={error} />}
        <TextField
          label="Tên lớp"
          required
          maxLength={150}
          value={name}
          error={error?.fields.name}
          onChange={(event) => setName(event.target.value)}
        />
        <TextField
          label="Học kỳ"
          required
          maxLength={50}
          hint="Ví dụ: HK1_2026_2027"
          value={semester}
          error={error?.fields.semester}
          onChange={(event) => setSemester(event.target.value)}
        />
        {isAdmin && (
          <SelectField
            label="Giảng viên phụ trách"
            required
            value={lecturerId}
            error={lecturers.error?.message}
            onChange={(event) => setLecturerId(event.target.value)}
          >
            <option value="">{lecturers.loading ? "Đang tải danh sách…" : "Chọn giảng viên"}</option>
            {lecturers.data?.map((lecturer) => (
              <option key={lecturer.id} value={lecturer.id}>
                {lecturer.full_name}
              </option>
            ))}
          </SelectField>
        )}
        <div className="flex justify-end gap-3">
          <Button onClick={onClose}>Hủy</Button>
          <Button type="submit" variant="primary" busy={busy}>
            {room ? "Lưu lớp" : "Thêm lớp"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
