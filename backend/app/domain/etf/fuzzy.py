"""Single-edit search matching for ETF symbols and names."""

from __future__ import annotations

import re

_TOKEN = re.compile(r"[a-z0-9]+")


def within_one_edit(left: str, right: str) -> bool:
    if left == right:
        return True
    if abs(len(left) - len(right)) > 1:
        return False
    if len(left) == len(right):
        diffs = [i for i, (a, b) in enumerate(zip(left, right, strict=True)) if a != b]
        if len(diffs) == 1:
            return True
        if len(diffs) == 2:
            i, j = diffs
            return j == i + 1 and left[i] == right[j] and left[j] == right[i]
        return False
    shorter, longer = (left, right) if len(left) < len(right) else (right, left)
    i = j = skips = 0
    while i < len(shorter) and j < len(longer):
        if shorter[i] == longer[j]:
            i += 1
            j += 1
        else:
            skips += 1
            j += 1
            if skips > 1:
                return False
    return True


def fuzzy_contains(haystack: str, needle: str) -> bool:
    text = haystack.casefold()
    query = needle.strip().casefold()
    if not query:
        return True
    if query in text:
        return True
    if len(query) < 3:
        return False
    tokens = _TOKEN.findall(text)
    return any(within_one_edit(token, query) for token in tokens) or within_one_edit(text, query)
