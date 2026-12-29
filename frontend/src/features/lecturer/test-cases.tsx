"use client";

import { Eye, EyeOff, Pencil, Plus, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Button, IconButton } from "@/components/ui/button";
import { ConfirmDialog, Dialog } from "@/components/ui/dialog";
import { CheckField, TextAreaField } from "@/components/ui/field";
import { ApiErrorNotice, Notice } from "@/components/ui/notice";
import { Table, Td, Th, Tr } from "@/components/ui/table";
import { useToast } from "@/components/ui/toast";
import { useAction } from "@/hooks/use-action";
import { api } from "@/lib/api";
import type { TestCase } from "@/lib/types";

type Open = { kind: "create" } | { kind: "edit" | "delete"; test: TestCase; order: number } | null;

export function TestCases({ problemId, tests, onChanged }: { problemId: string; tests: TestCase[]; onChanged: () => void }) {
  const [open, setOpen] = useState<Open>(null);
  const notify = useToast();
  const { busy, error, run } = useAction();

  function finish(message: string) {
    setOpen(null);
    notify(message);
    onChanged();
  }

  return (
    <section>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-semibold">Test-case</h2>
        <Button size="sm" icon={<Plus aria-hidden className="size-4" />} onClick={() => setOpen({ kind: "create" })}>
          Thêm test
        </Button>
      </div>
      {tests.length === 0 ? (
        <Notice tone="wait" title="Bài này chưa chấm được">
          Thêm ít nhất một test công khai để sinh viên thử và vài test ẩn để kiểm tra trường hợp đặc biệt.
        </Notice>
      ) : (
        <Table label="Danh sách test-case">
          <thead>
            <tr>
              <Th>Test</Th>
              <Th>Loại</Th>
              <Th>Dữ liệu vào</Th>
              <Th>Kết quả đúng</Th>
              <Th>
                <span className="sr-only">Thao tác</span>
              </Th>
            </tr>
          </thead>
          <tbody>
            {tests.map((test, i) => (
              <Tr key={test.id}>
                <Td>{i + 1}</Td>
                <Td className="whitespace-nowrap">
                  <span className="inline-flex items-center gap-1.5">
                    {test.is_hidden ? <EyeOff aria-hidden className="size-4" /> : <Eye aria-hidden className="size-4" />}
                    {test.is_hidden ? "Ẩn" : "Công khai"}
                  </span>
                </Td>
                <Td>
                  <Sample text={test.input_data} />
                </Td>
                <Td>
                  <Sample text={test.expected_output} />
                </Td>
                <Td className="py-1.5">
                  <div className="flex justify-end">
                    <IconButton label={`Sửa test ${i + 1}`} onClick={() => setOpen({ kind: "edit", test, order: i + 1 })}>
                      <Pencil aria-hidden className="size-[1.125rem]" />
                    </IconButton>
                    <IconButton label={`Xóa test ${i + 1}`} onClick={() => setOpen({ kind: "delete", test, order: i + 1 })}>
                      <Trash2 aria-hidden className="size-[1.125rem]" />
                    </IconButton>
                  </div>
                </Td>
              </Tr>
            ))}
          </tbody>
        </Table>
      )}

      {(open?.kind === "create" || open?.kind === "edit") && (
        <TestCaseForm
          problemId={problemId}
          test={open.kind === "edit" ? open.test : undefined}
          onClose={() => setOpen(null)}
          onSaved={() => finish(open.kind === "edit" ? `Đã lưu test ${open.order}.` : "Đã thêm test.")}
        />
      )}
      {open?.kind === "delete" && (
        <ConfirmDialog
          title={`Xóa test ${open.order}?`}
          confirmLabel="Xóa test"
          busy={busy}
          onClose={() => setOpen(null)}
          onConfirm={async () => {
            if ((await run(() => api.deleteTestCase(open.test.id))).ok) finish(`Đã xóa test ${open.order}.`);
          }}
        >
          {error && <ApiErrorNotice error={error} />}
          <p>Các bài đã chấm giữ nguyên kết quả. Những bài nộp sau sẽ không còn chạy test này.</p>
        </ConfirmDialog>
      )}
    </section>
  );
}

function Sample({ text }: { text: string }) {
  return <pre className="max-h-32 max-w-80 overflow-auto font-mono text-sm whitespace-pre-wrap">{text.replace(/\n$/, "") || "(trống)"}</pre>;
}

interface TestCaseFormProps {
  problemId: string;
  test?: TestCase;
  onClose: () => void;
  onSaved: () => void;
}

function TestCaseForm({ problemId, test, onClose, onSaved }: TestCaseFormProps) {
  const { busy, error, run } = useAction();
  const [input, setInput] = useState(test?.input_data ?? "");
  const [expected, setExpected] = useState(test?.expected_output ?? "");
  const [hidden, setHidden] = useState(test?.is_hidden ?? false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const body = { input_data: input, expected_output: expected, is_hidden: hidden };
    const result = await run(() => (test ? api.updateTestCase(test.id, body) : api.createTestCase(problemId, body)));
    if (result.ok) onSaved();
  }

  return (
    <Dialog title={test ? "Sửa test" : "Thêm test"} onClose={onClose}>
      <form onSubmit={onSubmit} className="space-y-5">
        {error && <ApiErrorNotice error={error} />}
        <TextAreaField
          label="Dữ liệu vào"
          mono
          rows={4}
          hint="Đúng như những gì chương trình đọc từ bàn phím. Để trống nếu bài không cần dữ liệu vào."
          value={input}
          onChange={(event) => setInput(event.target.value)}
        />
        <TextAreaField label="Kết quả đúng" mono required rows={3} value={expected} onChange={(event) => setExpected(event.target.value)} />
        <CheckField
          label="Test ẩn"
          hint="Sinh viên chỉ biết test ẩn đúng hay sai, không thấy dữ liệu bên trong."
          checked={hidden}
          onChange={(event) => setHidden(event.target.checked)}
        />
        <div className="flex justify-end gap-3">
          <Button onClick={onClose}>Hủy</Button>
          <Button type="submit" variant="primary" busy={busy}>
            {test ? "Lưu test" : "Thêm test"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
