"use client";

import { FileUp, Plus } from "lucide-react";
import { useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { SelectField, TextAreaField } from "@/components/ui/field";
import { ApiErrorNotice } from "@/components/ui/notice";
import { useToast } from "@/components/ui/toast";
import { useAction } from "@/hooks/use-action";
import { api } from "@/lib/api";
import { LANGUAGE_LABEL } from "@/lib/format";
import { languageOfFile } from "@/lib/languages";
import type { Language } from "@/lib/types";

/** Nạp mã tham chiếu (lời giải trên mạng, bài khóa cũ) vào tầng "seed" của bộ đối chiếu. */
export function SeedCode({ problemId }: { problemId: string }) {
  const [open, setOpen] = useState(false);
  const notify = useToast();
  return (
    <section>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-semibold">Mã mẫu để đối chiếu</h2>
        <Button size="sm" icon={<Plus aria-hidden className="size-4" />} onClick={() => setOpen(true)}>
          Nạp mã mẫu
        </Button>
      </div>
      <p className="max-w-prose text-ink-soft">
        Nạp lời giải có sẵn trên mạng hoặc trong tài liệu. Khi quét, bài của sinh viên được so với cả những mã này, nên bài chép
        nguyên từ đó sẽ lộ ra dù không ai trong lớp chép của nhau.
      </p>
      {open && (
        <SeedCodeForm
          problemId={problemId}
          onClose={() => setOpen(false)}
          onSaved={() => {
            setOpen(false);
            notify("Đã nạp mã mẫu.");
          }}
        />
      )}
    </section>
  );
}

function SeedCodeForm({ problemId, onClose, onSaved }: { problemId: string; onClose: () => void; onSaved: () => void }) {
  const { busy, error, run } = useAction();
  const [language, setLanguage] = useState<Language>("python");
  const [source, setSource] = useState("");
  const picker = useRef<HTMLInputElement>(null);

  async function readFile(file: File | undefined) {
    if (!file) return;
    setSource(await file.text());
    setLanguage((current) => languageOfFile(file.name) ?? current);
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if ((await run(() => api.addSeedCode(problemId, language, source))).ok) onSaved();
  }

  return (
    <Dialog title="Nạp mã mẫu" onClose={onClose} size="lg">
      <form onSubmit={onSubmit} className="space-y-5">
        {error && <ApiErrorNotice error={error} />}
        <div className="flex flex-wrap items-end gap-4">
          <SelectField label="Ngôn ngữ" value={language} onChange={(event) => setLanguage(event.target.value as Language)}>
            {Object.entries(LANGUAGE_LABEL).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </SelectField>
          <input
            ref={picker}
            type="file"
            aria-label="Tệp mã nguồn"
            accept=".py,.c,.cpp,.cc,.cxx,.java,.h,.hpp"
            className="sr-only"
            tabIndex={-1}
            onChange={(event) => void readFile(event.target.files?.[0])}
          />
          <Button icon={<FileUp aria-hidden className="size-4" />} onClick={() => picker.current?.click()}>
            Chọn tệp
          </Button>
        </div>
        <TextAreaField
          label="Mã nguồn"
          mono
          required
          rows={12}
          spellCheck={false}
          value={source}
          error={error?.fields.source_code}
          onChange={(event) => setSource(event.target.value)}
        />
        <div className="flex justify-end gap-3">
          <Button onClick={onClose}>Hủy</Button>
          <Button type="submit" variant="primary" busy={busy}>
            Nạp mã mẫu
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
