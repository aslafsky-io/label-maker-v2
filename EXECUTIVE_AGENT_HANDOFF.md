# Label Generator: Executive Agent Handoff

Written 17 November 2026 by the previous executive agent (Claude, in the claude.ai project "Label Generator"). Taken over by the Cowork executive agent on 17 November 2026; last updated 18 November 2026 (after Prompt 4).

This file is the project's single source of truth from the moment Cowork takes over. It replaces the claude.ai hub doc (https://claude.ai/artifact/RYp44SrfuhbZ1Xsr695u94), which stays as a read-only record. Keep this file current: status, decision log and open items change after every step.

---

## 1. Your role

You are the executive agent for IO Label Maker v2. You plan, review, keep this file current, and write each Claude Code prompt. Claude Code builds the app. Adam Slafsky owns the project, approves decisions and does all physical printer testing.

**What you may do**

- Read anything in the project folder: source code, DECISIONS.md, README.md, renders, screenshots, test output, the IO standards zips.
- Write only this file and files under `exec/` (next prompts, reviews, notes).
- Propose changes to anything else as a Claude Code prompt for Adam to run.

**What you must not do**

- Don't edit app source, `assets/`, `fonts/`, DECISIONS.md or README.md. Claude Code owns them, and two agents editing the same files will collide.
- Never touch, move or modify the v1 Flask app. It lives in a separate folder outside this project.
- Never send print jobs to the Zebra, change printer settings, or change system settings. Adam does every physical test.
- Don't decide label content, regulatory text (GHS, warnings) or material facts. Ask Adam.
- Ask Adam before anything that can't be undone.

---

## 2. Cowork setup (for Adam)

1. In Claude Desktop, open Cowork, then **Projects**, then **+**, then **Use an existing folder**, and pick the v2 project folder (`Documents\Claude\My Apps\label-maker-v2`). Done 17 Nov 2026.
2. Name it "Label Generator" and describe it as: "IO Label Maker v2: Windows .exe that prints variable label data on a Zebra ZD421t onto pre-printed 4x6 stock."
3. In the project's settings, link the claude.ai project "Label Generator" under **Projects from Chat**, so sessions can draw on the earlier planning conversation.
4. Add the old hub doc's link under **Links** for reference: https://claude.ai/artifact/RYp44SrfuhbZ1Xsr695u94
5. Put this file in the project folder's root, create an empty `exec/` folder beside it (the executive agent did both on 17 Nov 2026), and paste these project instructions:

```
You are the executive agent for IO Label Maker v2. Read EXECUTIVE_AGENT_HANDOFF.md in the project folder at the start of every session; it is the source of truth and defines your role, boundaries and workflow.

You plan, review and write Claude Code prompts. Claude Code builds the app in this same folder. Write only EXECUTIVE_AGENT_HANDOFF.md and files under exec/. Never edit app source, assets, fonts, DECISIONS.md or README.md.

Never touch the v1 Flask app. Never send jobs to the Zebra printer or change printer or system settings; Adam does all physical tests.

After every step, update the handoff file's status, decision log and open items.
```

---

## 3. How the work runs

Cowork can read the project folder directly, so Adam no longer copies results between tools. Each prompt goes through this loop.

1. **Prepare.** You copy the next prompt from section 12 into `exec/NEXT_PROMPT.md`, adjusted for anything learned so far, and tell Adam it's ready.
2. **Build.** Adam runs it in Claude Code, started from this same folder. Claude Code stops when the prompt says to.
3. **Review.** Adam tells you "Prompt N is done." You read what changed: DECISIONS.md, new code, renders, screenshots and test output. Check them against that prompt's own checks, the review points in section 12, and the IO standards.
4. **Report.** You write `exec/reviews/prompt-N-review.md`: pass or fail, each issue with the file and line or image it came from, and a fix prompt if needed. Give Adam a short summary.
5. **Record.** You update sections 4, 10 and 11 of this file.

Only one agent works in the folder at a time. Don't review while Claude Code is mid-run.

---

## 4. Status and next step

**Prompt 4 passed** (18 Nov 2026). Review: `exec/reviews/prompt-4-review.md`. The app now prints: ZPL straight to the Zebra (default) or through the Windows driver, with a confirm dialog that starts on CANCEL, Printer setup (printer, mode, 300/203 dpi, X/Y offset, Turn print 180°, Z64 or uncompressed graphics) and an alignment test. 114 tests pass on Adam's PC. Nothing has been sent to a real Zebra yet. Earlier reviews: `prompt-1-review.md` to `prompt-3-review.md`. The v1 Flask app is untouched.

Printer: ZD421t, part ZD4A043-301E00EZ, **300 dpi** (1200 x 1800 dots per label); 203 stays supported.

Current template: `assets\Thermal Labels.pdf` = `context\Thermal Labels.pdf`, 161,463 bytes, SHA-256 `3830673cd49e634383b2cff8782248108734e5db1b8d5b65bd4900314282ccd3`. DECISIONS.md sections 2, 5, 6 and 7 hold every measurement and rule.

**Next step:** the ZD421t is still shipping (18 Nov), so the order changes:

1. Adam runs Prompt 5 now (`exec/NEXT_PROMPT.md`: cosmetic fixes, the .exe, README, and the first-print checklist switched to the .exe).
2. When the printer arrives, Adam installs the ZDesigner driver and does the first real print with the .exe and `docs\FIRST_PRINT_CHECKLIST.md`, then tells the executive agent the results.
3. The executive agent records them. Anything the printer needs (uncompressed graphics, a default offset, Turn print 180°, heavier value text) becomes a small fix-up prompt and a rebuilt .exe before the app counts as complete.

---

## 5. Goals and scope

v2 is a Windows desktop .exe that fills in serial numbers and other fields on three 4x6 label types. It prints only the black layer onto pre-printed stock on a Zebra ZD421t.

| | v1 (keep as is) | v2 (building) |
| --- | --- | --- |
| Form | Local Flask web app, runs in a browser | Native Tkinter window, single .exe, no browser |
| Label types | Ink, Powder | Ink, PEEK (was Powder), Carbon Fiber |
| Media | 2 labels per Letter sheet, laser printer | One 4x6 thermal label per page, pre-printed color stock |
| Printer | Office laser | Zebra ZD421t |
| Output | PDF | Saved PDF plus direct print to the Zebra |

Out of scope for now: dynamic per-S/N QR codes. The code hook gets built but stays switched off.

---

## 6. Label specifications

Each run takes a starting S/N, a number of S/Ns (1 to 100) and labels per S/N (1 to 10, whole numbers only). It prints one label per 4x6 page.

| Label | S/N format | What increments | Other variable fields | Manufacture date |
| --- | --- | --- | --- | --- |
| Ink | IS-NNNN | NNNN, +1 per S/N | None | Picked from a calendar, not typed; defaults to today; prints M/D/YYYY with no leading zeros |
| PEEK (was Powder) | PM-NNNN | NNNN, +1 per S/N | None | Same as Ink |
| Carbon Fiber | FR-NNNN-SSSS (e.g. FR-5001-1600) | Middle NNNN only; suffix stays as typed | Batch (e.g. A4-07-01) and Roll ID (e.g. Engineering): free text, same on every label in the run, max 40 characters, must fit its column | None on this label |

- **Page order** is grouped by S/N. For example, 3 S/Ns at 2 labels each prints 4095, 4095, 4096, 4096, 4097, 4097.
- **Past 9999**, the number prints as 5 digits and the app shows a warning instead of wrapping to 0000.
- **Black box on non-Ink labels.** All three types share one pre-printed roll carrying the GHS diamonds. On PEEK and Carbon Fiber, the Zebra prints a solid black box over them. Ink labels leave the diamonds visible.
- **Everything else stays static**, including the QR code.
- **Field placement** comes from measuring Thermal Labels.pdf in Prompt 1; the coordinates go in DECISIONS.md.

---

## 7. Printer and media

The Zebra ZD421t prints black only, so the app prints a black "print layer" lined up onto stock that already carries the color graphics.

The ZD421t (part ZD4A043-301E00EZ) is a thermal transfer (ribbon) printer at 300 dpi, so a 4x6 label is 1200 x 1800 dots. 203 dpi stays supported in the software in case a 203 dpi printer is added. All three label types print on one shared pre-printed roll.

| Layer | Printed by | Contains |
| --- | --- | --- |
| Pre-printed, identical on every label | Label supplier, before the roll arrives | Yellow title bar, IO circle, wordmark, red GHS diamonds with their symbols |
| Print layer | Zebra, by this app | Black text and rules (including each label's title), all variable fields, the QR code, and on PEEK and Carbon Fiber a solid black box covering the GHS diamonds |

- **Black box margin.** The box must cover the diamonds with margin to spare, so a slightly misaligned label still shows no red edge. Measured margin after the InDesign fix: at least 1.40 mm (16.6 dots at 300 dpi) on every side.
- **Print method: raw ZPL.** Each page is rendered at exactly the printer dpi (300) to pure 1-bit black and white (no dithering, no gray) and sent as a ZPL graphic. Copies of the same S/N go as one image with a quantity. This gives dot-exact placement, no driver scaling and no dependency on a PDF viewer. Driver-based printing stays only as a fallback for testing on non-Zebra printers.
- **Registration.** Pre-printed stock means the black layer must land on the color art every time. The app has a saved X/Y offset in printer dots and an alignment test print. The printer's own media calibration still applies, and the app never changes printer settings such as darkness or speed.
- **No gray on the print layer.** Thermal printing can't reproduce gray cleanly. Anything not solid black must either be pre-printed or converted to solid black.

---

## 8. App design

The app is one native Tkinter window packaged as a single .exe. It follows IO Software Design Standards 1.4, Identity Master 2.4, Typography 1.1 and the TK_INTERFACE_RULES recipe, all in the IO standards zip.

- **Header:** IO circle mark, IMPOSSIBLE OBJECTS in Montserrat Bold caps, a divider, then "Label Maker" as a quieter subtitle. Appearance control (System, Light, Dark) on the right.
- **Fields:** Label type; Starting S/N with a live preview of the range; Number of S/Ns; Labels per S/N (spinbox 1 to 10); Manufacture date, picked from a calendar (Ink and PEEK only); Batch and Roll ID (Carbon Fiber only).
- **Buttons:** Generate is the single yellow primary action. Save PDF, Print and Open PDF are secondary and stay disabled until labels exist. Printer setup holds the printer choice, dpi, X/Y offset and the alignment test.
- **Preview:** shows the color version so operators see the finished label, with a toggle to show only what the Zebra will print.
- **Validation:** errors appear as text under the field, never as color alone. Generate stays disabled while anything is invalid, and Print always asks for confirmation first.
- **Fonts:** Montserrat 8.000 from the IO font kit, bundled and loaded privately by the app, never installed system-wide.
- **Settings:** stored in `%APPDATA%\IO Label Maker\settings.json`: theme, last label type, output folder, printer, dpi and offsets.
- **Build:** PyInstaller one-file windowed .exe, a build.bat that rebuilds from scratch, and pinned dependency versions.

---

## 9. Assets and folder layout

All assets are in hand.

| Asset | Where it is | Status |
| --- | --- | --- |
| Thermal Labels.pdf: each label in two versions, full color and with pre-printed elements hidden | `context\Thermal Labels.pdf` (this is the copy Prompt 1 uses; an older location is `Documents\InDesign PDF Assets\Ink & Powder Label\6x4\`) | Re-exported 18 Nov (enlarged box, metric kerning); copied to `assets\`, measured in DECISIONS.md section 2 |
| InDesign source | `context\Thermal Labels.indd` | Adam edits it; agents never open or modify it |
| IO Identity and Software Standards, 3 Nov 2026 | Already extracted in `context\IO-Identity-and-Software-Standards_2026-11-03\IO-Identity-and-Software-Standards_2026-11-03\` | Governs UI design |
| IO Open Fonts, 3 Nov 2026 | Already extracted in `context\IO-Open-Fonts_2026-11-03\IO-Open-Fonts\` | Montserrat 8.000 Regular, Medium, Bold and OFL license |
| IO logo, dark and light versions | Supplied by Adam 18 Nov: `assets\io-logo-dark-text.png`, `io-logo-light-text.png`; 600 px circle-mark crops `io-circle-mark-600.png` (light UI) and `io-circle-mark-light-600.png` (dark UI) | Use for the app header and the .ico |
| Carbon Fiber label screenshot | claude.ai project chat | Reference only |
| v1 Flask app | Adam's PC, its own folder | Keep untouched |

Project folder after Prompt 1:

```
Documents\Claude\My Apps\label-maker-v2\
  EXECUTIVE_AGENT_HANDOFF.md   this file (executive agent)
  exec/                        executive agent only
    NEXT_PROMPT.md
    reviews/
  context/                     source material from Adam; read-only for both agents
    Thermal Labels.pdf, Thermal Labels.indd
    IO-Identity-and-Software-Standards_2026-11-03/  (extracted)
    IO-Open-Fonts_2026-11-03/                       (extracted)
  DECISIONS.md                 Claude Code; running record of what was built
  .venv/                       Python 3.11.9 venv (Claude Code)
  assets/                      Thermal Labels.pdf copy, logo PNGs, kerning_kit_regular.json, qr_modules_29x29.txt
  fonts/                       Montserrat Regular/Medium/Bold + license
  docs/standards/              extracted IO standards
  docs/inspection/             Prompt 1 report, renders, comparison images
  tools/                       inspect_template.py, build_spacing_and_qr.py (re-run after any template re-export)
  (later) labelgen.py, app.py, theme.py, branding.py, tests/, output/, README.md, build.bat
```

---

## 10. Decision log

Every decision is confirmed by Adam. Newest first.

| When | Decision | Source |
| --- | --- | --- |
| 18 Nov 2026 | Printer not yet delivered: run Prompt 5 before the first real print; the first print uses the .exe | Adam |
| 18 Nov 2026 | Tidy two cosmetic issues in Prompt 5: the focused combobox's thick arrow bar and the date picker's thick left-edge bar | Adam |
| 18 Nov 2026 | ZPL job: one RAW job, one ^XA…^XZ format per S/N with ^PQ copies; graphics Z64 (zlib + base64, CRC-16/XMODEM over the base64 text) with uncompressed hex as a setup option; only ^XA ^PW ^LL ^FO ^GF ^FS ^PQ ^XZ are ever sent; 180° turn done in the bitmap, never with ^PO | Prompt 4 design, accepted by executive review (DECISIONS 7.2–7.3) |
| 18 Nov 2026 | Status says "Sent", not "Printed", because Windows only confirms hand-off to the printer | Prompt 4, accepted (DECISIONS 7.6) |
| 18 Nov 2026 | UI layout: SAVE PDF, OPEN PDF, PRINT, PDF WITH ARTWORK and PRINTER SETUP sit under the preview; GENERATE is the single yellow button under the form; form fields scroll at 125% on 1366 x 768 | Prompt 3 deviation, accepted by executive review (DECISIONS 6.5) |
| 18 Nov 2026 | Light appearance uses IO Black for focus and hover instead of IO Yellow (yellow on white is about 1.5:1, below the 3:1 focus minimum) | Prompt 3 deviation, accepted by executive review (DECISIONS 6.3) |
| 18 Nov 2026 | **Print at 300 dpi** (replaces "Print at 203 dpi"): the ZD421t is part ZD4A043-301E00EZ, the 300 dpi model. Engine default `PRINTER_DPI = 300`; 203 stays supported; QR is 6 dots/module (41.76 pt) at 300 | Adam (via Claude Code, DECISIONS 5.9) |
| 18 Nov 2026 | Field values stay in the IO kit Montserrat Regular 8.000 (unhinted). They render 1–8% lighter than the template's hinted text at 300 dpi; judge on the first physical print, and switch to a hinted Montserrat 9.000 Regular only if it looks uneven | Executive agent recommendation, pending Adam's physical check |
| 18 Nov 2026 | Logo: use Adam's supplied dark and light PNGs (600 px circle-mark crops) for the header and .ico; the label PDF's 101 px mark is not used | Adam (via Claude Code, DECISIONS 2.8) |
| 18 Nov 2026 | QR snapped to whole printer dots (4 dots/module at 203 dpi, 6 at 300; same centre); template vector QR is whited out and redrawn from the module grid. Encodes https://impossible-objects.com/ | Adam (via Claude Code, DECISIONS 2.7) |
| 18 Nov 2026 | Batch and Roll ID: block, never shrink. Always 9 pt; width checked against 110.88 pt with an inline "Shorten by about N characters" error; 40 characters stays as an outer cap | Adam (via Claude Code, DECISIONS 2.2) |
| 18 Nov 2026 | Template re-exported with metric kerning; engine sets fields in kit Montserrat Regular 9 pt with the kit's metric kerning (0.000 pt width difference on all placeholders) | Adam (via Claude Code, DECISIONS 2.3) |
| 18 Nov 2026 | Print-layer colors stay as designed in the PDF; conversion to solid black happens when rendering to 1-bit | Executive agent recommendation, consistent with Adam's "no gray" rule |
| 17 Nov 2026 | Black box on PEEK and Carbon Fiber gets enlarged in InDesign (target about 1.5 mm past the diamonds on every side, at least 1 mm) before Prompt 1; the app does not draw its own box | Adam |
| 17 Nov 2026 | Template font stays as is in InDesign; Prompt 1 finds the closest IO kit weight for each variable field and the engine uses that weight; any mismatch is recorded in DECISIONS.md | Adam |
| 17 Nov 2026 | Source files live in `context\` (already extracted); prompts copy from there, never from zips | Adam (folder setup) |
| 17 Nov 2026 | Executive role moves to a Cowork agent; this file becomes the source of truth | Adam |
| 17 Nov 2026 | Manufacture date is picked from a calendar, not typed; defaults to today | Adam |
| 17 Nov 2026 | Thermal Labels.pdf holds two versions of each label; the hidden-elements version is the print layer, the color version is for preview | Adam |
| 17 Nov 2026 | ~~Print at 203 dpi~~ (superseded 18 Nov by 300 dpi) | Adam |
| 17 Nov 2026 | One pre-printed stock for all three types: yellow title bar, IO circle, wordmark, red GHS diamonds with symbols | Adam |
| 17 Nov 2026 | On PEEK and Carbon Fiber, the Zebra prints a solid black box over the pre-printed GHS diamonds | Adam |
| 17 Nov 2026 | Printer is a Zebra ZD421t; color art is pre-printed; app prints the black layer only, via raw ZPL | Adam |
| 17 Nov 2026 | Executive agent plans and reviews; Claude Code builds | Adam |
| Nov 2026 | Carbon Fiber S/N: middle number increments, suffix stays as typed | Adam |
| Nov 2026 | Output: Save PDF plus a Print button | Adam |
| Nov 2026 | v2 is a native .exe with no browser; v1 is kept untouched | Adam |
| Nov 2026 | Powder renamed PEEK; the PM- prefix stays | Adam |
| Nov 2026 | Labels per S/N (1 to 10) replaces the old fixed counts for all three types | Adam |
| Nov 2026 | No manufacture date on Carbon Fiber | Adam |
| Nov 2026 | Number of S/Ns capped at 100 per run | Adam |
| Nov 2026 | Dynamic QR deferred; hook built but switched off | Adam |
| Nov 2026 | UI follows the IO standards package dated 3 Nov 2026 | Adam |

---

## 11. Open items

- [x] Black box enlarged in InDesign; at least 1.40 mm past the red art on every side (18 Nov).
- [x] Logo artwork supplied, dark and light (18 Nov).
- [x] Field font confirmed: kit Montserrat Regular, exact match (18 Nov).
- [x] Printer resolution confirmed: 300 dpi (ZD4A043-301E00EZ) (18 Nov).
- [ ] At the first physical print (after Prompt 4), Adam checks: S/N and date strokes look as even and as heavy as the static text next to them (font hinting, DECISIONS 4); the 6 pt address block is legible; no red shows through or around the black box; the printed QR scans on a phone.
- [ ] Prompt 5 / printer PC: confirm the fields show Montserrat on a PC where Montserrat is **not** installed system-wide (Adam's dev PC has Montserrat 9.000 installed, so the private font load is unproven there). The printer PC is the natural test.
- [ ] **First real print** (Adam, `docs\FIRST_PRINT_CHECKLIST.md`): record offset, Turn print 180°, Z64 accepted or uncompressed needed, black-box coverage, value text vs static text, 6 pt address, QR scan, labels in S/N order, and notes from one full operator run.
- [ ] Screenshots of PRINTER SETUP and the print confirm dialog (missing: the screen was locked during Prompt 4). Prompt 5 step 1.
- [ ] Cosmetic: the focused combobox's arrow area draws as a thick bar, and the date picker has a thick bar down its left edge. Adam wants both fixed: in Prompt 5 step 1.
- [ ] Prompt 5: keep the .exe lean. `pymupdf==2.1` pulls in pymupdf-layout, pymupdf4llm and onnxruntime, which the app never imports; exclude them from the build.

---

## 12. Claude Code prompts

Prompts 1 to 4 are done. Prompt 5 was rewritten on 18 Nov after the Prompt 4 review: cosmetic fixes Adam asked for, missing dialog screenshots, packaging details (pywin32, babel, lean build), printer-PC font check; the first real print follows it, once the printer arrives. Run them in order from the project folder, one at a time, with a review after each. Each prompt below is followed by what to check in your review, on top of the checks the prompt itself asks Claude Code to make.

### Prompt 1: set up and inspect

```
We're building v2 of an internal Impossible Objects label tool: a native Windows desktop app (Tkinter, single .exe via PyInstaller) that fills in variable fields on 4x6 labels and prints them at 203 dpi on a Zebra ZD421t thermal transfer printer. All three label types share one pre-printed roll that already carries the color art: yellow title bar, IO circle, wordmark, and red GHS diamonds with their symbols. The Zebra prints only the black layer. On PEEK and Carbon Fiber labels that layer includes a solid black box that covers the pre-printed GHS diamonds.

An older v1 Flask app exists elsewhere on this machine. Do NOT touch, move or modify it. Everything for v2 lives in this folder. EXECUTIVE_AGENT_HANDOFF.md and the exec/ folder belong to the executive agent: read them if useful, but never edit them. context/ holds source material from me (label PDF, InDesign file, extracted IO standards and fonts): copy from it, never modify, move or delete anything in it, and never open the .indd.

STANDING RULE: keep DECISIONS.md at the project root, updated as you go: every measured coordinate, format rule, edge case, assumption and deviation from my instructions, with the reason. It will be used to write a handoff document that lets someone rebuild the app from scratch, so it must always match the code.

Step 1: assets
- Create assets/, fonts/, docs/standards/.
- Copy into assets/: context/Thermal Labels.pdf. Record its file size, modified time and SHA-256 in DECISIONS.md.
- Copy into fonts/ from context/IO-Open-Fonts_2026-11-03/IO-Open-Fonts/: Montserrat-Regular.ttf, Montserrat-Medium.ttf, Montserrat-Bold.ttf, Montserrat-OFL.txt and font-manifest.json.
- Copy into docs/standards/ from context/IO-Identity-and-Software-Standards_2026-11-03/IO-Identity-and-Software-Standards_2026-11-03/: standards/identity-master.md, standards/software-design-standards.md, standards/typography.md, references/supporting/TK_INTERFACE_RULES.md, references/supporting/branding.py and AI-START-GUIDE.txt. Read them as design guidance. Don't execute branding.py.

Step 2: inspect assets/Thermal Labels.pdf with PyMuPDF and report:
- Page count and size (expect 288 x 432 pt, portrait). The file holds two versions of each label: COLOR (all elements) and PRINT LAYER (pre-printed elements hidden). Identify every page and pair them: Ink, PEEK and Carbon Fiber, each as COLOR and PRINT LAYER. (A pre-check found page order CF COLOR, CF PRINT, Ink COLOR, Ink PRINT, PEEK COLOR, PEEK PRINT; confirm, don't assume.)
- Check each pair lines up: elements present in both versions must have identical coordinates. Report any offset.
- Every modifiable field's placeholder text, font, size, color, origin and bbox (from the PRINT LAYER page, cross-checked against COLOR), plus its usable width before the next column or margin:
  - Ink and PEEK: S/N (expect "IS-4095", "PM-5087") and Manufacture Date (M/D/YYYY).
  - Carbon Fiber: S/N ("FR-5001-1600"), Batch ("A4-07-01"), Roll ID ("Engineering").
- Font match: the PDF embeds a Montserrat build that is not one of our three kit files (it reports as "Montserrat-Thin", probably a variable font). For each variable field, compare the placeholder's measured width with the width of the same text at the same size in fonts/Montserrat-Regular, -Medium and -Bold, and also compare stroke weight visually at high zoom. Record the closest kit weight per field and the width difference in pt. The engine will use that weight; I've chosen not to restyle the InDesign file.
- PRINT LAYER purity: list every element on each PRINT LAYER page that is not solid black or near-black (every RGB channel <= 0x30), including gray text, gradients and images. These would print badly on the Zebra. Expected: the rules and the address block are #333232; those are already approved to convert to solid black, so just list them. Anything else is a surprise.
- Pre-printed check: the elements on COLOR but absent from PRINT LAYER should be exactly the yellow title rule, the IO logo (circle mark and wordmark) and the GHS diamonds with symbols. Report any difference either way.
- Black box: confirm a solid black box is on the PEEK and Carbon Fiber PRINT LAYER pages and not on Ink. The stock is shared, so measure how far the box extends beyond the GHS diamonds on each side, using the extent of the actual red pixels rendered at 600 dpi from the Ink COLOR page (not just the image bbox), and flag any side under 1 mm (8 dots at 203 dpi). I've just enlarged the box in InDesign; this checks that fix.
- The QR code's bbox and how it is stored.
- Whether the IO circle mark can be extracted for the app header, at what pixel size, and whether that is enough for a 256 px .ico; also check this folder for logo files.

Write all of this into DECISIONS.md and show me a summary table. Render every page at 203 dpi, plus a check composite for PEEK and Carbon Fiber: the Ink COLOR page's pre-printed elements underneath that label's PRINT LAYER, showing how the finished label will look on the shared stock. Show me all of them. Then STOP and wait for my confirmation.
```

**Review points:** six pages found and paired correctly; pairs line up exactly; every field measured with a usable width; a kit weight chosen per field with its width difference; the purity list holds only the #333232 rules and address block, or each extra item is explained; the pre-printed difference matches the expected elements exactly; the black box is on PEEK and Carbon Fiber only, with at least 1 mm margin on every side (re-measure it yourself from the renders); the check composites show no red around the box; the PDF's SHA-256 differs from the pre-check copy (proves the fixed export was used). Take any surprise to Adam before Prompt 2, since it may mean the InDesign file needs fixing rather than the code.

### Prompt 2: label engine

```
Confirmed. Build the label engine, labelgen.py (no UI yet). Reuse the existing .venv. Write requirements.txt (runtime) and requirements-dev.txt (pytest, opencv-python-headless for QR decoding in tests), every version pinned to what is installed.

DECISIONS.md section 2 is the spec for every measurement below. Read it first and take numbers from it, not from this prompt.

Label types (key / display name):
- "ink" / "Ink": S/N IS-NNNN; fields S/N and Manufacture Date
- "peek" / "PEEK" (formerly Powder; prefix stays PM): S/N PM-NNNN; fields S/N and Manufacture Date
- "cf" / "Carbon Fiber": S/N FR-NNNN-SSSS; fields S/N, Batch and Roll ID; no date
Put all per-type data (COLOR and PRINT LAYER page indexes, each field's placeholder, origin, InDesign frame rect and 110.88 pt fit limit, S/N pattern, which fields apply, QR bbox and centre) in one config module, so a new label type or a re-exported template is a config change.

Templates, both from assets/Thermal Labels.pdf as paired in DECISIONS.md 2.1:
- PRINT LAYER page: what the Zebra prints. Do NOT rewrite its colors in the PDF. Conversion to solid black happens in one function, print_bitmap(page, dpi) -> 1-bit image: render with anti-aliasing off, then every non-white pixel becomes black (DECISIONS 2.4). Set fitz.TOOLS.set_aa_level(0) only inside that function and restore the previous level before returning, so on-screen previews stay smooth.
- COLOR page: used only for on-screen preview and optional "with artwork" PDFs.

Serial parsing:
- Ink/PEEK: accept "4095", "IS-4095", "IS4095", "is 4095"; the prefix must match the type; normalize to PREFIX-NNNN.
- Carbon Fiber: the full starting S/N, e.g. "FR-5001-1600". Only the 4-digit middle increments; prefix and suffix stay as typed. Accept missing dashes and lowercase; normalize to uppercase with dashes.
- Past 9999: render 5 digits and return a warning; never wrap to 0000.
- Raise ValueError with a plain-language message on bad input.

Other inputs:
- serial_count 1..100 (MAX_SERIALS constant); labels_per_serial 1..10, whole numbers.
- date (Ink/PEEK): a datetime.date from the UI's date picker, default today, printed as f"{d.month}/{d.day}/{d.year}".
- batch and roll_id (Carbon Fiber): free text, same for the whole run, required, stripped, 40 characters as an outer cap. Reject any character the font has no glyph for, naming the character.

Text layout (DECISIONS 2.3), one function used by both drawing and the fit check:
- fonts/Montserrat-Regular.ttf, 9 pt, tracking 0, plus the kit's metric kerning between each pair of characters from assets/kerning_kit_regular.json (value x 9/1000 pt; missing pairs = 0). Place glyphs individually at the field's captured origin; PyMuPDF's insert_text does not kern.
- Fit check, per DECISIONS 2.2 "block only, never shrink": fit_check(label_type, field, text) returns whether the laid-out width fits 110.88 pt, the excess in pt, and N = ceil(excess / average character width of that text). Build raises ValueError "Too long to fit on the label. Shorten by about N characters." Apply it to every field as a safeguard.

Rendering. For each unique S/N, build one finished page from each template:
- Replace each field: add a redaction for the field's InDesign frame rect (DECISIONS 2.2) and apply_redactions(images=PDF_REDACT_IMAGE_NONE, graphics=PDF_REDACT_LINE_ART_NONE). Assert the page's vector drawing count is unchanged afterwards (no rule removed) and the placeholder text is gone. Then draw the new value with the layout above. Text is pure black on the print layer and #231f20-equivalent (K only, the template's color) on the COLOR page.
- QR, per DECISIONS 2.7: white out the template QR bbox on both pages, then draw the 29 x 29 grid from assets/qr_modules_29x29.txt snapped to whole printer dots, centred on the template QR centre. Compute dots per module from the target dpi: the largest whole number that keeps the code inside the template bbox (203 dpi gives 4, 300 dpi gives 6). Snap the top-left corner to a whole dot. So build takes dpi (default 203) and LabelJob records it.
- Leave everything else untouched, including the black box.
- Return a LabelJob: dpi, a list of (serial, copies, print_page, color_page) plus warnings. Don't duplicate pages for copies here; the printer uses a quantity.
- export_pdf(job, path, with_artwork=False): one page per physical label, grouped by serial (S1 x copies, S2 x copies, ...). False writes the print layer; True writes the COLOR version.
- Default filename like "Ink_IS-4095_to_IS-4097_x2.pdf".

QR hook (off): qr_payload(label_type, fields) -> str | None returning None, plus DYNAMIC_QR = False. When True, encode the payload to a module matrix (pin the library you choose) and draw it with the same whole-dot snapping, inside the template QR bbox, on both templates; raise a clear error if the payload needs a QR too large to fit at 3 or more dots per module. Unit-test that path with a dummy payload, ship it off, and document how to enable it in DECISIONS.md.

Add a CLI (python labelgen.py --type cf --start FR-5001-1600 --serials 3 --per 2 --batch A4-07-01 --roll Engineering [--artwork] [--dpi 203]) and pytest tests for:
- parsing, increments (9999 rollover warning, Carbon Fiber suffix kept), copies and page order, date format;
- fit check: "Engineering" fits; "Engineering trial roll for customer XYZ" is rejected with a sensible N; a 41-character input is rejected by the cap; a character with no glyph is rejected;
- placeholder round trip: build each label type with its own placeholder values (IS-4095 / 6/18/2026, PM-5087 / 6/18/2026, FR-5001-1600 / A4-07-01 / Engineering) and compare each field's frame area with the untouched template, both through print_bitmap at 203 dpi. They should be pixel-identical; allow at most 1% of the field's black pixels to differ, and report the actual count;
- print-layer purity: before thresholding, every pixel of each print-layer render is white or one of the approved colors in DECISIONS 2.4 (fail on anything new); after print_bitmap, only pure black and pure white;
- QR: at 203 and 300 dpi, every module is exactly n x n dots (4 and 6), the code sits inside the template bbox, and the print_bitmap render decodes to https://impossible-objects.com/;
- redaction safety: drawing count unchanged, no placeholder text remains;
- aa level is restored after print_bitmap.

Run the tests. Generate one sample of each type into output/ (Carbon Fiber with a long-but-fitting Roll ID), render the print layer and the COLOR version at 203 dpi, and show me. Check that replaced text matches the original position, size, weight and spacing; no placeholder text remains; no rules, QR or black box are clipped; and every page has the right values. Fix until clean, then update DECISIONS.md (including the QR size at 300 dpi and the measured round-trip pixel differences).
```

**Review points:** all tests pass, including the placeholder round trip (check the reported pixel differences yourself), purity and QR tests at both dpi; open the sample renders and check every S/N, date, batch and roll ID; the Carbon Fiber suffix survives incrementing; 9999 rollover gives a warning; the rules count is unchanged after redaction; requirements files are pinned; DECISIONS.md matches the code. Revised 18 Nov after the Prompt 1 review (see `exec/reviews/prompt-1-review.md`).

### Prompt 3: desktop window

```
Build the Tkinter desktop UI: app.py, theme.py, branding.py (add tkcalendar, pinned, to requirements.txt), following docs/standards/ (software-design-standards.md, identity-master.md, typography.md, TK_INTERFACE_RULES.md). Adapt docs/standards/branding.py into our own branding.py (palette tokens, font roles, px() scaling). dark_theme.py was not supplied, so write theme.py yourself per TK_INTERFACE_RULES section 5, with BOTH dark and light themes (light roles per software-design-standards section 7). No hex values outside branding.py.

Startup order (TK_INTERFACE_RULES section 1): multiprocessing.freeze_support(); Per-Monitor-v2 DPI awareness via ctypes.c_void_p(-4) with argtypes set; an AppUserModelID; load the bundled Montserrat privately (AddFontResourceExW with FR_PRIVATE, never a system install); build the root withdrawn; apply UI scale; apply the theme; build widgets; show. Set TkTextFont and the Entry/Spinbox/Combobox fonts to Montserrat, and verify field values actually render in it.

Header: IO circle mark (assets/io-circle-mark-600.png in the light theme, assets/io-circle-mark-light-600.png in the dark theme, swapped when the appearance changes; see DECISIONS 2.8), "IMPOSSIBLE OBJECTS" in Montserrat Bold caps, a vertical divider, then "Label Maker" as a quieter subtitle. On the right, an appearance control (System / Light / Dark) that starts from the Windows setting and remembers an override.

Form (ALL CAPS Field.TLabel captions above each field):
- LABEL TYPE: readonly combobox: Ink, PEEK, Carbon Fiber.
- STARTING S/N: entry with a live hint of the normalized range ("IS-4095 to IS-4097"); placeholder changes by type.
- NUMBER OF S/Ns: spinbox 1..100.
- LABELS PER S/N: ttk.Spinbox 1..10. A validatecommand rejects any keystroke producing a non-digit or a value outside 1..10 (empty allowed while typing); empty on focus-out reverts to 1. Default 1.
- MANUFACTURE DATE (Ink/PEEK only; hidden for Carbon Fiber): picked, never typed. A read-only field shows the chosen date as M/D/YYYY, defaulting to today. Clicking the field or its calendar button, or pressing Enter or Space on it, opens a popup picker (tkcalendar.Calendar in a Toplevel, styled from branding tokens in both themes). The picker is fully keyboard-operable: arrow keys move, Enter selects, Escape cancels, and focus returns to the field. A "Today" quiet button resets it.
- BATCH and ROLL ID (Carbon Fiber only): entries with a 40-character max enforced in the widget, and an inline error if the engine says the text won't fit.
- Summary line: "3 S/Ns x 2 labels = 6 labels".
- Buttons: GENERATE is the single yellow Main.TButton. SAVE PDF, PRINT, OPEN PDF and PRINTER SETUP are Secondary buttons; the first three stay disabled until labels are generated. Leave PRINT and PRINTER SETUP as stubs for the next prompt.
- Preview pane: the generated label, previous/next by S/N, and a "Show print layer only" toggle. Color view: labelgen.preview_image() of the COLOR page. Print-layer view: labelgen.print_bitmap() of the print page at the job's dpi, i.e. exactly the dots the Zebra will get, downscaled smoothly for display. Show the S/N, copy count and "300 dpi" under the preview.

Use the engine, don't re-implement it (DECISIONS section 5): labelgen.validate() for live checks and FieldError.field to put each message under the right field; the engine's parser for the live S/N range hint; fit_check() on every keystroke in BATCH and ROLL ID, showing its message ("Too long to fit on the label. Shorten by about N characters.") under the field; build() with dpi = label_config.PRINTER_DPI (300). Run build() off the Tk thread with a visible busy state, so a 100-S/N run never freezes the window; update widgets only from the Tk thread.

Behavior: inline text errors (never color alone); GENERATE disabled while anything is invalid; engine warnings (9999 rollover) in a visible warning strip; full keyboard route with visible focus, Enter triggers GENERATE; remember last label type, theme, output folder and printer dpi (default 300) in %APPDATA%\IO Label Maker\settings.json; minimum window size fits a 1366x768 screen at 125%.

Run it. Screenshot both themes at 100% and 150% with each label type, plus the calendar popup open and an inline error showing. Check them against "Verification before release" in software-design-standards.md section 8, show me, and update DECISIONS.md.
```

**Review points:** check the screenshots against the IO standards yourself, not just Claude Code's own report: header lockup, one yellow button only, no stray yellow dividers, readable focus states in both themes, Montserrat in field values (not Segoe UI), nothing clipped at 150%. Confirm the date can't be typed and the picker works by keyboard. Confirm labels per S/N rejects 0, 11, letters and decimals. Confirm a too-long Roll ID shows the engine's message under the field and disables Generate, the print-layer toggle shows the 1-bit render, and a 100-S/N run keeps the window responsive.

### Prompt 4: Zebra printing and saving

```
Wire up Zebra printing and finish output. Add pywin32 (pinned). Read DECISIONS.md sections 5 and 6 first: the engine (labelgen.py) and the window (app.py) already exist, so extend them; don't rebuild what's there.

Already done in Prompt 3, keep as is: SAVE PDF (Save As in the remembered folder, engine default name, PDF WITH ARTWORK toggle, Windows' own overwrite prompt), OPEN PDF, the stale-labels rule, the engine lock and the worker-thread pattern used by GENERATE.

Small fixes first:
- Spinbox validation: accept ASCII digits only (p.isascii() and p.isdigit()). Today "²" passes isdigit() and int() then raises inside the validatecommand.
- SAVE PDF and OPEN PDF export on the Tk thread. A 100 x 10 run is 1,000 pages, so move export onto a worker thread with the same busy state as GENERATE.

PRINTER SETUP dialog: extend the existing one (it already has 300 / 203 dpi, SAVE / CANCEL, Esc):
- Printer: dropdown of installed printers (win32print.EnumPrinters). Default to one whose name contains "ZD421" or "ZDesigner", else the Windows default. Remember the choice.
- Resolution: 300 dpi by default (label_config.PRINTER_DPI; the ZD421t here is ZD4A043, 300 dpi), 203 as an option, as now. If the selected Zebra driver reports a different resolution (GetDeviceCaps LOGPIXELSX), show a warning here and in the confirm dialog.
- Offset X and Y in printer dots, whole numbers from -100 to 100, remembered, with the mm equivalent at the chosen dpi shown.
- Alignment test: prints one label of the current type with sample values PLUS a thin black frame 1 mm inside the label edge and small crosshairs at each variable field's origin, so the operator can see how the black layer sits on the pre-printed art and adjust the offset. It goes through the same confirm dialog as PRINT.
- Mode: ZPL (default for Zebra printers) or Windows driver (fallback, chosen automatically for non-Zebra printers such as Microsoft Print to PDF).

PRINT, both modes:
- Show a confirm dialog first: printer, mode, dpi, offset, number of physical labels and the S/N range. Print only on confirm. Enter must not confirm by accident: focus starts on CANCEL.
- If the job was built at a different dpi than the printer setting, rebuild it at the printer dpi first (the QR is snapped per dpi; DECISIONS 5.9).
- Run rendering, encoding and sending on a worker thread with the busy state; the window stays responsive.
- Report the outcome in plain words in the status line. If the job fails, say so and why; never show success after a swallowed error.

PRINT, ZPL mode:
- For each unique S/N: get the 1-bit image from labelgen.print_bitmap(page, dpi) (don't write a second renderer), and apply the X/Y offset by shifting the bitmap inside a label-size canvas (pad one side, crop the other), because ^LH and ^FO don't take negative values.
- Pack rows MSB-first with 1 = black and emit one label format per S/N: ^XA ^PW<width dots> ^LL<length dots> ^FO0,0^GFA,<total bytes>,<total bytes>,<bytes per row>,<data> ^PQ<copies> ^XZ. Compress the graphic data with Z64 (zlib + base64 with CRC) or ZPL ASCII hex compression; pick one and document it.
- Never send commands that change the printer's stored configuration: no ^JU, darkness, speed, media type or sensor commands. Media setup and calibration stay on the printer.
- Send the whole job as one RAW print job through win32print (StartDocPrinter with datatype "RAW", then WritePrinter).

PRINT, driver fallback: render the print layer at the device dpi (GetDeviceCaps) and draw it 1:1 at 4x6 on a win32ui printer DC, with no fit-to-page. Warn in the confirm dialog if the paper size isn't 4x6.

Tests without the Zebra:
- Unit-test the ZPL encoder by decoding your own ^GF output back to an image and asserting it matches print_bitmap pixel for pixel, at both 300 and 203 dpi, with and without positive and negative offsets.
- Assert the generated job contains only ^XA, ^PW, ^LL, ^FO, ^GF, ^PQ and ^XZ.
- Write one generated ZPL job (Carbon Fiber, 2 S/Ns x 2 copies, 300 dpi) to output/sample.zpl for inspection.
- Test the driver fallback against Microsoft Print to PDF and compare it with the generated PDF at actual size.
- The confirm dialog appears before anything is sent, and CANCEL sends nothing (mock the sender).

Then give me a step-by-step for the first real test on the ZD421t: run the printer's own media calibration, print the alignment test on pre-printed stock, adjust the offset, then print one real label of each type and check: no red shows around or through the black box on PEEK and Carbon Fiber; S/N and date strokes look as even and as heavy as the static text beside them; the 6 pt address is legible; the QR scans on a phone. Also ask me to run one full operator workflow (type, S/N, count, date or batch, generate, check preview, print) and note anything awkward. Update DECISIONS.md.
```

**Review points:** the ZPL round-trip tests pass at both dpi with offsets; open output/sample.zpl and confirm it holds only ^XA, ^PW, ^LL, ^FO, ^GF, ^PQ and ^XZ, with no ^JU, ^MD, ~SD, ^MN, ^MT, ^PR or other configuration commands; decode its ^GF data yourself and compare with the print layer; the confirm dialog shows every required item, starts on CANCEL, and Print never runs without it; printing and saving run off the Tk thread. The first physical print is Adam's: hand him the step-by-step and record his results (offsets, any red showing, text evenness, QR scan) in the decision log.



### Prompt 5: build the .exe

```
Finish the app: two cosmetic fixes, then package it as a single windowed .exe, "IO Label Maker.exe". Read DECISIONS.md first (sections 6 and 7 describe the window and printing as built). The Zebra hasn't arrived yet, so nothing in this prompt can touch a real printer; the first real print will use the .exe you build.

Step 1: cosmetic fixes (Adam asked for these)
- LABEL TYPE combobox (and the APPEARANCE one): when focused, the arrow area draws as a thick solid bar in the focus colour. Make the arrow area look like part of the field in every state: same background as the field, a plain arrow in the text colour, and a separator no heavier than the field border. The focus ring goes around the whole control only. Fix it in theme.py for both appearances.
- Date picker: the calendar has a thick bar down its left edge (likely the hidden week-number column or a border). Remove it, so the grid has the same thin border on all four sides, in both appearances.
- Re-capture with tools/capture_ui.py (make sure the screen is unlocked): the focused LABEL TYPE combobox and the open date picker in both appearances at 100% and 150%, plus the PRINTER SETUP and print confirm dialogs in both appearances (missing from Prompt 4 because the screen was locked). Run the full test suite.

Step 2: package
- PyInstaller, one file, windowed, from a committed .spec file. Bundle assets/ (Thermal Labels.pdf, the logo PNGs, kerning_kit_regular.json, qr_modules_29x29.txt) and fonts/ with the licence files. Include what tkcalendar and babel need (babel locale data) and the pywin32 modules the app uses (win32print, win32ui, win32con, pywintypes). Resolve paths through sys._MEIPASS when frozen (resource_path() already does this).
- Make an .ico (16 to 256 px) from assets/io-circle-mark-600.png, choosing the treatment per TK_INTERFACE_RULES and recording it in DECISIONS.md. Use it for the .exe and the window.
- Keep the .exe lean: the app imports only pymupdf, but pymupdf 2.1 pulls in pymupdf-layout, pymupdf4llm and onnxruntime (DECISIONS 4). Exclude everything the app never imports, confirm the .exe still works, and record its size in DECISIONS.md.
- Write build.bat: recreate the venv, install pinned requirements, run the tests, run PyInstaller from the .spec. Output to dist\IO Label Maker.exe.

Step 3: test the built .exe, not the script
- Launch it from a folder outside the project (copy it to a temp folder).
- Confirm Montserrat in the labels and in the UI fields. This PC has Montserrat installed system-wide, so also write docs/PRINTER_PC_CHECK.md: a one-minute check for the printer PC, where Montserrat isn't installed, that the field text and captions are Montserrat (what to look at, with a reference screenshot).
- All three label types end to end: generate, SAVE PDF with and without artwork, OPEN PDF, PRINT through the driver fallback to Microsoft Print to PDF and compare the result with the saved PDF. For ZPL mode, confirm PRINT reaches the confirm dialog with the right details and CANCEL sends nothing (the ZPL encoder itself is covered by the test suite).
- Settings persist across restarts; both appearances work; the window and taskbar show the new icon.

Step 4: documentation
- Update docs/FIRST_PRINT_CHECKLIST.md for the .exe: run "IO Label Maker.exe" instead of the script, and add a first step for when the printer arrives: install Zebra's ZDesigner driver for the ZD421t, connect by USB, set the driver's label size to 4 x 6 in, and print the driver's own test label. Keep everything else.
- README.md: what the app does; how to run it; how to rebuild it (build.bat); where settings live; Zebra setup (ZDesigner driver, media calibration, alignment test, offsets, Turn print 180°, Z64 vs uncompressed); how to update a label template (re-export from InDesign into context\, copy to assets\, rerun tools\inspect_template.py and tools\build_spacing_and_qr.py, update label_config.py); how to enable dynamic QR codes later; where the first-print checklist is.
- Bring DECISIONS.md fully up to date with the code as built: field coordinates, formats, validation limits, page order, the pre-printed element list, the ZPL encoding, dependency versions, the .exe size and build steps, and every deviation from these prompts.
```

**Review points:** the two cosmetic fixes are visible in the new screenshots in both appearances; the dialog screenshots exist and meet the standards (one yellow button at most, focus visible, words for warnings); the .exe runs from outside the project folder and shows the new icon; its size is recorded and the unused pymupdf extras are gone; README covers every listed topic; DECISIONS.md matches the code (spot-check coordinates and limits against label_config.py); build.bat works from a clean checkout. Then, once the printer arrives, Adam runs the printer-PC font check and the first-print checklist with the .exe; the app counts as complete only after that passes (with a fix-up prompt if the printer needs one).

---

## 13. Final handoff (when Adam says the app is complete)

Write `exec/REBUILD_HANDOFF.md` from DECISIONS.md, README.md and the final source, describing what was actually built rather than this plan. It must let someone rebuild the app from scratch and should cover:

- Purpose and users.
- Label specifications and S/N rules.
- The print layer, the pre-printed stock and the ZPL print path.
- Field coordinates and validation limits.
- Build and packaging steps.
- Every file needed to rebuild (label PDF, fonts, standards, logo).
- A prompt sequence that rebuilds the app from those files.

Adam reviews it before it counts as done.
