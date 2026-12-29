import { LANGUAGE_LABEL, TIER_LABEL } from "@/lib/format";
import type { Language, LinePair, PlagiarismScan, ScanEntry, Tier } from "@/lib/types";

/** Các mốc đổi màu của ô. Theo docs/EVALUATION.md, từ 30% đã nên xem và 50% trở lên hiếm khi là trùng hợp. */
export const STEPS = [0.15, 0.3, 0.5, 0.75];

/** Bậc màu của một độ giống nhau: 0 nhạt nhất, 4 đậm nhất. */
export const stepOf = (similarity: number): number => STEPS.filter((from) => similarity >= from).length;

/** Một cặp bài nhìn từ phía bài `row`: dòng của `row` luôn đứng trước trong `lines`. */
export interface Match {
  row: ScanEntry;
  other: ScanEntry;
  similarity: number;
  lines: LinePair[];
  flagged: boolean;
}

export interface Column {
  key: string;
  label: string;
  /** Có ở cột khóa trước và mã mẫu; cột của sinh viên thì bỏ trống. */
  tier?: Tier;
}

export interface Matrix {
  title: string;
  rows: ScanEntry[];
  columns: Column[];
  cell: (row: ScanEntry, column: Column) => Match | undefined;
}

// C và C++ dùng chung cú pháp nên máy chủ so lẫn được với nhau.
const FAMILIES: Language[][] = [["python"], ["c", "cpp"], ["java"]];

export function readMatches(scan: PlagiarismScan): Match[] {
  const entries = new Map(scan.entries.map((entry) => [entry.submission_id, entry]));
  return scan.pairs.flatMap((pair) => {
    const row = entries.get(pair.submission_a);
    const other = entries.get(pair.submission_b);
    return row && other
      ? [{ row, other, similarity: pair.similarity, lines: pair.matched_lines, flagged: pair.similarity >= scan.threshold }]
      : [];
  });
}

export const flip = (match: Match): Match => ({
  ...match,
  row: match.other,
  other: match.row,
  lines: match.lines.map(([a, b]) => [b, a]),
});

/** Mỗi nhóm ngôn ngữ một ma trận, vì hai bài khác ngôn ngữ không so được với nhau. */
export function buildMatrices(scan: PlagiarismScan): Matrix[] {
  const matches = readMatches(scan);
  return FAMILIES.flatMap((family) => {
    const students = scan.entries.filter((entry) => entry.tier === "same_class" && family.includes(entry.language));
    const inFamily = matches.filter((match) => family.includes(match.row.language));
    if (students.length === 0 || inFamily.length === 0) return [];

    const cells = new Map<string, Match>();
    for (const match of inFamily) {
      const { row, other } = match;
      if (other.tier === "same_class") {
        cells.set(`${row.submission_id}:${other.submission_id}`, match);
        cells.set(`${other.submission_id}:${row.submission_id}`, flip(match));
      } else {
        cells.set(`${row.submission_id}:${other.tier}`, match);
      }
    }
    const rows = putSimilarTogether(students, inFamily);
    const tiers = (["historical", "seed"] as const).filter((tier) => inFamily.some((match) => match.other.tier === tier));
    return [
      {
        title: family.map((language) => LANGUAGE_LABEL[language]).join(" và "),
        rows,
        columns: [
          ...rows.map((entry, i) => ({ key: entry.submission_id, label: String(i + 1) })),
          ...tiers.map((tier) => ({ key: tier, label: TIER_LABEL[tier], tier })),
        ],
        cell: (row, column) => cells.get(`${row.submission_id}:${column.key}`),
      },
    ];
  });
}

/**
 * Xếp các bài giống nhau đứng cạnh nhau, để một nhóm chép bài hiện thành một khối đậm màu trên đường chéo.
 * Xét từng cặp từ giống nhất trở xuống, nối hai dãy đang chứa hai bài đó lại, quay đầu dãy sao cho hai bài gần nhau.
 */
function putSimilarTogether(students: ScanEntry[], matches: Match[]): ScanEntry[] {
  const chainOf = new Map(students.map((entry) => [entry.submission_id, [entry]]));
  const close = matches
    .filter((match) => match.other.tier === "same_class" && match.similarity >= STEPS[0]!)
    .sort((a, b) => b.similarity - a.similarity);
  for (const { row, other } of close) {
    const left = chainOf.get(row.submission_id)!;
    const right = chainOf.get(other.submission_id)!;
    if (left === right) continue;
    if (left[0] === row) left.reverse();
    if (right.at(-1) === other) right.reverse();
    left.push(...right);
    for (const entry of right) chainOf.set(entry.submission_id, left);
  }
  // Set giữ thứ tự thêm vào: nhóm có cặp giống nhất đứng đầu, bài không giống ai đứng cuối.
  const chains = new Set([...close.map((match) => chainOf.get(match.row.submission_id)!), ...chainOf.values()]);
  return [...chains].flat();
}

/** Các dòng cần tô ở một bài. Dòng trống hoặc chỉ có dấu ngoặc nằm giữa hai dòng được tô thì tô luôn cho liền mạch. */
export function linesToMark(source: string, matched: number[]): number[] {
  const text = source.split("\n");
  const marked = [...new Set(matched)].sort((a, b) => a - b);
  return marked.flatMap((line, i) => {
    const next = marked[i + 1] ?? line;
    const between = Array.from({ length: next - line - 1 }, (_, n) => line + 1 + n);
    return between.every((n) => /^[\s{}()[\];,]*$/.test(text[n - 1] ?? "")) ? [line, ...between] : [line];
  });
}

/** Dòng tương ứng ở bài bên kia. Bấm vào dòng không trùng thì lấy dòng trùng gần nhất phía trên. */
export function counterpart(lines: LinePair[], line: number): number | undefined {
  return lines.filter(([mine]) => mine <= line).sort((a, b) => b[0] - a[0] || a[1] - b[1])[0]?.[1];
}
