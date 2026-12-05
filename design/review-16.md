# Review 16: "Bell only" times (re-check after review 15)

Screenshots: `review-15/` (breaks-bell-only, breaks-music, today, request; 1440 and 390). Local seed data. "Players offline" and every break set to "Every day" are seed state, so they don't count as defects. Patrick Hand everywhere is intentional (brief section 7).

## Review 15 issues: status

| # | Issue | Status | Evidence |
|---|---|---|---|
| 1 | "Kind" looked like multi-select chips | **Partly resolved** | It is now one bordered block with two segments (good), and it is ~46px tall on mobile. The selected segment still uses the same light-blue fill and blue text as the selected day chips ("Mon…Sun"), so the selection reads weakly and the control still shares the chips' look. The suggested ink-fill/white-text state was not used. |
| 2 | Form layout when Length is hidden | **Resolved** | Bell-only desktop: `Starts at | Name` fills the row (Name ~480px). Mobile: Starts at and Name share one row. Music: `Starts | Length | Name` on desktop, `Starts | Length` then a full-width Name on mobile. |
| 3 | Today mobile × dropped to its own line | **Resolved** | × now sits in a right column on every row, level with the title. |
| 4 | Bell-only rows not visually distinct | **Resolved (thin)** | A bell icon shows before "Bell only" in the Breaks list and before the name on Today. Bell-only times on Today use the secondary grey. 17:30 now shows "bell only · in 7 h 0 min". The icon is very small (~10px, thin stroke). |
| 5 | Player count mismatch | **Resolved** | "0 of 2 players online · 1 waiting to pair". The sidebar badge shows "● 2" (amber), which matches. The mobile tab bar now fades "Request…" at the right edge as a scroll hint. |

## Scores

| Criterion | Score | Evidence |
|---|---|---|
| Hierarchy / clarity | 8.5 | Today leads with the conclusion "2 players offline" in amber, then a summary line, then two columns (Breaks today / Players), then Up next. Breaks has a 20px time column, the name, and a secondary meta line. Request: "Next break at **15:00**" is the first thing you see, then the form, then the queue grouped by turn. |
| Feature comprehension (bell-only vs music) | 8 | Correct everywhere: the bell-only form hides Length and explains "bell and announcement, songs stay queued". The list meta reads "Bell only · Every day" vs "10 min · Every day". Today shows "rang" / "bell only · in 7 h 0 min". Request skips 08:30/17:30, so the turns run 15:00 today → 10:00 tomorrow → 15:00 tomorrow → 10:00 Monday, and "10-min break" comes from the music break. Points lost: the Kind selection is weak (see #1). The bell icon is tiny. On Today, 08:30 says only "rang" and not "bell only", so the two bell-only rows are worded differently. |
| Layout / responsive | 8.5 | No horizontal overflow at 390. The form grid adapts cleanly in both kinds. The × column is aligned. The tab bar has a fade hint. Minor issues: on mobile "Sun" wraps alone onto a second chip row. The form jumps ~24px when switching kind, because the helper line only exists for Bell only. On Today the bell icon pushes bell-only names ~18px right of music names, so the name column is ragged. |
| Copy | 7.5 | Conversational and short ("over, no songs played", "Waiting to pair", "songs stay queued"). Problems: (a) "Ring at this time" is the on/off toggle, and on a Bell only time it reads as redundant or confusing. (b) Today desktop shows "15:00 · in 4 h 29 min" next to "17:30 · in 7 h 0 min" (mobile: "6 h 59 min"), so rounding differs within one screen. (c) The Request label "A note for the office optional" runs the word "optional" into the label with no separator. (d) "rang" vs "bell only" for the same kind of row. |
| Accessibility / touch targets | 7 | The Kind segments are ≥44px on mobile and the × targets look ~44px. The day chips on 390 are still ~32px tall (<44), which was already flagged in review 15. The bell icon is the only non-text cue and is ~10px with a hairline stroke. That's acceptable because the text "Bell only" is always next to it. The "Players ● 2" badge is underlined like a link, but its meaning (offline count) isn't stated anywhere visible. |
| Visual consistency | 7.5 | The palette keeps its meanings (amber offline/over, blue next/action, red delete). Inconsistencies: the selected Kind segment looks like a selected day chip (a single-choice control and a multi-choice control share one style). Sidebar badges differ: Queue "7" is plain, Players "● 2" is amber and underlined. Bell-only times use the secondary grey on Today but full ink in the Breaks list. |

**Average: 7.83 / 10. Not passing** (threshold is an average ≥ 8.0 with no criterion < 7). No criterion is below 7, but accessibility sits exactly at the floor. There are no blockers. Four of the five review-15 issues are fixed, and the remaining gap is polish.

## Top 5 remaining problems and fixes

1. **The selected Kind segment is too weak and looks like a day chip.** Fix: give the selected segment ink fill `#2347a8` with white text (or a 2px ink border with ink text), and leave the unselected segment plain. Keep the day chips as they are, so single-choice and multi-choice look different. Make sure it is `role="radiogroup"` with arrow-key support.
2. **Day chips are ~32px tall on mobile, and "Sun" wraps alone.** Fix: at ≤480px make the chips 44px tall, or use a 7-column grid (`repeat(7, 1fr)`, 44px tall) so the whole week fits on one row at 390.
3. **Bell-only rows are worded and marked inconsistently.** Fix: on Today use "Start of work · bell only · rang" for past rows, matching "End of work · bell only · in …". Put the bell icon in a fixed 16px slot on every row (empty for music rows) so names line up. Raise the icon to 14px. Use the same time colour rule in the Breaks list and on Today (either both grey for bell-only or both ink).
4. **The "Ring at this time" toggle reads badly next to "Bell only".** Fix: rename it to "On" / "Active" or "Turn this time on", or move it into the header as a switch ("Start of work at 08:30 [On]"), so it doesn't sound like a second bell setting.
5. **Small copy and number issues.** Fix: round countdowns one way (floor) so 15:00 and 17:30 agree ("6 h 59 min"). Change the Request label to "A note for the office (optional)" with "optional" in secondary grey. Show the helper line for both kinds ("Break with music: bell, announcement, then queued songs until the break ends") so the form doesn't jump. Explain the Players badge with a tooltip or aria-label "2 offline", and drop the underline so it doesn't look like a link.

## What works
- The Request page skips bell-only times correctly, and the turn labels are clear.
- The form now adapts its grid cleanly to the kind on both widths.
- Today's headline and summary line are honest about the state of the players, and the counts now agree.
- The handwritten tone is kept, and the colour meanings are consistent.
