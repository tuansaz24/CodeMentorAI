import { ButtonLink } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/page";

export default function NotFound() {
  return (
    <main className="mx-auto max-w-2xl px-4 py-16">
      <EmptyState
        title="Không có trang này"
        action={
          <ButtonLink variant="primary" href="/">
            Về trang chính
          </ButtonLink>
        }
      >
        Đường dẫn có thể đã đổi, hoặc lớp hay bài tập đã bị xóa.
      </EmptyState>
    </main>
  );
}
