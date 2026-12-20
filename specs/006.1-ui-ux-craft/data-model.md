# Data Model: UI/UX Craft

Schema: none. No new tables. ADR-007 does not apply.

## UiPreferences (localStorage `insider.ui.prefs`)
Existing: `theme`, `density`, `railExpanded`, `tablePrefs`, `savedScreenDraft`.

Added:
- `recentEtfs`: `{ symbol: string, name?: string, viewedAt: string }[]` newest first, length capped by `ui.recent_etf_limit`.

## UiConfig (existing `ui` group)
| Key | Type | Default |
|---|---|---|
| palette_search_debounce_ms | int | 200 |
| motion_fast_ms | int | 150 |
| motion_base_ms | int | 220 |
| motion_slow_ms | int | 340 |
| hold_confirm_ms | int | 900 |
| recent_etf_limit | int | 6 |

## MotionTokens
Resolved durations and easings consumed by primitives. Reduced-motion zeros travel, not state.

## HoldConfirm
`durationMs`, `progress 0..1`, `completed bool`. Early release resets progress.

## PageAction
`page`, `primaryLabel`, `stickyOnNarrow`.
