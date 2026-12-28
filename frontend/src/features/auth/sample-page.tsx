import { PenNote } from "@/components/pen";

const CODE = [
  { indent: 0, text: "n, k = map(int, input().split())" },
  { indent: 0, text: "a = list(map(int, input().split()))" },
  { indent: 0, text: "for i in range(n):", marked: true },
  { indent: 4, text: "for j in range(i + 1, n):", marked: true },
  { indent: 8, text: "if a[i] + a[j] == k:" },
  { indent: 12, text: "print(i, j)" },
];

/** Một trang bài làm đã được phê: cho thấy ngay hệ thống làm gì trước khi đăng nhập. */
export function SamplePage() {
  return (
    <figure className="w-full max-w-xl">
      <div className="o-ly relative rounded-sheet border border-violet-200 pt-[43px] pr-5 pb-9 pl-[4.5rem] [--cell:8px]">
        <span aria-hidden className="absolute inset-y-0 left-12 w-px bg-pen/50" />
        <pre className="overflow-x-auto font-mono text-sm leading-8 text-ink">
          <code>
            {CODE.map(({ indent, text, marked }) => (
              <span key={text} className="block">
                {" ".repeat(indent)}
                <span className={marked ? "underline decoration-pen decoration-wavy decoration-from-font underline-offset-[5px]" : ""}>
                  {text}
                </span>
              </span>
            ))}
          </code>
        </pre>
        <PenNote className="mt-5 -rotate-1">
          Khi n = 100 000, hai vòng lặp này chạy bao nhiêu lần? Có cách nào nhớ những số đã đi qua để khỏi tìm lại không?
        </PenNote>
      </div>
      <figcaption className="mt-4 max-w-prose text-ink-soft">
        Bài nộp được chấm tự động ngay. Khi còn sai, trợ lý AI đặt câu hỏi gợi mở chứ không đưa sẵn lời giải.
      </figcaption>
    </figure>
  );
}
