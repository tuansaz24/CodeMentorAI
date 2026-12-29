"use client";

import { useState, type FormEvent, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { SelectField, TextField } from "@/components/ui/field";
import { ApiErrorNotice } from "@/components/ui/notice";
import { PageHeader, Sheet } from "@/components/ui/page";
import { useToast } from "@/components/ui/toast";
import { useAction } from "@/hooks/use-action";
import { useResource, type Resource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { formatDateTime, formatNumber } from "@/lib/format";
import type { LlmProvider, LlmQuota, SandboxConfig, SandboxLimits } from "@/lib/types";

export function SystemSettings() {
  const sandbox = useResource("sandbox", api.getSandboxConfig);
  const llm = useResource("llm", api.getLlmQuota);
  return (
    <>
      <PageHeader title="Cấu hình hệ thống" />
      <div className="space-y-8">
        <SettingsSection
          title="Máy chấm"
          description="Mỗi bài nộp chạy trong một container riêng. Các giới hạn này áp cho cả container, nên cần rộng hơn giới hạn của từng bài tập."
          resource={sandbox}
        >
          {(config) => <SandboxForm config={config} onSaved={sandbox.replace} />}
        </SettingsSection>
        <SettingsSection
          title="Trợ lý AI"
          description="Mô hình viết nhận xét cho bài nộp. Hết hạn mức trong ngày thì sinh viên vẫn nộp và chấm bình thường, chỉ tạm không có nhận xét mới."
          resource={llm}
        >
          {(config) => <LlmForm config={config} onSaved={llm.replace} />}
        </SettingsSection>
      </div>
    </>
  );
}

interface SettingsSectionProps<T> {
  title: string;
  description: string;
  resource: Resource<T>;
  children: (data: T) => ReactNode;
}

function SettingsSection<T>({ title, description, resource, children }: SettingsSectionProps<T>) {
  return (
    <Sheet className="grid gap-6 px-6 py-6 lg:grid-cols-[18rem_minmax(0,1fr)] lg:gap-10">
      <div>
        <h2 className="text-xl font-semibold">{title}</h2>
        <p className="mt-1 max-w-prose text-ink-soft">{description}</p>
      </div>
      <div>
        {resource.loading && (
          <p role="status" className="text-ink-soft">
            Đang tải cấu hình…
          </p>
        )}
        {resource.error && <ApiErrorNotice error={resource.error} onRetry={resource.reload} />}
        {resource.data !== undefined && children(resource.data)}
      </div>
    </Sheet>
  );
}

const SANDBOX_FIELDS = [
  { key: "cpu_limit", label: "Số nhân CPU", suffix: "nhân", step: 0.1, min: 0.1 },
  { key: "memory_limit_mb", label: "Bộ nhớ", suffix: "MB", step: 1, min: 1 },
  { key: "timeout_ms", label: "Thời gian tối đa", suffix: "ms", step: 1, min: 1 },
  { key: "pids_limit", label: "Số tiến trình tối đa", suffix: undefined, step: 1, min: 1 },
] as const;

function SandboxForm({ config, onSaved }: { config: SandboxConfig; onSaved: (config: SandboxConfig) => void }) {
  const { busy, error, run } = useAction();
  const notify = useToast();
  const [form, setForm] = useState<Record<keyof SandboxLimits, string>>({
    cpu_limit: String(config.cpu_limit),
    memory_limit_mb: String(config.memory_limit_mb),
    timeout_ms: String(config.timeout_ms),
    pids_limit: String(config.pids_limit),
  });

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const result = await run(() =>
      api.updateSandboxConfig({
        cpu_limit: Number(form.cpu_limit),
        memory_limit_mb: Number(form.memory_limit_mb),
        timeout_ms: Number(form.timeout_ms),
        pids_limit: Number(form.pids_limit),
      }),
    );
    if (!result.ok) return;
    onSaved(result.value);
    notify("Đã lưu cấu hình máy chấm.");
  }

  return (
    <form onSubmit={onSubmit} className="space-y-5">
      {error && <ApiErrorNotice error={error} />}
      <div className="grid gap-5 sm:grid-cols-2">
        {SANDBOX_FIELDS.map(({ key, label, suffix, step, min }) => (
          <TextField
            key={key}
            label={label}
            type="number"
            required
            min={min}
            step={step}
            suffix={suffix}
            value={form[key]}
            error={error?.fields[key]}
            onChange={(event) => setForm((current) => ({ ...current, [key]: event.target.value }))}
          />
        ))}
      </div>
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
        <Button type="submit" variant="primary" busy={busy}>
          Lưu cấu hình máy chấm
        </Button>
        <LastUpdated at={config.updated_at} />
      </div>
    </form>
  );
}

function LastUpdated({ at }: { at?: string | null }) {
  return at ? <p className="text-sm text-ink-soft">Cập nhật lần cuối lúc {formatDateTime(at)}.</p> : null;
}

const PROVIDERS: Record<LlmProvider, { label: string; hint: string; model: string }> = {
  gemini: {
    label: "Google Gemini (qua mạng)",
    hint: "Cần khóa API. Mã nguồn của sinh viên được gửi tới máy chủ Google.",
    model: "gemini-3.5-flash-lite",
  },
  ollama: {
    label: "Ollama (chạy trên máy chủ của trường)",
    hint: "Không cần khóa API và mã nguồn không rời khỏi máy chủ.",
    model: "qwen2.5-coder",
  },
};

function LlmForm({ config, onSaved }: { config: LlmQuota; onSaved: (config: LlmQuota) => void }) {
  const { busy, error, run } = useAction();
  const notify = useToast();
  const [provider, setProvider] = useState<LlmProvider>(config.provider);
  const [model, setModel] = useState(config.model);
  const [limit, setLimit] = useState(String(config.daily_limit));
  const [apiKey, setApiKey] = useState("");

  /** Mỗi nơi có tên mô hình riêng, nên đổi nơi chạy thì đổi luôn tên mô hình. */
  function chooseProvider(next: LlmProvider) {
    setProvider(next);
    setModel(next === config.provider ? config.model : PROVIDERS[next].model);
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const result = await run(() =>
      api.updateLlmQuota({
        provider,
        model: model.trim(),
        daily_limit: Number(limit),
        ...(apiKey ? { api_key: apiKey } : {}),
      }),
    );
    if (!result.ok) return;
    onSaved(result.value);
    setApiKey("");
    notify("Đã lưu cấu hình trợ lý AI.");
  }

  return (
    <form onSubmit={onSubmit} className="space-y-5">
      {error && <ApiErrorNotice error={error} />}
      <SelectField
        label="Nơi chạy mô hình"
        value={provider}
        hint={PROVIDERS[provider].hint}
        onChange={(event) => chooseProvider(event.target.value as LlmProvider)}
      >
        {Object.entries(PROVIDERS).map(([value, { label }]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </SelectField>
      <div className="grid gap-5 sm:grid-cols-2">
        <TextField label="Tên mô hình" required value={model} error={error?.fields.model} onChange={(event) => setModel(event.target.value)} />
        <TextField
          label="Hạn mức mỗi ngày"
          type="number"
          required
          min={1}
          step={1}
          suffix="lượt"
          hint={config.used_today == null ? undefined : `Hôm nay đã dùng ${formatNumber(config.used_today)} lượt.`}
          value={limit}
          error={error?.fields.daily_limit}
          onChange={(event) => setLimit(event.target.value)}
        />
      </div>
      {provider === "gemini" && (
        <TextField
          label="Khóa API"
          type="password"
          autoComplete="off"
          hint={
            config.api_key_masked
              ? `Đang dùng khóa ${config.api_key_masked}. Để trống nếu không đổi.`
              : "Chưa có khóa nào. Lấy khóa ở Google AI Studio rồi dán vào đây."
          }
          value={apiKey}
          error={error?.fields.api_key}
          onChange={(event) => setApiKey(event.target.value)}
        />
      )}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
        <Button type="submit" variant="primary" busy={busy}>
          Lưu cấu hình trợ lý AI
        </Button>
        <LastUpdated at={config.updated_at} />
      </div>
    </form>
  );
}
