import { CircleAlert } from "lucide-react";
import { useId, type ComponentProps, type ReactNode } from "react";

const CONTROL =
  "w-full rounded-control border bg-paper px-3 text-ink placeholder:text-ink-soft/70 disabled:bg-desk disabled:text-ink-soft";
const border = (error?: string) => (error ? "border-pen" : "border-rule-strong");

interface FieldShellProps {
  label: string;
  hint?: ReactNode;
  error?: string;
  className?: string;
}

function useFieldIds(hint: ReactNode, error?: string) {
  const id = useId();
  const describedBy = [error && `${id}-error`, hint && `${id}-hint`].filter(Boolean).join(" ") || undefined;
  return { id, describedBy };
}

function FieldShell({ id, label, hint, error, className = "", children }: FieldShellProps & { id: string; children: ReactNode }) {
  return (
    <div className={`flex flex-col gap-1.5 ${className}`}>
      <label htmlFor={id} className="font-medium">
        {label}
      </label>
      {children}
      {hint && (
        <p id={`${id}-hint`} className="text-sm text-ink-soft">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${id}-error`} className="flex items-start gap-1.5 text-sm text-pen">
          <CircleAlert aria-hidden className="mt-0.5 size-4 shrink-0" />
          {error}
        </p>
      )}
    </div>
  );
}

export function TextField({ label, hint, error, className, suffix, ...rest }: FieldShellProps & ComponentProps<"input"> & { suffix?: string }) {
  const { id, describedBy } = useFieldIds(hint, error);
  return (
    <FieldShell id={id} label={label} hint={hint} error={error} className={className}>
      <div className="relative">
        <input
          id={id}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          className={`${CONTROL} ${border(error)} h-10 ${suffix ? "pr-14" : ""}`}
          {...rest}
        />
        {suffix && (
          <span aria-hidden className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-sm text-ink-soft">
            {suffix}
          </span>
        )}
      </div>
    </FieldShell>
  );
}

export function TextAreaField({ label, hint, error, className, mono = false, ...rest }: FieldShellProps & ComponentProps<"textarea"> & { mono?: boolean }) {
  const { id, describedBy } = useFieldIds(hint, error);
  return (
    <FieldShell id={id} label={label} hint={hint} error={error} className={className}>
      <textarea
        id={id}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        className={`${CONTROL} ${border(error)} py-2 leading-relaxed ${mono ? "font-mono text-sm" : ""}`}
        {...rest}
      />
    </FieldShell>
  );
}

export function SelectField({ label, hint, error, className, children, ...rest }: FieldShellProps & ComponentProps<"select">) {
  const { id, describedBy } = useFieldIds(hint, error);
  return (
    <FieldShell id={id} label={label} hint={hint} error={error} className={className}>
      <select
        id={id}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        className={`${CONTROL} ${border(error)} h-10`}
        {...rest}
      >
        {children}
      </select>
    </FieldShell>
  );
}

export function CheckField({ label, hint, ...rest }: { label: string; hint?: ReactNode } & ComponentProps<"input">) {
  const id = useId();
  return (
    <div className="flex items-start gap-3">
      <input
        id={id}
        type="checkbox"
        aria-describedby={hint ? `${id}-hint` : undefined}
        className="mt-1 size-4 accent-violet-600"
        {...rest}
      />
      <div>
        <label htmlFor={id} className="font-medium">
          {label}
        </label>
        {hint && (
          <p id={`${id}-hint`} className="text-sm text-ink-soft">
            {hint}
          </p>
        )}
      </div>
    </div>
  );
}
