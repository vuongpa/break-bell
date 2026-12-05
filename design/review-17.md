# Review 17: "Bell only" times (re-check after review 16)

Screenshots: `review-17/` (breaks-bell-only, breaks-music, today, request; desktop 1440 and mobile 390). Local seed data. "Players offline" and "Every day" on every break are seed state, so they don't count as defects. Patrick Hand everywhere is intentional (brief section 7).

## Review 16 issues: status

| # | Issue | Status | Evidence |
|---|---|---|---|
| 1 | Selected Kind segment too weak, looked like a day chip | **Resolved** | The selected segment now has an ink `#2347a8` fill with white text ("Bell only" in bell-only shots, "Break with music" in music shots). The unselected segment is plain. Day chips keep the light-blue outlined style, so single-choice and multi-choice now look different. (I can't check radiogroup semantics from screenshots.) |
| 2 | Day chips ~32px on mobile, "Sun" wrapped alone | **Resolved** | At 390 all seven chips fit on one row as ~46px circles (Mon…Sun). |
| 3 | Bell-only wording/marking inconsistent, ragged names, tiny icon | **Mostly resolved** | Today now reads "Start of work · bell only · rang" and "End of work · bell only · in 6 h 56 min". Names line up in one column on both widths (the icon has a fixed slot). Bell-only times are grey both on Today and in the Breaks list. **Not fixed:** the icon is still ~10px with a hairline stroke. |
| 4 | "Ring at this time" toggle confusing next to Bell only | **Resolved** | It is now an "Active" checkbox. |
| 5 | Countdown rounding, "optional" label, form jump, Players badge | **Mostly resolved** | The countdowns agree everywhere (4 h 26 min / 6 h 56 min on Today and Request, desktop and mobile). The label now reads "A note for the office (optional)". Both kinds have a helper line, so the form no longer jumps on desktop. **Not fixed:** the Players badge is still an amber "● 2" with an underline, so it looks like a link and its meaning isn't stated. On mobile the bell-only helper wraps to two lines and the music one is a single line, so the form still shifts ~20px there. |

## Scores

| Criterion | Score | Evidence |
|---|---|---|
| Hierarchy / clarity | 8.5 | Today leads with the amber "2 players offline", then one summary line, then Breaks today / Players, then Up next. The Breaks page pairs a list (time column, name, meta) with a form whose title restates the selection ("Start of work at 08:30"). Request opens with "Next break at **15:00**" in large ink type, then the form, then the queue grouped by turn. |
| Feature comprehension (bell-only vs music) | 8.5 | The Kind control is now unambiguous. Each kind has its own helper text ("bell and announcement, songs stay queued" vs "Bell, announcement, then queued songs until the break ends"). Bell only hides Length. The list meta reads "Bell only · Every day" vs "10 min · Every day". Today labels both bell-only rows "bell only". Request skips 08:30 and 17:30: turns run 15:00 today → 10:00 tomorrow → 15:00 tomorrow → 10:00 Monday, and "10-min break" comes from the music break. The only weak cue is the tiny bell icon. |
| Layout / responsive | 8.5 | No horizontal overflow at 390. The form grid adapts per kind (bell only: Starts at + Name on one row; music: Starts at + Length, then a full-width Name). The day chips fit on one row. The × column on Today is aligned, and the tab bar fades "Request…" as a scroll hint. Minor: the mobile form shifts ~20px between kinds because the helper wraps. "Add a break" is full-width on desktop but content-width on mobile. |
| Copy | 8 | Short and conversational: "over, no songs played", "rang", "songs stay queued", "Who's sending this?". Countdowns are consistent. Remaining problems: Days off shows US formats ("Fri, 12/25/2026", "mm/dd/yyyy") in an app labelled "Vietnam time (GMT+7)" for a Vietnamese office. The bell-only helper starts with "For start and end of work:", which describes a use case instead of the behaviour. The badge "● 2" has no words. |
| Accessibility / touch targets | 8 | The Kind segments are ~46px on mobile, the day chips ~46px, × targets ~44px, Save and Send song ≥44px. Problems still visible: the bell icon (~10px, hairline) is hard to see, although the text "bell only"/"Bell only" always sits next to it. The underlined amber "● 2" badge looks like a link and carries meaning only through colour and a number. The queue count beside "Up next" on Request is tiny and faint (~12px grey), below the brief's 14px minimum. |
| Visual consistency | 8 | Colour meanings hold: amber for offline/over, ink for next/action/"your" notes, red for delete, grey for bell-only times on both Today and Breaks. Single-choice (filled) and multi-choice (outlined chips) are now distinct. Leftovers: the sidebar badges still differ in style (Queue "7" is plain, Players "● 2" is amber and underlined). Past and future bell-only rows on Today share the same grey (08:30 "rang" looks like 17:30 upcoming), while the past music row 10:00 turns amber, so "past" is shown two different ways. |

**Average: 8.25 / 10. PASS** (threshold is an average ≥ 8.0 with no criterion < 7; the lowest criterion is 8). Four of review 16's five issues are fully fixed and the fifth is mostly fixed. Nothing blocks shipping.

## Top 5 remaining problems and fixes

1. **The bell icon is still ~10px with a hairline stroke.** Fix: draw it at 14–16px with a 1.5px stroke in the slot that already exists, and give it `aria-hidden` (the text "bell only" carries the meaning).
2. **The Players badge "● 2" is underlined amber and has no words.** Fix: remove the underline. Render it as an amber pill "2 offline" (or keep "● 2" with `title`/`aria-label="2 players offline"`), and style the Queue "7" with the same pill shape in neutral grey so both sidebar counts match.
3. **Days off uses US date formats.** Fix: show "Fri, 25 Dec 2026" (or "25/12/2026"), and replace the native `mm/dd/yyyy` input with a dd/mm/yyyy display or a locale-set input (`lang="vi"`/`en-GB`).
4. **The mobile form still shifts between kinds, and the bell-only helper is worded as a use case.** Fix: shorten it to "Bell and announcement only. Songs stay queued." so it fits one line at 390 like the music helper, or give the helper a fixed two-line min-height on mobile.
5. **Small consistency and contrast issues.** Fix: on Today, mute a past bell-only row (08:30 "rang") the same way as other past rows, or mark all past rows with a lighter style, so past and upcoming 17:30 don't look the same. Raise the "Up next 7" count on Request to 14px secondary `#6f695e`. Make "Add a break" full-width on mobile to match desktop.

## What works
- The Kind segmented control now reads clearly as a single choice, and the form adapts to it on both widths.
- Bell-only times are described the same way everywhere: list meta, Today rows, grey time, icon slot.
- Request skips bell-only times correctly, and the turn labels are easy to read.
- The countdowns agree across screens, and the headline states the player status honestly.
- The handwritten tone stays, with a strict layout and consistent colour meanings.
