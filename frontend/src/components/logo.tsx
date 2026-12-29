/** Dấu nhận diện: một ô ly với nét bút chấm đúng. */
export function LogoMark({ className = "size-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" aria-hidden className={className}>
      <rect x="1" y="1" width="30" height="30" rx="3" className="fill-paper stroke-violet-600" strokeWidth="2" />
      <path d="M11 1v30M21 1v30M1 11h30M1 21h30" className="stroke-violet-200" strokeWidth="1" />
      <path d="m8 17 5.5 6L25 8" fill="none" className="stroke-pen" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Wordmark() {
  return (
    <span className="inline-flex items-center gap-2.5">
      <LogoMark />
      <span className="text-lg font-bold tracking-[-0.02em]">CodeMentor AI</span>
    </span>
  );
}
