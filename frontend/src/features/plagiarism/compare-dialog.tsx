"use client";

import { ExternalLink } from "lucide-react";
import { useState } from "react";
import { CodeEditor } from "@/components/code/code-editor";
import { ButtonLink } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { formatPercent, LANGUAGE_LABEL } from "@/lib/format";
import type { LinePair, ScanEntry, Tier } from "@/lib/types";
import { counterpart, flip, linesToMark, type Match } from "./matrix";

const ORIGIN: Record<Exclude<Tier, "same_class">, string> = {
  historical: "Bài của lớp khác hoặc khóa trước, đã ẩn danh",
  seed: "Mã giảng viên nạp vào để đối chiếu",
};

/** Hai bài đặt cạnh nhau, tô những dòng có cấu trúc trùng nhau. */
export function CompareDialog({ match, onClose }: { match: Match; onClose: () => void }) {
  const [reveal, setReveal] = useState<{ side: 0 | 1; line: number; key: number }>();
  const sides = [match, flip(match)] as const;

  function jump(from: 0 | 1, line: number) {
    const target = counterpart(sides[from].lines, line);
    if (target !== undefined) setReveal((last) => ({ side: from === 0 ? 1 : 0, line: target, key: (last?.key ?? 0) + 1 }));
  }

  return (
    <Dialog title={`${match.row.label} và ${match.other.label}`} onClose={onClose} size="full">
      <p className="max-w-prose">
        Hai bài giống nhau <strong>{formatPercent(match.similarity)}</strong>. Dòng tô đỏ là chỗ có cấu trúc trùng nhau, dù tên biến
        khác nhau. Bấm vào một dòng để cuộn bài bên kia tới chỗ tương ứng.
      </p>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        {sides.map(({ row, lines }, side) => (
          <Side
            key={row.submission_id}
            entry={row}
            lines={lines}
            reveal={reveal?.side === side ? reveal : undefined}
            onLineClick={(line) => jump(side as 0 | 1, line)}
          />
        ))}
      </div>
      <p className="mt-4 max-w-prose text-ink-soft">
        Đoạn nhập, in dữ liệu và khung chương trình không được tính. Con số này chỉ để tham khảo: hãy đọc cả hai bài trước khi kết luận.
      </p>
    </Dialog>
  );
}

interface SideProps {
  entry: ScanEntry;
  lines: LinePair[];
  reveal?: { line: number; key: number };
  onLineClick: (line: number) => void;
}

function Side({ entry, lines, reveal, onLineClick }: SideProps) {
  return (
    <section aria-label={entry.label} className="min-w-0 overflow-hidden rounded-sheet border border-rule">
      <div className="flex min-h-14 flex-wrap items-center justify-between gap-x-4 gap-y-1 border-b border-rule px-4 py-2">
        <div>
          <h3 className="font-semibold">{entry.label}</h3>
          <p className="text-sm text-ink-soft">
            {entry.tier === "same_class" ? LANGUAGE_LABEL[entry.language] : ORIGIN[entry.tier]}
          </p>
        </div>
        {entry.tier === "same_class" && (
          <ButtonLink
            size="sm"
            variant="quiet"
            href={`/lecturer/submissions/${entry.submission_id}`}
            target="_blank"
            icon={<ExternalLink aria-hidden className="size-4" />}
          >
            Mở bài nộp<span className="sr-only"> trong thẻ mới</span>
          </ButtonLink>
        )}
      </div>
      <CodeEditor
        label={`Mã nguồn của ${entry.label}`}
        language={entry.language}
        value={entry.source_code}
        height="min(52dvh, 34rem)"
        markedLines={linesToMark(entry.source_code, lines.map(([mine]) => mine))}
        reveal={reveal}
        onLineClick={onLineClick}
      />
    </section>
  );
}
