"use client";

import { ScanSearch } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useMemo, useState } from "react";
import { Button, ButtonLink } from "@/components/ui/button";
import { SelectField } from "@/components/ui/field";
import { ApiErrorNotice } from "@/components/ui/notice";
import { EmptyState, LoadingRows, PageHeader, Sheet } from "@/components/ui/page";
import { useAction } from "@/hooks/use-action";
import { useResource } from "@/hooks/use-resource";
import { api } from "@/lib/api";
import { formatPercent } from "@/lib/format";
import type { PlagiarismScan, SkippedEntry, Tier } from "@/lib/types";
import { CompareDialog } from "./compare-dialog";
import { Heatmap, HeatmapLegend } from "./heatmap";
import { buildMatrices, readMatches, type Match } from "./matrix";

async function loadClasses() {
  const [classes, problems] = await Promise.all([api.listClasses(), api.listProblems()]);
  return classes
    .map((room) => ({ ...room, problems: problems.filter((problem) => problem.class_id === room.id) }))
    .filter((room) => room.problems.length > 0);
}

export function PlagiarismPage() {
  const [problemId, setProblemId] = useState(useSearchParams().get("problem") ?? "");
  const [scan, setScan] = useState<PlagiarismScan | null>(null);
  const classes = useResource("problems-by-class", loadClasses);
  const { busy, error, run, clearError } = useAction();

  async function start() {
    const result = await run(() => api.scanPlagiarism(problemId));
    if (result.ok) setScan(result.value);
  }

  return (
    <>
      <PageHeader
        title="Đối chiếu mã nguồn"
        description="So cấu trúc bài nộp của các sinh viên với nhau, với bài của lớp khác, khóa trước và với mã mẫu. Đổi tên biến hay thêm chú thích không làm thay đổi kết quả."
      />
      {classes.loading && <LoadingRows label="Đang tải danh sách bài tập" />}
      {classes.error && <ApiErrorNotice error={classes.error} onRetry={classes.reload} />}
      {classes.data?.length === 0 && (
        <EmptyState title="Chưa có bài tập nào" action={<ButtonLink href="/lecturer">Mở danh sách lớp</ButtonLink>}>
          Hãy thêm bài tập vào lớp trước. Khi sinh viên đã nộp bài, bạn so các bài ở đây.
        </EmptyState>
      )}
      {classes.data && classes.data.length > 0 && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-end gap-4">
            <SelectField
              label="Bài tập"
              className="min-w-64 flex-1 sm:max-w-lg"
              value={problemId}
              disabled={busy}
              onChange={(event) => {
                setProblemId(event.target.value);
                setScan(null);
                clearError();
              }}
            >
              <option value="" disabled>
                Chọn bài tập
              </option>
              {classes.data.map((room) => (
                <optgroup key={room.id} label={room.name}>
                  {room.problems.map((problem) => (
                    <option key={problem.id} value={problem.id}>
                      {problem.title}
                    </option>
                  ))}
                </optgroup>
              ))}
            </SelectField>
            <Button
              variant="primary"
              busy={busy}
              disabled={!problemId}
              icon={<ScanSearch aria-hidden className="size-4" />}
              onClick={() => void start()}
            >
              Quét đạo văn
            </Button>
          </div>
          {error && <ApiErrorNotice error={error} />}
          {scan && <ScanResult key={scan.problem_id} scan={scan} />}
        </div>
      )}
    </>
  );
}

function ScanResult({ scan }: { scan: PlagiarismScan }) {
  const [opened, setOpened] = useState<Match | null>(null);
  const matrices = useMemo(() => buildMatrices(scan), [scan]);
  const flagged = useMemo(() => readMatches(scan).filter((match) => match.flagged).sort((a, b) => b.similarity - a.similarity), [scan]);

  if (matrices.length === 0) {
    return (
      <div className="space-y-6">
        <EmptyState title="Chưa đủ bài để so">Cần ít nhất hai bài nộp cùng ngôn ngữ, biên dịch được và không quá ngắn.</EmptyState>
        <Skipped items={scan.skipped} />
      </div>
    );
  }
  return (
    <div className="space-y-6">
      <p role="status">
        {summarize(scan)}{" "}
        {flagged.length > 0
          ? `Có ${flagged.length} cặp giống nhau từ ${formatPercent(scan.threshold)} trở lên.`
          : `Không có cặp nào giống nhau từ ${formatPercent(scan.threshold)} trở lên.`}
      </p>
      {/* Lớp ít người thì danh sách nằm cạnh ma trận; ma trận rộng thì danh sách tự xuống dưới. */}
      <div className="flex flex-wrap items-start gap-6">
        <div className="max-w-full min-w-0 flex-auto space-y-6">
          {matrices.map((matrix) => (
            <section key={matrix.title}>
              {matrices.length > 1 && <h2 className="mb-3 text-lg font-semibold">Bài viết bằng {matrix.title}</h2>}
              <Heatmap matrix={matrix} onOpen={setOpened} />
            </section>
          ))}
          <HeatmapLegend threshold={scan.threshold} />
        </div>
        <ToReview matches={flagged} threshold={scan.threshold} onOpen={setOpened} />
      </div>
      <Skipped items={scan.skipped} />
      {opened && <CompareDialog match={opened} onClose={() => setOpened(null)} />}
    </div>
  );
}

function summarize({ entries }: PlagiarismScan): string {
  const count = (tier: Tier) => entries.filter((entry) => entry.tier === tier).length;
  const parts = [`${count("same_class")} bài trong lớp`];
  if (count("historical")) parts.push(`${count("historical")} bài lớp khác`);
  if (count("seed")) parts.push(`${count("seed")} mã mẫu`);
  // Máy chủ nhận ra cùng một bài tập ở lớp khác nhờ trùng tên, nên nói rõ để giảng viên biết đường đặt tên.
  const missing = count("historical") ? "" : " Không lớp nào khác có bài nộp cho bài tập trùng tên.";
  return `Đã so ${new Intl.ListFormat("vi").format(parts)}.${missing}`;
}

function ToReview({ matches, threshold, onOpen }: { matches: Match[]; threshold: number; onOpen: (match: Match) => void }) {
  return (
    <Sheet className="flex-1 basis-72">
      <h2 className="border-b border-rule px-4 py-3 text-lg font-semibold">Cặp cần xem</h2>
      {matches.length === 0 ? (
        <p className="px-4 py-3 text-ink-soft">
          Không cặp nào chạm ngưỡng {formatPercent(threshold)}. Bài sửa nhiều vẫn có thể lọt, nên hãy mở thử vài ô đậm màu nhất.
        </p>
      ) : (
        <ul className="divide-y divide-rule">
          {matches.map((match) => (
            <li key={`${match.row.submission_id}:${match.other.submission_id}`}>
              <button type="button" className="flex w-full items-center gap-4 px-4 py-2.5 text-left hover:bg-violet-50" onClick={() => onOpen(match)}>
                <strong className="w-10 shrink-0 text-lg text-pen tabular-nums">{formatPercent(match.similarity)}</strong>
                <span className="flex min-w-0 flex-wrap gap-x-6">
                  <span>{match.row.label}</span>
                  <span>{match.other.label}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </Sheet>
  );
}

function Skipped({ items }: { items: SkippedEntry[] }) {
  if (items.length === 0) return null;
  return (
    <section>
      <h2 className="text-lg font-semibold">Bài chưa so được</h2>
      <ul className="mt-2 space-y-1.5">
        {items.map((item) => (
          <li key={item.submission_id}>
            <span className="font-medium">{item.label}:</span> <span className="text-ink-soft">{item.reason}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
