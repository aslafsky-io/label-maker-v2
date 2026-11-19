# Prompt 3 review: desktop window

Reviewed 18 Nov 2026 by the executive agent. **Result: PASS.** Ready for Prompt 4.

## What I checked myself

| Check | Result | Evidence |
| --- | --- | --- |
| Header lockup | Pass. Circle mark (swaps per appearance), IMPOSSIBLE OBJECTS in Montserrat Bold caps, thin divider, "Label Maker" muted; APPEARANCE on the right | `{dark,light}_100_1_ink.png`, `_150_` |
| One yellow button | Pass. GENERATE only; no stray yellow rules. Yellow otherwise only for focus (dark), the selected calendar day and the warning-strip accent | All screenshots |
| Focus visible in both themes | Pass. Yellow ring in dark, IO Black in light | `*_1_ink`, `*_6_cf_inline_error` |
| Inline errors in words | Pass. "Too long to fit on the label. Shorten by about 14 characters." under Roll ID; GENERATE disabled | `light_100_6_cf_inline_error.png`, `min_125_…` |
| Rollover warning | Pass. Full-width WARNING strip under the header, in words | `min_125_cf_error_rollover.png`, `*_3_peek_rollover` |
| Date can't be typed; keyboard picker | Pass. Read-only entry; picker supports arrows, Page Up/Down, Home, Enter/Space, Esc, and returns focus; styled in both themes | `app.py` line 472, `*_2_ink_calendar`, DECISIONS 6.6 |
| Labels per S/N rejects 0, 11, letters, decimals | Pass (see the small fix below) | `app.py` `_ok_int` |
| Print-layer view = exact Zebra dots | Pass. Uses `labelgen.print_bitmap()` at the job's dpi, shows "300 dpi  print layer" | `*_5_cf_print_layer` |
| 125% on 1366 x 768 | Pass. Fields scroll; the error, summary and GENERATE stay visible | `min_125_cf_error_rollover.png` |
| No hex outside branding.py | Pass | grep of `app.py`, `theme.py` |
| Engine untouched apart from preview | Pass. The only change: `preview_image` accepts fractional dpi for fit-to-window. 60 engine tests pass in my run | Diff against Prompt 2 copy |
| Threading | Pass. Build runs on a worker thread with a lock around PyMuPDF; widgets are updated only on the Tk thread | `app.py` |

## Accepted deviations

- **Action buttons sit under the preview, not the form.** They act on the previewed labels, and the form had no room at 125%. Sensible.
- **Light theme uses IO Black for focus and hover instead of IO Yellow.** Yellow on white is about 1.5:1, below the 3:1 focus minimum. This follows the standards' accessibility rule.
- **Enter on a focused button presses that button**; Enter elsewhere generates.
- **`pytest.ini --capture=sys`**, a test-harness workaround for Tcl.

## Fixes carried into Prompt 4 (none block)

| # | Issue | Fix |
| --- | --- | --- |
| 1 | Spinbox `validatecommand` uses `str.isdigit()`, which accepts characters like "²"; `int()` then raises inside the callback | Accept ASCII digits only |
| 2 | SAVE PDF and OPEN PDF export on the Tk thread. A 1,000-page job would freeze the window | Move them to the worker-thread pattern; same for printing |
| 3 | Confirm dialog for printing (new) | Focus starts on CANCEL so Enter can't print by accident; test that CANCEL sends nothing |

## For Adam (not blocking)

- **Font on a clean PC.** Your dev PC has Montserrat 9.000 installed system-wide, so the screenshots can't prove the app's own private font load works. Check on the printer PC (added to Prompt 5).
- **Cosmetic polish, optional:** the focused combobox's arrow area draws as a thick bar, and the date picker has a thick bar down its left edge. Say if you want these tidied in Prompt 5.
- **Operator run:** once printing works, try one real run start to finish and note anything awkward. This is the standards' last verification item ("operator workflow with the software owner").
