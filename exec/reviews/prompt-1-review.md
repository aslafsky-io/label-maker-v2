# Prompt 1 review: set up and inspect

Reviewed 18 Nov 2026 by the executive agent. **Result: PASS.** Ready for Prompt 2.

## What I checked myself (not just Claude Code's report)

| Check | Result | Evidence |
| --- | --- | --- |
| Fixed export used | Pass. `context\` and `assets\` copies are identical, SHA-256 `3830673c…`, different from the pre-check file (`7600ce71…`) | My own hash of both files |
| Six pages, paired | Pass. 0/1 Carbon Fiber, 2/3 Ink, 4/5 PEEK (COLOR/PRINT) | Re-read the PDF |
| Black box | Pass. 14.7, 336.1, 83.4, 371.8 pt on PEEK and Carbon Fiber, COLOR and PRINT; none on Ink | Re-read the PDF |
| Box margin past the red art | Pass. Left 1.52 mm, top 1.40, right 1.47, bottom 1.50 (all ≥ 1 mm) | My own 600 dpi measurement of Ink COLOR, matches DECISIONS 2.6 |
| No red showing | Pass. 0 uncovered red pixels on PEEK and Carbon Fiber at 203 dpi | My own overlay of Ink COLOR under each PRINT page |
| Print-layer purity | Pass. aa-off render at 203 dpi has exactly #ffffff, #131313, #231f20, #333333; the #333232 rules and address are the pre-approved conversion | My own render |
| Font match | Pass. Fields are Montserrat Regular with kit metric kerning, 0.000 pt width difference | DECISIONS 2.3, comparison image |
| QR | Pass. 29 x 29 modules, decodes to `https://impossible-objects.com/`, also at the snapped 4 dots/module | My own decode of `assets\qr_modules_29x29.txt` |
| Logo | Pass. Adam's 600 px dark and light circle marks look clean on light and dark backgrounds | `assets\io-circle-mark-600.png`, `-light-600.png` |
| Scope | Pass. No engine or UI code; `context\` untouched; handoff and `exec\` not edited | Folder listing |

Claude Code corrected my pre-check: the field font is Regular, not "between Regular and Medium". My estimate compared unkerned widths.

## Decisions Adam made during the Prompt 1 session

Recorded in DECISIONS.md and now in the handoff decision log:

1. Template re-exported with **metric kerning**; the engine places glyphs with the kit's kerning table (`assets\kerning_kit_regular.json`).
2. **Batch and Roll ID: block, never shrink.** Width check against 110.88 pt; inline "Shorten by about N characters" message; 40 characters stays as an outer cap.
3. **QR snapped to whole printer dots**: 4 dots/module at 203 dpi (41.14 pt, 6.4% smaller than the template), same centre.
4. **Logo supplied** (dark and light PNGs); the label PDF's 101 px mark isn't used.

## Issues to fix in Prompt 2 (none block)

| # | Issue | Why it matters | Fix in Prompt 2 |
| --- | --- | --- | --- |
| 1 | Original Prompt 2 says "convert near-black elements to #000000" in the PDF, and the purity test expects a pure black/white render | The file is CMYK; rewriting vector colors is fiddly, and K-only black renders as #231f20, so the test as written would fail. DECISIONS 2.4 already puts the conversion in the 1-bit threshold step | Leave PDF colors alone; one `print_bitmap()` function renders with anti-aliasing off and thresholds. The test checks the pre-threshold colors are only the approved four |
| 2 | QR snap hard-codes 4 dots at 203 dpi | The 300 dpi override would get uneven modules | Compute dots per module from the target dpi (203 → 4, 300 → 6); test both |
| 3 | Original prompt redacts "across the usable width", and PyMuPDF's default `graphics=1` can remove line art | Field rectangles must be exact, and rules must survive | Redact the InDesign frame rect from DECISIONS 2.2 with `graphics=PDF_REDACT_LINE_ART_NONE`; assert the drawing count is unchanged |
| 4 | Original prompt inserts with `insert_text` (no kerning) | Would not match the template spacing | Place glyphs one by one with kit kerning, per DECISIONS 2.3 |
| 5 | `fitz.TOOLS.set_aa_level(0)` is global | The Prompt 3 on-screen preview would look jagged | Set it inside the print render only and restore it afterwards |
| 6 | Free text may include characters outside the font or kerning table | Missing glyphs print as boxes | Reject characters the font lacks, with a plain-language error |

## Strongest new test

Rebuild each label with its own placeholder values (IS-4095, 6/18/2026, …) and compare the field areas against the untouched template at 203 dpi with anti-aliasing off. They should be pixel-identical or within a handful of pixels. That proves position, size, weight and kerning in one go.

## Watch on the first physical print (Adam)

- The 6 pt address block has about 1-dot strokes at 203 dpi; check it's legible.
- Check whether the red diamonds show through the black box under the ribbon.
- Scan the printed QR with a phone.
