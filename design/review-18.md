# Review 18: Server-side bell library (Sound page + Bell per break)

Screenshots: `review-18/` (sound, breaks-bell-only, breaks-music at desktop 1440 and mobile 390; today and request for context). Local seed data. The red "Can't reach the voice server: The voice server isn't configured" line on Sound is expected locally (no TTS env), so I don't count it. Patrick Hand everywhere is intentional (brief section 7).

## What the feature has to communicate
1. The office has one shared library of bells: the built-in one plus uploaded ones.
2. Each break rings exactly one of them, and you can hear it before saving.
3. You can see which breaks use each bell, and deleting a bell sends those breaks back to the built-in bell.
4. Players don't pick a bell any more.

Points 1, 2 and 4 come across. Point 3 is only half there: usage is shown, but the fallback rule is not stated anywhere on screen.

## Scores

| Criterion | Score | Evidence |
|---|---|---|
| Hierarchy / clarity | 7.5 | Breaks is clear. The new "Bell" field sits between "Rings on" and the announcement, which follows the real order of events (bell, then announcement). The list shows the bell name as the last meta item ("Bell only · Every day · Gong"). **Sound has a headline problem:** the page title is "Announcements read in **the server default voice**", but the first and largest content block is now "Bell" and the voice section sits at the bottom. The title describes the bottom of the page. The summary line mixes three topics ("3 bell sounds · 3 of 4 breaks have an announcement · same on every player"). |
| Feature comprehension | 8 | Each library row says who uses it: "Rings at Start of work, End of work", "Rings at Morning break, Afternoon break", "Not used by any break". The upload row says what is accepted ("MP3, WAV or M4A · up to 2 MB"). The Built-in bell has no × and the uploaded bells do, so the built-in one clearly can't be deleted. The break form's "Bell" select plus "Play" is easy to read. Gaps: the "Default" chip on Built-in bell is unexplained. It says "Default" while also saying "Not used by any break", so a reader can't tell what it is the default for (new breaks? the fallback after a delete?). Nothing near the × on Gong says that its 2 breaks will switch to the built-in bell. |
| Layout / responsive | 8.5 | No horizontal overflow at 390. The Sound list keeps play and × in fixed right columns on both widths, and the Bell select + Play row fits at 390 (select ~280px, Play ~66px). The form order is the same on both widths. Minor: on mobile the "Default" chip floats mid-row between the subtitle and the play icon, and "Rings at Morning break, Afternoon break" wraps to two lines. On desktop the Bell select stretches ~550px for names like "Gong". The list meta "10 min · Every day · School chime · no announcement" now wraps to a second line at 1440 as well. Carried over: "Add a break" is full-width on desktop but content-width on mobile. |
| Copy | 7.5 | Good: "Add a bell sound", "Rings at …", "Not used by any break", the format/size line. Problems: the page title is about the voice (above). The same action has three names: a ▶ icon on Sound, "Play" next to the Bell select, and "Listen" under the announcement. "Default" has no explanation. The fallback rule is never written. Carried over: Days off still uses US formats ("Fri, 12/25/2026", "mm/dd/yyyy") in an app labelled "Vietnam time (GMT+7)". |
| Accessibility / touch targets | 7.5 | The break form's "Play" and "Listen" are proper ~46px buttons with text, and Save is ≥44px. On Sound, play and delete are icon-only: the ▶ glyph is ~10px and the × is a thin grey ~12px glyph. Neither has visible text. The rows are ~52px tall, but the hit areas look like they are only the glyphs. The bell icon at the left of every library row is decorative and identical on all rows, so it adds nothing. The "Default" chip text is ~13px grey on a cream chip, under the brief's 14px minimum. The "Up next 2" count on Request is still ~12px grey. |
| Visual consistency | 7.5 | The colour meanings hold: ink for actions ("Add a bell sound", ▶), red for errors, amber for "no announcement", grey for bell-only times. The sidebar counts (Queue 2, Players 1) now match in style, which fixes review 17's badge issue. Inconsistencies: playing a sound looks different in two places (ink ▶ icon on Sound vs an outlined "Play" text button on Breaks). The ink "Add a bell sound" link row doesn't match "Add a break", which is an outlined button. The "Default" chip is a new one-off pill style that appears nowhere else. |

**Average: 7.75 / 10. FAIL** (needs an average ≥ 8.0 and no criterion < 7; every criterion is ≥ 7, but the average is short by 0.25). The feature works and reads mostly well. What holds it back is the Sound page's framing and a few unexplained or inconsistent bits that are cheap to fix.

## Top 5 problems and fixes

1. **The Sound page title describes the voice, but the page now leads with bells.** Fix: title the page by its job, e.g. "Bell and voice", or "Bell sounds" with the voice part as its own section header ("Announcements read in the server default voice" moves to the Voice section). Rewrite the summary line to match its order: "3 bell sounds · voice: server default · same on every player". Leave the "3 of 4 breaks have an announcement" fact in the Voice section.
2. **The fallback rule is invisible, and "Default" is unexplained.** Fix: replace the "Default" chip with a muted subtitle on the built-in row: "Can't be deleted · used when a bell is removed". Make the delete confirmation name the breaks: "Delete Gong? Start of work and End of work will ring the built-in bell." For a bell with no users, use a plain "Delete Gong?".
3. **One action, three names and two looks (▶ / "Play" / "Listen").** Fix: pick one verb ("Play") and one control. Either use the outlined text button "Play" on the Sound rows too, or use an icon+label button ("▶ Play") in both places. Rename the announcement's "Listen" to "Play announcement" (or keep "Listen" only for TTS and "Play" for bells, but then say so through the labels, e.g. "Play bell" / "Play announcement").
4. **The icon-only controls on Sound are small and unlabelled.** Fix: give ▶ and × a 44×44 hit area with a visible focus ring. Add `aria-label="Play Gong"` / `"Delete Gong"`. Draw the ▶ at 16px. Remove the decorative bell icon at the start of each row, or use it to mark only the built-in bell. Raise the chip and count text to 14px `#6f695e`.
5. **Small layout/copy leftovers.** Fix: cap the Bell select width (~320px) on desktop so Play sits next to the name. In the Breaks list, drop "Every day" when it is the default (only show exceptions like "Mon–Fri"), so "10 min · School chime · no announcement" fits on one line. Make "Add a bell sound" and "Add a break" the same kind of control. Carried over from review 17: switch Days off to dd/mm (e.g. "Fri, 25 Dec 2026"), and make "Add a break" full-width on mobile.

## What works
- Usage is shown on every library row in plain words ("Rings at Start of work, End of work"), which is exactly what an admin needs before deleting.
- The built-in bell has no ×, so you can see it can't be deleted without any extra copy.
- The Bell select sits in the right place in the form (after the days, before the announcement), and you can hear it in place.
- The bell name in the Breaks list meta lets you scan which bell each break uses without opening it.
- No player-side bell picker appears anywhere in the admin screens, which matches the new model.
- The sidebar counts are now consistent (review 17 issue 2 resolved).
