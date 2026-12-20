export function OdometerNumber({ value, className = "" }: { value: string; className?: string }) {
  return (
    <span key={value} className={`odometer-tick tabular-nums-mono inline-block ${className}`}>
      {value}
    </span>
  );
}
