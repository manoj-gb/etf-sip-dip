export function CheckDraw({ label = "Done" }: { label?: string }) {
  return (
    <span className="inline-flex items-center gap-1 text-up" role="status">
      <svg viewBox="0 0 16 16" className="h-4 w-4" aria-hidden="true">
        <path
          d="M3 8.5 6.2 12 13 4"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="check-draw"
        />
      </svg>
      <span className="text-label">{label}</span>
    </span>
  );
}
