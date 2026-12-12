import { Check, Copy } from "lucide-react";
import { useState } from "react";

export interface DiffEntry {
  path: string;
  before: string;
  after: string;
}

/**
 * Config / replay diff viewer. Always displays explicit +/- prefixes so colour is never sole signal.
 */
export function DiffViewer({ entries }: { entries: readonly DiffEntry[] }) {
  return (
    <div
      tabIndex={0}
      className="overflow-x-auto rounded-panel border border-border bg-panel font-mono text-table"
    >
      <div className="divide-y divide-border">
        {entries.map((entry) => {
          const changed = entry.before !== entry.after;
          return (
            <div key={entry.path} className="px-3 py-2">
              <p className="text-label text-text-muted">{entry.path}</p>
              {changed ? (
                <div className="mt-1 space-y-0.5">
                  <p className="text-down">- {entry.before}</p>
                  <p className="text-up">+ {entry.after}</p>
                </div>
              ) : (
                <p className="mt-1 text-text-muted">&nbsp; {entry.after} (unchanged)</p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function CodeBlock({ code, language = "json" }: { code: string; language?: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard unavailable in restricted contexts
    }
  };

  return (
    <div className="overflow-hidden rounded-panel border border-border bg-panel">
      <div className="flex items-center justify-between border-b border-border bg-raised px-3 py-1.5">
        <span className="font-mono text-label uppercase text-text-muted">{language}</span>
        <button
          type="button"
          onClick={() => void handleCopy()}
          className="inline-flex items-center gap-1 rounded-control px-2 py-0.5 text-label text-text-primary hover:bg-panel hover:text-text-heading"
        >
          {copied ? (
            <>
              <Check className="h-3 w-3 text-up" aria-hidden="true" />
              Copied
            </>
          ) : (
            <>
              <Copy className="h-3 w-3" aria-hidden="true" />
              Copy
            </>
          )}
        </button>
      </div>
      <pre tabIndex={0} className="overflow-x-auto p-3 font-mono text-table text-text-primary">
        <code>{code}</code>
      </pre>
    </div>
  );
}
