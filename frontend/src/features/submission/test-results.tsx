import { EyeOff } from "lucide-react";
import { VerdictTag } from "@/components/ui/verdict";
import { formatKb, formatMs } from "@/lib/format";
import type { TestResult } from "@/lib/types";

/** Kết quả từng test. Test công khai mở ra xem được dữ liệu; test ẩn chỉ cho biết đúng hay sai. */
export function TestResults({ tests }: { tests: TestResult[] }) {
  return (
    <section>
      <h3 className="mb-3 text-lg font-semibold">Kết quả từng test</h3>
      <ol className="divide-y divide-rule rounded-sheet border border-rule bg-paper">
        {tests.map((test) => (
          <li key={test.index}>{test.is_hidden ? <HiddenTest test={test} /> : <PublicTest test={test} />}</li>
        ))}
      </ol>
    </section>
  );
}

function Summary({ test }: { test: TestResult }) {
  return (
    <span className="flex flex-1 flex-wrap items-center gap-x-6 gap-y-1">
      <span className="w-16 font-semibold">Test {test.index}</span>
      <span className="w-40">
        <VerdictTag status={test.status} />
      </span>
      <span className="text-ink-soft">
        {formatMs(test.runtime_ms)}, {formatKb(test.memory_kb)}
      </span>
    </span>
  );
}

function HiddenTest({ test }: { test: TestResult }) {
  return (
    <div className="flex items-center gap-3 px-4 py-3">
      <EyeOff aria-hidden className="size-4 text-ink-soft" />
      <Summary test={test} />
      <span className="text-ink-soft">Test ẩn</span>
    </div>
  );
}

function PublicTest({ test }: { test: TestResult }) {
  const wrong = test.status === "WA";
  return (
    <details open={test.status !== "AC"} className="group/test">
      <summary className="flex list-none items-center gap-3 px-4 py-3 hover:bg-violet-50">
        <svg aria-hidden viewBox="0 0 16 16" className="size-4 text-ink-soft transition-transform group-open/test:rotate-90">
          <path d="m6 3 5 5-5 5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <Summary test={test} />
      </summary>
      <div className="grid gap-4 border-t border-rule bg-desk px-4 py-4 sm:grid-cols-3">
        <Block title="Dữ liệu vào" text={test.input_data} />
        <Block title="Kết quả đúng" text={test.expected_output} />
        <Block title="Chương trình in ra" text={test.actual_output} compareWith={wrong ? test.expected_output : undefined} />
      </div>
    </details>
  );
}

const lines = (text: string) => text.replace(/\s+$/, "").split("\n");

function Block({ title, text, compareWith }: { title: string; text?: string | null; compareWith?: string | null }) {
  const expected = compareWith == null ? null : lines(compareWith);
  return (
    <div className="min-w-0">
      <p className="mb-1 text-sm text-ink-soft">{title}</p>
      <pre className="max-h-56 overflow-auto rounded-sheet border border-rule bg-paper px-3 py-2 font-mono text-sm">
        {text == null || text.trim() === "" ? (
          <span className="font-sans text-ink-soft">{text == null ? "Không có dữ liệu" : "Không in gì"}</span>
        ) : (
          lines(text).map((line, i) => (
            // Dòng khác đáp án được gạch chân đỏ, giống nét bút chấm bài.
            <span
              key={i}
              className={`block ${expected && line.trimEnd() !== expected[i]?.trimEnd() ? "underline decoration-pen decoration-2 underline-offset-4" : ""}`}
            >
              {line || " "}
            </span>
          ))
        )}
      </pre>
    </div>
  );
}
