import { describe, expect, it } from "vitest";
import { safeNext } from "./session";

describe("safeNext", () => {
  it.each(["/student", "/lecturer/classes/1?tab=a"])("giữ đường dẫn nội bộ %s", (path) => {
    expect(safeNext(path)).toBe(path);
  });
  it.each([null, "", "https://xau.example", "//xau.example", "/\\xau.example", "javascript:alert(1)"])(
    "bỏ địa chỉ ngoài %s",
    (path) => expect(safeNext(path)).toBeNull(),
  );
});
