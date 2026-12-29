import { describe, expect, it } from "vitest";
import type { Language, PlagiarismPair, PlagiarismScan, ScanEntry, Tier } from "@/lib/types";
import { buildMatrices, counterpart, linesToMark, readMatches, stepOf } from "./matrix";

const entry = (id: string, language: Language = "python", tier: Tier = "same_class"): ScanEntry => ({
  submission_id: id,
  label: id.toUpperCase(),
  language,
  tier,
  source_code: "",
});
const pair = (a: string, b: string, similarity: number, tier: Tier = "same_class"): PlagiarismPair => ({
  submission_a: a,
  submission_b: b,
  similarity,
  tier,
  matched_lines: [[1, 2]],
});
const scan = (entries: ScanEntry[], pairs: PlagiarismPair[], threshold = 0.5): PlagiarismScan => ({
  problem_id: "p",
  threshold,
  entries,
  pairs,
  skipped: [],
});

describe("Dựng ma trận", () => {
  it("điền cả hai phía của đường chéo và đổi thứ tự dòng cho khớp với bài ở hàng", () => {
    const [matrix] = buildMatrices(scan([entry("a"), entry("b")], [pair("a", "b", 0.6)]));
    const [a, b] = matrix!.rows;
    const at = (row: number, column: number) => matrix!.cell(matrix!.rows[row]!, matrix!.columns[column]!);
    expect(at(0, 0)).toBeUndefined();
    expect(at(0, 1)).toMatchObject({ row: a, other: b, similarity: 0.6, lines: [[1, 2]], flagged: true });
    expect(at(1, 0)).toMatchObject({ row: b, other: a, similarity: 0.6, lines: [[2, 1]], flagged: true });
  });

  it("đưa các bài giống nhau về cạnh nhau, nhóm giống nhất lên đầu", () => {
    const names = ["a", "b", "c", "d", "e", "f"];
    const pairs = [pair("b", "f", 0.4), pair("a", "e", 0.9), pair("c", "e", 0.7), pair("a", "d", 0.05)];
    const [matrix] = buildMatrices(scan(names.map((name) => entry(name)), pairs));
    expect(matrix!.rows.map((row) => row.submission_id).join("")).toMatch(/^(aec|cea)(bf|fb)d$/);
    expect(matrix!.columns.map((column) => column.label)).toEqual(["1", "2", "3", "4", "5", "6"]);
  });

  it("chỉ thêm cột khóa trước, mã mẫu khi có dữ liệu", () => {
    const entries = [entry("a"), entry("b"), entry("x", "python", "seed")];
    const [matrix] = buildMatrices(scan(entries, [pair("a", "b", 0.1), pair("a", "x", 0.8, "seed")]));
    expect(matrix!.columns.at(-1)).toEqual({ key: "seed", label: "Mã mẫu", tier: "seed" });
    expect(matrix!.columns).toHaveLength(3);
    expect(matrix!.rows).toHaveLength(2);
  });

  it("tách riêng từng ngôn ngữ, riêng C và C++ chung một ma trận", () => {
    const entries = [entry("a"), entry("b"), entry("c", "c"), entry("d", "cpp"), entry("e", "java")];
    const matrices = buildMatrices(scan(entries, [pair("a", "b", 0.2), pair("c", "d", 0.3)]));
    expect(matrices.map((matrix) => matrix.title)).toEqual(["Python", "C và C++"]);
  });

  it("đúng bằng ngưỡng cũng tính là cần xem", () => {
    const [match] = readMatches(scan([entry("a"), entry("b")], [pair("a", "b", 0.5)]));
    expect(match!.flagged).toBe(true);
  });

  it("đổi màu đúng ở các mốc", () => {
    expect([0, 0.149, 0.15, 0.3, 0.5, 0.75, 1].map(stepOf)).toEqual([0, 0, 1, 2, 3, 4, 4]);
  });
});

describe("Dòng cần tô", () => {
  it("lấp dòng trống và dòng chỉ có ngoặc nằm giữa, không lấp dòng có mã", () => {
    const source = "int f() {\n  a();\n}\n\n  b();\n  c();\n  d();\n}";
    expect(linesToMark(source, [5, 2, 2, 7])).toEqual([2, 3, 4, 5, 7]);
  });

  it("bấm dòng không trùng thì nhảy theo dòng trùng gần nhất phía trên", () => {
    const lines: [number, number][] = [[4, 9], [2, 7], [4, 8]];
    expect([1, 2, 3, 4, 10].map((line) => counterpart(lines, line))).toEqual([undefined, 7, 7, 8, 8]);
  });
});
