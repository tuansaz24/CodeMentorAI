import { LoaderCircle } from "lucide-react";
import Link from "next/link";
import type { ComponentProps, ReactNode } from "react";

type Variant = "primary" | "secondary" | "quiet" | "danger";
type Size = "md" | "sm";

const BASE =
  "inline-flex items-center justify-center gap-2 rounded-control border font-medium whitespace-nowrap transition-colors disabled:cursor-not-allowed disabled:opacity-55";
const VARIANTS: Record<Variant, string> = {
  primary: "border-violet-600 bg-violet-600 text-white enabled:hover:border-violet-700 enabled:hover:bg-violet-700",
  secondary: "border-rule-strong bg-paper text-ink enabled:hover:bg-violet-50",
  quiet: "border-transparent bg-transparent text-violet-700 enabled:hover:bg-violet-100",
  danger: "border-pen bg-paper text-pen enabled:hover:bg-pen-soft",
};
const SIZES: Record<Size, string> = { md: "min-h-10 px-4 text-[0.9375rem]", sm: "min-h-8 px-3 text-sm" };

export const buttonClass = (variant: Variant = "secondary", size: Size = "md", extra = ""): string =>
  `${BASE} ${VARIANTS[variant]} ${SIZES[size]} ${extra}`;

interface ButtonProps extends ComponentProps<"button"> {
  variant?: Variant;
  size?: Size;
  busy?: boolean;
  icon?: ReactNode;
}

export function Button({
  variant = "secondary",
  size = "md",
  busy = false,
  icon,
  type = "button",
  className = "",
  disabled,
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      className={buttonClass(variant, size, className)}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      {...rest}
    >
      {busy ? <LoaderCircle aria-hidden className="size-4 animate-spin" /> : icon}
      {children}
    </button>
  );
}

interface ButtonLinkProps extends ComponentProps<typeof Link> {
  variant?: Variant;
  size?: Size;
  icon?: ReactNode;
}

export function ButtonLink({ variant = "secondary", size = "md", icon, className = "", children, ...rest }: ButtonLinkProps) {
  const hover = variant === "primary" ? "hover:border-violet-700 hover:bg-violet-700" : "hover:bg-violet-50";
  return (
    <Link className={buttonClass(variant, size, `${hover} ${className}`)} {...rest}>
      {icon}
      {children}
    </Link>
  );
}

/** Nút chỉ có biểu tượng: luôn cần `label` để người dùng trình đọc màn hình và chuột biết nút làm gì. */
export function IconButton({ label, className = "", children, ...rest }: ComponentProps<"button"> & { label: string }) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={`inline-flex size-9 items-center justify-center rounded-control text-ink-soft transition-colors hover:bg-violet-100 hover:text-violet-700 disabled:opacity-50 ${className}`}
      {...rest}
    >
      {children}
    </button>
  );
}
