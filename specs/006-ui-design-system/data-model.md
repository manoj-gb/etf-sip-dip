# Data Model: UI Design System

No database tables. Client-side models only.

## DesignTokens
`color: Record<TokenName, {dark: hex, light: hex}>`, `font: {ui, display, mono}`, `space: number[]`, `radius: {control, panel}`, `chart: {up, down, grid, sma[]}`.

## UiPreferences (localStorage)
`theme: dark|light|system` (default dark), `density: compact|comfortable`, `railExpanded: bool`, `tablePrefs: Record<tableId, {columns[], sort}>`, `savedScreenDraft`.

## ConfigFieldSchema (from backend JSON Schema)
`path`, `type`, `default`, `min/max`, `enum`, `description`, `group`, `unit`, `isOverridden`.

## ViewState
`status: loading|empty|error|ready|stale`, `correlationId?`, `lastUpdated?`.
