# Research: UI/UX Craft

## Sources

| Reel | What it teaches | Decision |
|---|---|---|
| [10 high-craft transitions](https://www.instagram.com/p/Dg_YniKNg2k/) | Toggle squash, hold to confirm, magnetic button, tab pill glide, skeleton handoff, button to progress, origin-aware menu, search expand, velocity tilt, liquid heart | Adopt hold, squash, pill, skeleton, button progress, origin menu, search expand. Skip magnetic, velocity, liquid heart. |
| [10 UI/UX tips](https://www.instagram.com/p/DgOXXIOtR2O/) | Pulse to confirm, expand same element, crossfade icons with blur, rubber-band, reveal with masks, stage the focus, Fitts, Hick, Doherty. Tip 10 hidden. | Adopt confirm pulse/hold, expand-in-place, icon crossfade, focus staging, larger hit targets, fewer competing actions, pending under 400ms feels instant. Tip 10 out of scope. |
| [10 more transitions](https://www.instagram.com/p/DhB18uut7Kn/) | Dark-mode wipe, number odometer, text decode, drag lift, avatar fan-out, toast stack, swipe actions, checkmark draw, carousel depth, delete collapse | Adopt wipe, odometer, toast stack, checkmark, delete collapse. Swipe only as optional narrow-row affordance if a delete exists. Skip decode, drag lift, avatars, carousel. |
| [10 ecommerce UX tips](https://www.instagram.com/p/Dg5dwfkizu0/) | Sticky action bar, one primary button, total price upfront, live preview, forgiving search, icon labels, inline validation, address autocomplete, smart defaults, recently viewed | Adopt all except address autocomplete. Map "total price" to SIP quota plus charges. |
| [17 polish tips](https://www.instagram.com/p/Dg2mDu4Rx75/) | Alignment, meta tags, 24fps, same-hue shades, button rows, eased gradients, slashed zeros, group fades, highlights, design system, focus ring, no sideways scroll, type size, urgency words, svh, tinted shadows, hanging quotes | Adopt as a polish checklist on the 006 system. |

## Why console craft

INSIDER is a paper-trading console used many times a day. Motion that answers "did that register?" is useful. Motion that leans toward the cursor or sloshes like a toy makes the console feel slow. 006 already requires reduced motion, WCAG AA, and single-flight actions. 006.1 adds craft on that contract.

## Config

`ui.palette_search_debounce_ms` already exists. Hold time, motion durations, and recent-ETF limit are values an operator may tune, so they join the `ui` group.

## Search

Client-side forgiving match is enough for palette page names and the current screener page. Server `/search` stays as-is; the palette still queries it, then ranks local fuzzy hits for nav labels.

## Recently viewed

Browser localStorage under existing `insider.ui.prefs`. No new table. ADR-007 does not apply.
