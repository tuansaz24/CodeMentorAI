"use client";

import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { TextAreaField, TextField } from "@/components/ui/field";
import { ApiErrorNotice } from "@/components/ui/notice";
import { useAction } from "@/hooks/use-action";
import { api } from "@/lib/api";
import type { Problem } from "@/lib/types";

interface ProblemFormProps {
  classId: string;
  /** Bài đang sửa; bỏ trống khi thêm bài mới. */
  problem?: Problem;
  onClose: () => void;
  onSaved: (problem: Problem) => void;
}

/** Người dùng nhập MB và phần trăm; API lưu KB và tỉ lệ 0–1. */
const toMb = (kb: number) => String(Math.round((kb / 1024) * 100) / 100);
const toPercent = (ratio: number) => String(Math.round(ratio * 1000) / 10);

/** Mức chọn được sau khi đo trên bộ bài mẫu (docs/EVALUATION.md). */
const SUGGESTED_THRESHOLD = 0.5;

export function ProblemForm({ classId, problem, onClose, onSaved }: ProblemFormProps) {
  const { busy, error, run } = useAction();
  const [form, setForm] = useState({
    title: problem?.title ?? "",
    description: problem?.description ?? "",
    time: String(problem?.time_limit_ms ?? 1000),
    memory: toMb(problem?.memory_limit_kb ?? 65536),
    threshold: toPercent(problem?.plagiarism_threshold ?? SUGGESTED_THRESHOLD),
  });
  const set = (field: keyof typeof form) => (event: { target: { value: string } }) =>
    setForm((current) => ({ ...current, [field]: event.target.value }));

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const input = {
      title: form.title.trim(),
      description: form.description.trim(),
      time_limit_ms: Number(form.time),
      memory_limit_kb: Math.round(Number(form.memory) * 1024),
      plagiarism_threshold: Number(form.threshold) / 100,
    };
    const result = await run(() => (problem ? api.updateProblem(problem.id, input) : api.createProblem(classId, input)));
    if (result.ok) onSaved(result.value);
  }

  return (
    <Dialog title={problem ? "Sửa bài tập" : "Thêm bài tập"} onClose={onClose} size="lg">
      <form onSubmit={onSubmit} className="space-y-5">
        {error && <ApiErrorNotice error={error} />}
        <TextField label="Tên bài tập" required maxLength={200} value={form.title} error={error?.fields.title} onChange={set("title")} />
        <TextAreaField
          label="Đề bài"
          required
          rows={6}
          hint="Nêu rõ dữ liệu vào, kết quả ra và giới hạn của từng giá trị."
          value={form.description}
          error={error?.fields.description}
          onChange={set("description")}
        />
        <div className="grid gap-5 sm:grid-cols-3">
          <TextField
            label="Giới hạn thời gian"
            type="number"
            required
            min={1}
            step={1}
            suffix="ms"
            value={form.time}
            error={error?.fields.time_limit_ms}
            onChange={set("time")}
          />
          <TextField
            label="Giới hạn bộ nhớ"
            type="number"
            required
            min={1}
            step="any"
            suffix="MB"
            value={form.memory}
            error={error?.fields.memory_limit_kb}
            onChange={set("memory")}
          />
          <TextField
            label="Ngưỡng cảnh báo giống nhau"
            hint="Nên đặt 50%. Bài chỉ có một cách giải thì đặt cao hơn."
            type="number"
            required
            min={0}
            max={100}
            step="any"
            suffix="%"
            value={form.threshold}
            error={error?.fields.plagiarism_threshold}
            onChange={set("threshold")}
          />
        </div>
        <div className="flex justify-end gap-3">
          <Button onClick={onClose}>Hủy</Button>
          <Button type="submit" variant="primary" busy={busy}>
            {problem ? "Lưu bài tập" : "Thêm bài tập"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
