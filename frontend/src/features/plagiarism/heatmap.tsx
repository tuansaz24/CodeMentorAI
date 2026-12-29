"use client";

import { useEffect, useReducer, useRef, useState, type KeyboardEvent } from "react";
import { PenRing } from "@/components/pen";
import { formatPercent, wholePercent } from "@/lib/format";
import { STEPS, stepOf, type Match, type Matrix } from "./matrix";

/** Năm bậc màu, từ nhạt đến đậm, kèm màu chữ đọc rõ trên từng nền. */
const TONES = [
  "bg-violet-50 text-ink-soft",
  "bg-violet-200 text-ink",
  "bg-violet-400 text-ink",
  "bg-violet-600 text-white",
  "bg-violet-900 text-white",
];

const MOVES: Record<string, [number, number]> = {
  ArrowUp: [-1, 0],
  ArrowDown: [1, 0],
  ArrowLeft: [0, -1],
  ArrowRight: [0, 1],
};

const describeMatch = ({ row, other, similarity, flagged }: Match) =>
  `${row.label} và ${other.label} giống nhau ${formatPercent(similarity)}${flagged ? ", vượt ngưỡng" : ""}`;

interface Spot {
  row: number;
  column: number;
  cell: HTMLElement;
}

/** Ma trận giống nhau. Phím mũi tên đi giữa các ô; bấm hoặc nhấn Enter để mở hai bài cạnh nhau. */
export function Heatmap({ matrix, onOpen }: { matrix: Matrix; onOpen: (match: Match) => void }) {
  const { rows, columns } = matrix;
  const table = useRef<HTMLTableElement>(null);
  const [spot, setSpot] = useState<Spot | null>(null);
  const [tabStop, setTabStop] = useState(() => {
    const row = rows.findIndex((entry) => columns.some((column) => matrix.cell(entry, column)));
    return { row, column: columns.findIndex((column) => matrix.cell(rows[row]!, column)) };
  });
  const size = rows.length > 18 ? "size-[2.125rem] text-xs" : "size-10 text-sm";
  // Chừa chỗ trước cột đầu cho nét khoanh khỏi bị cột tên che, và tách cột khóa trước, mã mẫu ra khỏi các bạn cùng lớp.
  const gap = (c: number) => (c === 0 ? "pl-1" : columns[c]!.tier ? "pl-2" : "");

  function onKeyDown(event: KeyboardEvent) {
    const move = MOVES[event.key];
    if (!move) return;
    event.preventDefault();
    let { row, column } = tabStop;
    do {
      row += move[0];
      column += move[1];
    } while (rows[row] && columns[column] && !matrix.cell(rows[row]!, columns[column]!));
    table.current?.querySelector<HTMLElement>(`[data-cell="${row}:${column}"]`)?.focus();
  }

  return (
    <div className="overflow-x-auto rounded-sheet border border-rule bg-paper p-4">
      <table ref={table} role="grid" aria-label={`Độ giống nhau của các bài ${matrix.title}`} className="border-separate border-spacing-0.5" onKeyDown={onKeyDown}>
        <thead>
          <tr>
            <th scope="col" className="sticky left-0 z-20 bg-paper pr-4 text-left align-bottom font-semibold">
              Sinh viên
            </th>
            {columns.map((column, c) => (
              <th
                key={column.key}
                scope="col"
                className={`align-bottom text-sm leading-tight ${gap(c)} ${column.tier ? "font-semibold" : "font-normal"} ${spot?.column === c ? "text-violet-700" : "text-ink-soft"}`}
              >
                <span className="mx-auto block w-min">{column.label}</span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((entry, r) => (
            <tr key={entry.submission_id}>
              <th
                scope="row"
                className={`sticky left-0 z-20 bg-paper pr-4 text-left font-medium whitespace-nowrap ${spot?.row === r ? "text-violet-700" : ""}`}
              >
                <span className="mr-2.5 inline-block w-5 text-right text-sm font-normal text-ink-soft tabular-nums">{r + 1}</span>
                {entry.label}
              </th>
              {columns.map((column, c) => {
                const match = matrix.cell(entry, column);
                return (
                  <td key={column.key} className={`p-0 ${gap(c)}`}>
                    {match && (
                      <button
                        type="button"
                        data-cell={`${r}:${c}`}
                        aria-label={describeMatch(match)}
                        tabIndex={tabStop.row === r && tabStop.column === c ? 0 : -1}
                        className={`relative grid place-items-center tabular-nums ${size} ${TONES[stepOf(match.similarity)]} ${match.flagged ? "z-10 font-semibold" : ""}`}
                        onClick={() => onOpen(match)}
                        onFocus={(event) => {
                          setTabStop({ row: r, column: c });
                          setSpot({ row: r, column: c, cell: event.currentTarget });
                        }}
                        onBlur={() => setSpot(null)}
                        onMouseEnter={(event) => setSpot({ row: r, column: c, cell: event.currentTarget })}
                        onMouseLeave={() => setSpot(null)}
                      >
                        {match.flagged && <PenRing />}
                        <span className="relative">{wholePercent(match.similarity)}</span>
                      </button>
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      {spot && <CellName cell={spot.cell} />}
    </div>
  );
}

/** Tên hai bài của ô đang trỏ, đi theo ô khi cuộn trang. Trình đọc màn hình đã đọc nhãn của ô nên không cần phần này. */
function CellName({ cell }: { cell: HTMLElement }) {
  const [, follow] = useReducer((n: number) => n + 1, 0);
  useEffect(() => {
    window.addEventListener("scroll", follow, true);
    return () => window.removeEventListener("scroll", follow, true);
  }, []);
  const box = cell.getBoundingClientRect();
  return (
    <div
      aria-hidden
      className="pointer-events-none fixed z-40 w-max max-w-72 -translate-x-1/2 -translate-y-full rounded-control bg-ink px-3 py-1.5 text-center text-sm text-balance text-white"
      style={{ left: `clamp(9.5rem, ${box.x + box.width / 2}px, calc(100vw - 9.5rem))`, top: box.y - 8 }}
    >
      {cell.getAttribute("aria-label")}
    </div>
  );
}

const percent = (ratio: number) => Math.round(ratio * 100);

export function HeatmapLegend({ threshold }: { threshold: number }) {
  return (
    // w-0 min-w-full: chú giải rộng đúng bằng ma trận chứ không đẩy ma trận rộng ra.
    <ul className="flex w-0 min-w-full flex-wrap items-center gap-x-5 gap-y-2 text-sm text-ink-soft">
      {TONES.map((tone, step) => {
        const from = STEPS[step - 1];
        const to = STEPS[step];
        return (
          <li key={tone} className="flex items-center gap-2">
            <span aria-hidden className={`size-4 border border-rule ${tone}`} />
            {from === undefined ? `Dưới ${percent(to!)}%` : to === undefined ? `Từ ${percent(from)}%` : `${percent(from)} đến ${percent(to) - 1}%`}
          </li>
        );
      })}
      <li className="flex items-center gap-3 pl-1">
        <span aria-hidden className="relative size-4">
          <PenRing />
        </span>
        Từ ngưỡng {formatPercent(threshold)} trở lên
      </li>
    </ul>
  );
}
