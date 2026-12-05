# Review 19: Server-side bell library (Sound page + Bell per break)

Screenshots: `review-19/` (sound, breaks-bell-only, breaks-music at desktop 1440 and mobile 390; today and request for context). The red "Can't reach the voice server" line on Sound is expected locally and not counted. Patrick Hand everywhere is intentional (brief section 7). Days off date format follows the browser's native date input and is out of scope.

## Review 18 issues: status

| # | Review 18 issue | Status | Evidence |
|---|---|---|---|
| 1 | Sound title described the voice, but the page leads with bells | **Resolved** | Title is now "3 bells, one voice", with separate "Bell" and "Voice" sections. The voice sentence moved into the Voice section. The summary line still carries "3 of 4 breaks have an announcement", which belongs to Voice, but it now opens with "Each break picks its bell in Breaks", so it reads in page order. |
| 2 | Fallback rule invisible, "Default" chip unexplained | **Resolved (on screen)** | The chip is gone. Built-in bell's subtitle reads "Not used by any break · takes over when a bell is deleted". The delete confirm dialog is not in the screenshots, so I can't judge its wording. |
| 3 | One action, three names (▶ / "Play" / "Listen") | **Mostly resolved** | The form now says "Play bell" and "Play announcement", which is clear. Sound still uses a bare ▶ icon for the same action as the outlined "Play bell" text button. |
| 4 | Icon-only controls on Sound small and unlabelled | **Not resolved (visually)** | ▶ is still a ~10px glyph and × a thin ~12px grey glyph with no visible label or button shape. The decorative bell icon is still on every row, identical on all three. Hit area and aria-label can't be seen in a screenshot. |
| 5 | Layout/copy leftovers | **Partly resolved** | Bell select is now capped (~320px) with "Play bell" right next to it. "Add a break" is full-width on mobile. Still open: "Every day" is still in every meta line, so "Afternoon break" still wraps at 1440 with "no" orphaned at the end of line 1 and "announcement" alone on line 2. "Add a bell sound" (ink link row with upload icon) still differs from "Add a break" (outlined button). |

## Scores

| Criterion | Score | Evidence |
|---|---|---|
| Hierarchy / clarity | 8.5 | Sound now has a clear title that matches its two sections, and Volume sits above both because it applies to both. Breaks keeps a clean list/form split, and the Bell field sits between "Rings on" and the announcement, matching the order of events. Small issue: "3 bells" is set in ink blue, the action colour, but it doesn't look like a link and there's no sign it does anything. |
| Feature comprehension | 8.5 | All four ideas now come across: one shared library ("3 bells"), one bell per break with an audition ("Bell" select + "Play bell"), usage per bell ("Rings at Start of work, End of work"), and the fallback rule ("takes over when a bell is deleted"). The Built-in bell has no ×, so it plainly can't be deleted. The list meta shows the bell name per break ("Bell only · Every day · Gong"). "Each break picks its bell in Breaks" explains where the choice lives, but "Breaks" is plain text, not a link. |
| Layout / responsive | 8 | No horizontal overflow in content at 390. Play and × keep fixed right columns on both widths. Bell select + "Play bell" fits one row at 390. Problems: "Afternoon break" meta still wraps at 1440 with an orphaned "no", on mobile too. On mobile Sound, "Rings at Morning break, Afternoon / break" and "takes over when a / bell is deleted" break awkwardly because the text column stops ~80px before the play icon. The mobile top nav cuts "Request pag…" at the right edge with no fade or scroll cue (seen on every mobile admin screen). |
| Copy | 8.5 | "3 bells, one voice", "takes over when a bell is deleted", "Play bell", "Play announcement", "Announcement read after the bell, in the server default voice", "Bell and announcement only. Songs stay queued." are all plain and conversational. Remaining: the header summary still includes "3 of 4 breaks have an announcement", a Voice fact, and "same on every player" floats at the end without saying what is the same. "Every day" repeats on all four breaks and adds no information. |
| Accessibility / touch targets | 7 | Form controls are good: "Play bell", "Play announcement", "Save" and the day pills are ≥40px with text. Sound's row controls are still the weak point: the ▶ glyph is ~10px and the × is a thin grey ~12px glyph, with no visible button shape, so the target size can't be confirmed and they look tiny. The decorative bell icon on each row is repeated noise. "Up next 2" on Request is still a ~12px grey count, under the brief's 14px minimum. Unchanged from review 18. |
| Visual consistency | 7.5 | Colour meanings hold: ink for actions and selection, amber for "no announcement", red for the error and "Delete break". The bell icon marks bell-only breaks the same way on Breaks and Today. Inconsistencies left: playing a bell is a ▶ icon on Sound but an outlined text button on Breaks. "Add a bell sound" is an ink link row, while "Add a break" and "Add" (Days off) are outlined full-width buttons. "3 bells" uses ink, the action colour, as decoration. |

**Average: 8.0 / 10 (48 / 6). PASS, by the minimum margin** (average ≥ 8.0, no criterion < 7). The fixes for the page framing, the fallback rule and the verb naming worked. What is left is mostly the Sound row controls, which have not changed since review 18 and keep accessibility at the floor.

## Top 5 problems and fixes

1. **Sound row controls are still tiny bare glyphs.** Fix: make play and delete real buttons with a 44×44 hit area and a visible focus ring. Draw ▶ at 16px. Add `aria-label="Play Gong"` / `"Delete Gong"`. Remove the identical bell icon at the start of each row (or keep it only on the Built-in bell to mark it as special).
2. **Two looks for the same "play" action.** Fix: use the same control on Sound and Breaks. Either an outlined "▶ Play" text button in each Sound row (matches "Play bell"), or an icon+label button in both places. With item 1, this also fixes the target size.
3. **"Add a bell sound" doesn't match the other add controls.** Fix: make it the same outlined full-width button as "Add a break" ("Add a bell sound"), with "MP3, WAV or M4A · up to 2 MB" as a muted hint under it. Or switch "Add a break" to the link-row style. Pick one.
4. **The Breaks list meta still wraps and orphans "no".** Fix: drop "Every day" when a break rings every day (show only exceptions like "Mon–Fri"). "10 min · School chime · no announcement" then fits one line at 1440. Keep "no announcement" together with a non-breaking space so it never splits.
5. **Small Sound/nav copy and layout leftovers.** Fix: move "3 of 4 breaks have an announcement" into the Voice section and make the header line "Each break picks its bell in Breaks · same volume on every player". Make "Breaks" a link. Set "3 bells" in body colour, or make it a link if it's meant to act. Let Sound row subtitles use the full width up to the controls so they don't wrap early on mobile. Give the mobile top nav a right-edge fade, or shorten "Request page ↗" to "Request ↗" so it fits at 390.

## What works
- The Sound page now says what it is: "3 bells, one voice", with Bell and Voice as clear sections.
- The fallback rule is written where it matters, on the Built-in bell row: "takes over when a bell is deleted".
- Each bell row says who uses it in plain words, which is what an admin needs before deleting.
- "Play bell" and "Play announcement" leave no doubt about what each button plays.
- The capped Bell select with "Play bell" next to it reads as one unit on both widths.
- "Add a break" is now full-width on mobile (review 17/18 leftover fixed).
- No player-side bell picker appears anywhere, matching the server-side model.
