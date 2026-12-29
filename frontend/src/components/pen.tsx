import type { ReactNode } from "react";

const LOOP = "M150 9C104-1 34 4 13 32c-20 28 22 50 82 52 58 2 98-14 98-41C193 16 139 3 88 9";

/** Vòng khoanh vẽ tay quanh một nội dung ngắn. `tone` là màu bút: đỏ cho chỗ cần sửa, xanh cho bài đúng. */
export function PenCircle({ tone, children }: { tone: "pen" | "pass"; children: ReactNode }) {
  return (
    <span className="relative inline-flex items-center justify-center px-7 py-4">
      <svg
        aria-hidden
        viewBox="0 0 200 90"
        preserveAspectRatio="none"
        className={`absolute inset-0 size-full overflow-visible ${tone === "pen" ? "stroke-pen" : "stroke-pass"}`}
      >
        <path
          pathLength={1}
          className="pen-stroke"
          d={LOOP}
          fill="none"
          strokeWidth="2.5"
          strokeLinecap="round"
          vectorEffect="non-scaling-stroke"
        />
      </svg>
      <span className="relative">{children}</span>
    </span>
  );
}

/** Nét khoanh đỏ quanh một ô nhỏ có nền màu. Lớp trắng nằm dưới giữ cho nét bút nổi trên nền đậm. */
export function PenRing() {
  return (
    <svg
      aria-hidden
      viewBox="0 0 200 90"
      preserveAspectRatio="none"
      className="pointer-events-none absolute -inset-1 size-[calc(100%+0.5rem)] overflow-visible"
    >
      {[
        { tone: "stroke-paper", width: 6 },
        { tone: "stroke-pen", width: 2.5 },
      ].map(({ tone, width }) => (
        <path key={tone} d={LOOP} className={tone} fill="none" strokeWidth={width} strokeLinecap="round" vectorEffect="non-scaling-stroke" />
      ))}
    </svg>
  );
}

/** Lời phê viết bằng bút đỏ. */
export function PenNote({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <p className={`font-pen text-[1.0625rem] leading-[2] text-pen ${className}`}>{children}</p>;
}
