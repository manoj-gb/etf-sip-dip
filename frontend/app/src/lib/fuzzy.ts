/** True when `query` is empty, a substring, or one edit/transposition away from a token. */
export function fuzzyMatch(haystack: string, query: string): boolean {
  const text = haystack.trim().toLowerCase();
  const needle = query.trim().toLowerCase();
  if (!needle) return true;
  if (text.includes(needle)) return true;
  const tokens = text.split(/[^a-z0-9]+/).filter(Boolean);
  return (
    tokens.some((token) => editDistance(token, needle) <= 1) || editDistance(text, needle) <= 1
  );
}

export function editDistance(a: string, b: string): number {
  if (a === b) return 0;
  if (Math.abs(a.length - b.length) > 1) return 2;
  if (a.length === b.length) {
    let diffs = 0;
    let first = -1;
    for (let i = 0; i < a.length; i += 1) {
      if (a[i] !== b[i]) {
        diffs += 1;
        if (first === -1) first = i;
        if (diffs > 2) return 2;
      }
    }
    if (diffs === 2 && first >= 0 && a[first] === b[first + 1] && a[first + 1] === b[first]) {
      return 1;
    }
    return diffs;
  }
  const longer = a.length > b.length ? a : b;
  const shorter = a.length > b.length ? b : a;
  let i = 0;
  let j = 0;
  let skips = 0;
  while (i < longer.length && j < shorter.length) {
    if (longer[i] === shorter[j]) {
      i += 1;
      j += 1;
    } else {
      skips += 1;
      i += 1;
      if (skips > 1) return 2;
    }
  }
  return skips + (longer.length - i);
}
