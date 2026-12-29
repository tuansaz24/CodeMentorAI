"use client";

import { FileStack, GraduationCap, History, LogOut, NotebookPen, ScanSearch, Settings2, Users } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { USE_MOCK } from "@/lib/api";
import { ROLE_LABEL } from "@/lib/format";
import { HOME_BY_ROLE, useSession, useUser } from "@/lib/session";
import type { Role } from "@/lib/types";
import { Wordmark } from "./logo";
import { Button } from "./ui/button";

interface NavItem {
  href: string;
  label: string;
  icon: typeof Users;
}

const TEACHING: NavItem[] = [
  { href: "/lecturer", label: "Lớp học", icon: GraduationCap },
  { href: "/lecturer/submissions", label: "Bài nộp", icon: FileStack },
  { href: "/lecturer/plagiarism", label: "Đối chiếu mã nguồn", icon: ScanSearch },
];

const NAV: Record<Role, NavItem[]> = {
  student: [
    { href: "/student", label: "Bài tập", icon: NotebookPen },
    { href: "/student/submissions", label: "Bài đã nộp", icon: History },
  ],
  lecturer: TEACHING,
  admin: [
    { href: "/admin", label: "Tài khoản", icon: Users },
    { href: "/admin/system", label: "Cấu hình hệ thống", icon: Settings2 },
    ...TEACHING,
  ],
};

/** Mục đang mở là mục có đường dẫn khớp dài nhất, nên trang con không làm sáng nhầm mục cha. */
function activeHref(items: NavItem[], pathname: string): string | undefined {
  return items
    .filter(({ href }) => pathname === href || pathname.startsWith(`${href}/`))
    .sort((a, b) => b.href.length - a.href.length)[0]?.href;
}

export function AppShell({ children }: { children: ReactNode }) {
  const user = useUser();
  const { logout } = useSession();
  const pathname = usePathname();
  const items = NAV[user.role];
  const active = activeHref(items, pathname);

  return (
    <div className="lg:grid lg:min-h-dvh lg:grid-cols-[16rem_minmax(0,1fr)]">
      <a
        href="#noi-dung"
        className="sr-only z-50 rounded-control bg-violet-600 px-4 py-2 text-white focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
      >
        Đến nội dung chính
      </a>
      <div className="border-b border-rule bg-paper lg:sticky lg:top-0 lg:flex lg:h-dvh lg:flex-col lg:border-r lg:border-b-0">
        <div className="flex items-center justify-between gap-4 px-4 pt-4 lg:px-5 lg:pt-6">
          <Link href={HOME_BY_ROLE[user.role]} className="rounded-control">
            <Wordmark />
          </Link>
          <Button size="sm" variant="quiet" className="lg:hidden" icon={<LogOut aria-hidden className="size-4" />} onClick={logout}>
            Đăng xuất
          </Button>
        </div>

        {/* Nhãn vở: cho biết đang dùng tài khoản của ai */}
        <dl className="mx-4 mt-3 flex flex-wrap gap-x-5 border-violet-600 text-sm lg:mx-5 lg:mt-6 lg:block lg:rounded-sheet lg:border-3 lg:border-double lg:px-3.5 lg:py-2.5">
          <div>
            <dt className="sr-only text-ink-soft lg:not-sr-only">Họ và tên</dt>
            <dd className="font-semibold lg:border-b lg:border-dotted lg:border-rule-strong lg:pb-1">{user.full_name}</dd>
          </div>
          <div className="lg:mt-2">
            <dt className="sr-only text-ink-soft lg:not-sr-only">Vai trò</dt>
            <dd className="text-ink-soft lg:font-semibold lg:text-ink">{ROLE_LABEL[user.role]}</dd>
          </div>
        </dl>

        <nav aria-label="Chức năng" className="mt-3 lg:mt-6 lg:flex-1 lg:overflow-y-auto">
          <ul className="flex gap-1 overflow-x-auto px-3 pb-3 lg:flex-col lg:pb-0">
            {items.map(({ href, label, icon: Icon }) => (
              <li key={href} className="shrink-0">
                <Link
                  href={href}
                  aria-current={href === active ? "page" : undefined}
                  className="flex min-h-10 items-center gap-2.5 rounded-control px-3 font-medium text-ink-soft transition-colors hover:bg-violet-50 hover:text-violet-700 aria-[current=page]:bg-violet-100 aria-[current=page]:text-violet-700"
                >
                  <Icon aria-hidden className="size-[1.125rem]" />
                  {label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>

        <div className="hidden px-3 py-4 lg:block">
          <Button variant="quiet" className="w-full justify-start px-3" icon={<LogOut aria-hidden className="size-[1.125rem]" />} onClick={logout}>
            Đăng xuất
          </Button>
        </div>
      </div>

      <div className="min-w-0">
        {USE_MOCK && <MockBanner />}
        <main id="noi-dung" className="mx-auto max-w-6xl px-4 py-6 sm:px-6 lg:px-10 lg:py-9">
          {children}
        </main>
      </div>
    </div>
  );
}

export function MockBanner() {
  return (
    <p className="border-b border-wait/35 bg-wait-soft px-4 py-2 text-center text-sm text-wait">
      <strong className="font-semibold">Dữ liệu mẫu.</strong> Trang này không gọi máy chủ; kết quả chấm và nhận xét là ví dụ dựng sẵn.
    </p>
  );
}
