import { ChevronLeft } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

interface PageHeaderProps {
  title: string;
  description?: ReactNode;
  actions?: ReactNode;
  back?: { href: string; label: string };
}

export function PageHeader({ title, description, actions, back }: PageHeaderProps) {
  return (
    <header className="mb-6">
      {back && (
        <Link href={back.href} className="mb-2 -ml-1 inline-flex items-center gap-1 text-violet-700 hover:underline">
          <ChevronLeft aria-hidden className="size-4" />
          {back.label}
        </Link>
      )}
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
        <div className="min-w-0">
          <h1 className="text-[1.625rem] font-bold tracking-[-0.015em]">{title}</h1>
          {description && <div className="mt-1 max-w-prose text-ink-soft">{description}</div>}
        </div>
        {actions && <div className="flex flex-wrap gap-3">{actions}</div>}
      </div>
    </header>
  );
}

export function Sheet({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`rounded-sheet border border-rule bg-paper ${className}`}>{children}</section>;
}

export function EmptyState({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="o-ly rounded-sheet border border-rule px-6 py-12 text-center">
      <div className="mx-auto max-w-md rounded-sheet bg-paper px-6 py-5">
        <p className="text-lg font-semibold">{title}</p>
        {children && <div className="mt-1 text-ink-soft">{children}</div>}
        {action && <div className="mt-4 flex justify-center">{action}</div>}
      </div>
    </div>
  );
}

export function LoadingRows({ rows = 4, label = "Đang tải" }: { rows?: number; label?: string }) {
  return (
    <div role="status" className="divide-y divide-rule rounded-sheet border border-rule bg-paper">
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} aria-hidden className="flex items-center gap-6 px-5 py-4">
          <div className="h-4 w-2/5 animate-pulse rounded-sheet bg-violet-100" />
          <div className="h-4 w-1/5 animate-pulse rounded-sheet bg-violet-50" />
        </div>
      ))}
    </div>
  );
}
