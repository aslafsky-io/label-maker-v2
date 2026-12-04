# DECISIONS.md: IO Label Maker v2

Running record of every measurement, rule, edge case, assumption and deviation. It must always match the code. Coordinates are PDF points (1 pt = 1/72 in), origin top-left, y down (PyMuPDF convention), on a 288 x 432 pt page. **The printer is 300 dpi** (Zebra ZD421t, part ZD4A043-301E00EZ, section 5.9): 1 pt = 4.167 dots, 1 mm = 11.81 dots, the 4 x 6 label is 1200 x 1800 dots. Prompt 1 measurements were made assuming 203 dpi (1 pt = 2.819 dots, 1 mm = 7.99 dots); where both matter, both are given.

Last updated: 18 Nov 2026 (Prompt 1 set up and inspect, with Adam's changes; Prompt 2 label engine, section 5; Prompt 3 desktop window, section 6; Prompt 4 Zebra printing, section 7; Prompt 5 cosmetic fixes and the .exe, sections 8 and 9; monochrome template, section 11; per-S/N JSON QR, Batch boxes and Roll ID per S/N, section 16, the larger QR area, section 17, and lower count limits, section 18 (2 Dec 2026); quick reference, section 0).

---

## 0. As built: quick reference

The app as finished in Prompt 5. Details and reasons are in the numbered sections.

| Topic | As built | Section |
| --- | --- | --- |
| Product | "IO Label Maker.exe": one-file, windowed Tkinter app; fills in 4 x 6 thermal labels and prints the black layer on a Zebra ZD421t (ZD4A043, **300 dpi**) loaded with pre-printed stock | 5.9, 9 |
| Label types | `ink` Ink (pages COLOR 2 / PRINT 3), `peek` PEEK (4 / 5), `cf` Carbon Fiber (0 / 1) in `assets\Thermal Labels.pdf` (6 pages, 288 x 432 pt) | 2.1 |
| Variable fields | Montserrat Regular (kit 8.000) 9 pt, kit metric kerning, tracking 0; print layer black, COLOR page CMYK 0/0/0/1 | 2.3, 5.3 |
| Field origins (x, baseline y) and InDesign frames (pt) | Ink and PEEK: S/N 148.50, 104.152 in 148.50, 95.44, 259.38, 107.50; Manufacture Date 148.50, 138.737 in 148.50, 130.03, 259.38, 142.08. Carbon Fiber: S/N 18.00, 104.152 in 18.00, 95.44, 128.88, 107.50; Batch 148.50, 104.152 in 148.50, 95.44, 259.38, 107.50; Roll ID 18.00, 138.737 in 18.00, 130.03, 128.88, 142.08 | 2.2 |
| Fit limit | 110.88 pt for every field; block, never shrink: "Too long to fit on the label. Shorten by about N characters." | 2.2, 5.3 |
| S/N formats | Ink IS-NNNN, PEEK PM-NNNN (number increments); Carbon Fiber **FR-NNNN-1600**: the operator types only NNNN, "FR-" and "-1600" are fixed and shown beside the box. Past 9999: 5 digits plus a warning; past 99999: refused | 5.2, 10 |
| Date | Picked from a calendar, default today, printed M/D/YYYY with no leading zeros (Ink, PEEK only) | 5.2, 6.6 |
| Limits | **1–10 S/Ns; 1–6 labels per S/N** (section 18); Batch required, exactly three pairs of letters/digits in capitals (A4-07-01); one Roll ID per S/N, each required, at most 40 characters, every character must exist in the font, and it must fit; dpi 100–600 (default 300); offsets −100 to +100 dots | 5.2, 7.3, 18 |
| Page order | Grouped by S/N: S1 x copies, S2 x copies, ... in PDFs; in ZPL one format per S/N with `^PQ` copies | 5.5, 7.2 |
| Pre-printed (on the roll, never printed) | Yellow title rule, IO logo, two GHS diamonds | 2.5 |
| Black box (PEEK, Carbon Fiber print layer) | 14.700, 336.100, 83.400, 371.800 pt; at least 1.40 mm (16.6 dots at 300 dpi) past the red art on every side | 2.6 |
| QR | **One per S/N, compact JSON of the label's main information** keyed by the label's headings (Carbon Fiber: Product Name, S/N, Batch, Roll ID, Grammage, Dimensions, Type; Ink/PEEK: Product Name, S/N, Manufacture Date, Product ID, Ink Volume / Net. Weight), error correction M, on whole dots in `QR_AREA` (the template QR's box + 2 mm top and bottom + 4 mm left, right edge unchanged: 212.590, 326.441, 267.866, 381.734 pt), flush right and centred vertically, at least 0.25 mm per module. At 300 dpi: Carbon Fiber (53–57 modules) and PEEK (49) 4 dots (0.34 mm), Ink (45) 5 dots (0.42 mm); at 203 dpi 2–3 dots. `DYNAMIC_QR = False` brings back the template's 29 x 29 website QR in its own box (6 dots/module at 300 dpi) | 2.7, 5.4, 16, 17 |
| Print conversion | `labelgen.print_bitmap()`: anti-aliasing off, then black where luminance < 128 (every template near-black prints solid; the monochrome logo bitmap keeps its weight); the only renderer for preview, ZPL and driver printing | 5.5, 11.3 |
| ZPL | `^XA^PW1200^LL1800^FO0,0^GFA,…:Z64:…:CRC^FS^PQn^XZ` per S/N, one RAW job; Z64 = zlib + base64 + CRC-16/XMODEM; uncompressed hex selectable; no configuration commands | 7.2 |
| Offset / orientation | Bitmap shifted inside the label canvas; +X right, +Y down as read; optional Turn print 180° | 7.3 |
| Settings | `%APPDATA%\IO Label Maker\settings.json`: appearance, template, label_type, **fields** (last entries per label type, never the date), output_dir, printer_dpi, printer_name, print_mode, offset_x, offset_y, rotate_180, zpl_compression | 6.6, 7.4, 11, 12 |
| Runtime dependencies (`requirements.txt`) | Python 3.11.9; pymupdf 2.1, numpy 2.4.6, pillow 13.0.0, qrcode 8.2, tkcalendar 1.6.1, babel 2.18.0, pywin32 312 | 9.4 |
| Development dependencies (`requirements-dev.txt`) | + pytest 9.2.0, opencv-python-headless 5.1.0.95, fonttools 4.68.0, pyinstaller 6.22.3, pyinstaller-hooks-contrib 2026.10 | 9.4 |
| Print templates | **Color** (default): `assets\Thermal Labels.pdf`, pre-printed color roll, the Zebra prints the PRINT LAYER page. **Monochrome**: `assets\monochrome-labels.pdf` (pages CF 0, Ink 1, PEEK 2), plain white labels, the Zebra prints the whole page. Chosen with the PRINT TEMPLATE buttons, remembered | 11 |
| Tests | 170 (104 engine, 31 window, 35 printing), all pass: `.venv\Scripts\python -m pytest -q` | 5, 6, 7, 10, 11, 12, 13, 16, 17, 18 |
| The .exe | `dist\IO Label Maker.exe`, **47.2 MB** (with the monochrome templates, sections 11 and 13), built by `build.bat` from `label_maker.spec`; icon `assets\io-label-maker.ico` | 9 |


---

## 1. Project setup (Prompt 1, step 1)

| Item | Decision |
| --- | --- |
| Python | 3.11.9, project venv at `.venv\` (created in Prompt 1; `build.bat` recreates it). Pinned versions: `requirements.txt` (runtime) and `requirements-dev.txt` (tests and build); list in sections 0 and 9.4 |
| Source folder | `context\` is read-only. Files were copied out of it; nothing in it was modified, moved or deleted, and the .indd was never opened |
| v1 Flask app | Not touched |
| `EXECUTIVE_AGENT_HANDOFF.md`, `exec\` | Read only, never edited |

### Copied files

| Destination | Source |
| --- | --- |
| `assets\Thermal Labels.pdf` | `context\Thermal Labels.pdf` |
| `fonts\Montserrat-Regular.ttf`, `-Medium.ttf`, `-Bold.ttf`, `Montserrat-OFL.txt`, `font-manifest.json` | `context\IO-Open-Fonts_2026-11-03\IO-Open-Fonts\` |
| `docs\standards\identity-master.md`, `software-design-standards.md`, `typography.md` | `...\standards\` of the IO standards package |
| `docs\standards\TK_INTERFACE_RULES.md`, `branding.py` | `...\references\supporting\` (branding.py is reference only, not executed) |
| `docs\standards\AI-START-GUIDE.txt` | package root |
| `assets\io-circle-mark_from-standards-html.svg` | Extracted (base64 data URI) from the `<img alt="IO circle mark">` in the standards HTML files; superseded by Adam's logo, kept for reference (section 2.8) |
| `assets\io-logo-dark-text.png` | Supplied by Adam in chat, 18 Nov 2026 (section 2.8) |
| `assets\io-circle-mark-600.png` | Crop of `io-logo-dark-text.png`, px (107, 245)–(707, 845) |
| `assets\io-logo-light-text.png` | Supplied by Adam in chat, 18 Nov 2026 (section 2.8) |
| `assets\io-circle-mark-light-600.png` | Crop of `io-logo-light-text.png`, px (104, 240)–(704, 840) |
| `assets\kerning_kit_regular.json` | Generated from `fonts\Montserrat-Regular.ttf` by `tools\build_spacing_and_qr.py` (section 2.3) |
| `assets\qr_modules_29x29.txt` | Generated from the template by `tools\build_spacing_and_qr.py` (section 2.7) |

### Template PDF fingerprint (`assets\Thermal Labels.pdf`, identical to the `context\` copy)

Current version, re-exported by Adam with metric kerning, copied 18 Nov 2026:

| Field | Value |
| --- | --- |
| Size | 161,463 bytes |
| Modified | 2026-11-18 10:28:48 (-06:00) |
| SHA-256 | `3830673cd49e634383b2cff8782248108734e5db1b8d5b65bd4900314282ccd3` |
| Producer | Adobe InDesign 21.5 (Windows) / Adobe PDF Library 18.0, created 2026-11-18 10:28:48 -06:00 |

Superseded version (optical kerning, enlarged black box): 166,278 bytes, 2026-11-17 15:42:33, SHA-256 `2fe6db670b58a468c6469e437aeb61c82fe2ef0d8bc50c75988a3a846fea93a3`. Comparing the two inspection reports, the only differences are the field spacing (section 2.3) and the address block's left edges (right-aligned text, now kerned differently). Pages, pairing, colors, pre-printed elements, black box, QR and logo are unchanged.

If the template is re-exported, copy it to `assets\`, rerun `tools\inspect_template.py` and `tools\build_spacing_and_qr.py`, and update section 2.

Font hashes (SHA-256): Regular `c3fb0280…d976f`, Medium `264819b0…802e`, Bold `98b14868…a187`.

---

## 2. Template measurements (Prompt 1, step 2)

All numbers come from `tools\inspect_template.py` (output in `docs\inspection\report.json`, renders in `docs\inspection\renders\`) and `tools\build_spacing_and_qr.py` (spacing table and QR grid).

### 2.1 Pages and pairs

6 pages, all 288 x 432 pt portrait, rotation 0, MediaBox = CropBox = TrimBox = BleedBox.

| Page index | Label | Version |
| --- | --- | --- |
| 0 | Carbon Fiber | COLOR |
| 1 | Carbon Fiber | PRINT LAYER |
| 2 | Ink | COLOR |
| 3 | Ink | PRINT LAYER |
| 4 | PEEK | COLOR |
| 5 | PEEK | PRINT LAYER |

Identification: label from the 24 pt title text ("CBAM Carbon Fiber", "CBAM INK", "CBAM PEEK"); COLOR = page has the images and the yellow rule. Matches the pre-check order.

**Pair alignment:** every element present on both pages of a pair (text spans, vector paths, black box, QR) has identical coordinates to 0.001 pt. Common elements: CF 285, Ink 280, PEEK 278. **No offsets.**

### 2.2 Variable fields

All seven are 9 pt, color #231f20 (PDF CMYK 0/0/0/100, i.e. K only), left-aligned, and identical on COLOR and PRINT pages. `bbox` is PyMuPDF's span box (ascender to descender). The InDesign text frame comes from the PDF's InDesign PieceInfo (page-centred coordinates + 144/216).

| Label | Field | Placeholder | Origin x, baseline y | Span bbox | InDesign frame | Usable width |
| --- | --- | --- | --- | --- | --- | --- |
| Ink | S/N | IS-4095 | 148.50, 104.152 | 148.50, 95.242, 182.907, 108.229 | 148.50, 95.44, 259.38, 107.50 | 110.88 |
| Ink | Manufacture Date | 6/18/2026 | 148.50, 138.737 | 148.50, 129.827, 190.988, 142.814 | 148.50, 130.03, 259.38, 142.08 | 110.88 |
| PEEK | S/N | PM-5087 | 148.50, 104.152 | 148.50, 95.242, 189.000, 108.229 | 148.50, 95.44, 259.38, 107.50 | 110.88 |
| PEEK | Manufacture Date | 6/18/2026 | 148.50, 138.737 | 148.50, 129.827, 190.988, 142.814 | 148.50, 130.03, 259.38, 142.08 | 110.88 |
| Carbon Fiber | S/N | FR-5001-1600 | 18.00, 104.152 | 18.00, 95.242, 77.832, 108.229 | 18.00, 95.44, 128.88, 107.50 | 110.88 |
| Carbon Fiber | Roll ID | Engineering | 18.00, 138.737 | 18.00, 129.827, 73.853, 142.814 | 18.00, 130.03, 128.88, 142.08 | 110.88 |
| Carbon Fiber | Batch | A4-07-01 | 148.50, 104.152 | 148.50, 95.242, 187.821, 108.229 | 148.50, 95.44, 259.38, 107.50 | 110.88 |

Note: the Manufacture Date placeholder is 6/18/2026, i.e. M/D/YYYY.

**Usable width.** Measured from the field's x origin:

| Column | To InDesign frame edge | To end of the rule above | To next column / page margin |
| --- | --- | --- | --- |
| Left (x 18.00) | 110.88 pt (to x 128.88) | 112.93 pt (rule ends x 130.93) | 130.50 pt (right column starts x 148.5) |
| Right (x 148.50) | 110.88 pt (to x 259.38) | 112.58 pt (rule ends x 261.08) | 121.50 pt (right margin x 270.0, end of the yellow rule) |

**Fit limit:** the InDesign frame width, **110.88 pt**, the same for every field. It is the designer's own boundary and stays inside the heading rule. Wider text would collide with the next column (Roll ID into the Grammage column) or run off the label (Batch). There is no room for a second line: the next heading starts about 4 pt below each value's descenders.

**Edge case: Batch and Roll ID length.** The brief allows up to 40 characters, but at 9 pt Montserrat Regular about 20 typical characters fit in 110.88 pt. Measured with kit Regular + kit kerning:
- "Engineering" (11 chars) 55.9 pt
- "A4-07-01-REWORK-2026-11" (23) 120.0 pt
- "Engineering Prototype Run" (25) 123.7 pt
- "Engineering trial roll for customer XYZ" (39) 171.6 pt
- "ENGINEERING TRIAL ROLL FOR CUSTOMER XYZ1" (40) 221.6 pt

What fits depends on the letters: about 20 lowercase letters, 17 capitals, or 11 W/m.

**Decision (Adam, 18 Nov 2026): block only, never shrink.** Rule:
- Every variable field always prints at 9 pt, exactly as in the template.
- As the user types, the app measures the value's printed width with the same layout the engine draws (kit Regular 9 pt + kit kerning, section 2.3). If it is wider than 110.88 pt, the field shows an error in text under it, for example "Too long to fit on the label. Shorten by about N characters." N is the excess width divided by the value's average character width, rounded up. Generate stays disabled until it fits.
- The 40-character cap stays as an outer limit on the input, but the width check is the real test.
- S/N and dates never reach the limit (the widest realistic S/N, "FR-10000-1600", is about 66 pt), but the same check applies to every field as a safeguard.

5-digit S/Ns (past 9999) fit easily: "IS-10000" is about 40 pt, "FR-10000-1600" about 66 pt.

### 2.3 Font and weight match

The PDF embeds two subset TrueType fonts, both named "Montserrat-Thin", usWeightClass 100, "Version 9.000". These are static instances that InDesign cut from the Montserrat variable font. The name is the variable font's default instance name and does not describe the outlines.

Comparing glyph advance widths (94 glyphs) and stem widths against the kit:

| PDF font (xref) | Matches kit | Mean / max advance difference (units/1000 em) | Stem of "I" |
| --- | --- | --- | --- |
| 416 | **Regular** | 0.14 / 10 | 74 = Regular 74 (Medium 100, Bold 162) |
| 425 | **Medium** | 0.12 / 10 | 100 = Medium 100 |

The kit is Montserrat 8.000 and the embedded font is 9.000, so a few glyphs differ by up to 10 units. All glyphs used in the fields match exactly.

**All seven variable fields use xref 416, which is Montserrat Regular.** (The 24 pt titles use Medium. Headings such as "Batch Information" and "S/N" use Regular. Static text is drawn from the PDF, so the engine does not need to re-set it.)

Width check per field (current PDF). "Same spacing" lays out the placeholder with the PDF's own spacing (tracking + TJ), using each kit weight's advances. The last column is kit Regular with no kerning at all.

| Field | Placeholder width (pt) | Regular (same spacing) | Medium | Bold | Regular, no kerning |
| --- | --- | --- | --- | --- | --- |
| Ink S/N | 34.407 | **+0.000** | +0.396 | +1.395 | 34.173 (−0.234) |
| Ink Date | 42.488 | **+0.000** | +0.738 | +2.556 | 42.165 (−0.323) |
| PEEK S/N | 40.500 | **+0.000** | +0.297 | +1.053 | 40.590 (+0.090) |
| PEEK Date | 42.488 | **+0.000** | +0.738 | +2.556 | 42.165 (−0.323) |
| CF S/N | 59.832 | **+0.000** | +0.558 | +1.917 | 59.985 (+0.153) |
| CF Batch | 39.321 | **+0.000** | +0.477 | +1.629 | 40.248 (+0.927) |
| CF Roll ID | 55.853 | **+0.000** | +0.639 | +2.025 | 55.926 (+0.073) |

Stroke weight, measured as ink coverage at 1200 dpi relative to the placeholder, same layout and gray: Regular 0.98 to 1.01, Medium 1.29 to 1.32, Bold 1.96 to 2.02. See `docs\inspection\font_weight_comparison_1200dpi.png`; Regular is visually identical.

**Decision:** the engine sets every variable field in **fonts\Montserrat-Regular.ttf, 9 pt**. The weight mismatch is 0.000 pt. This corrects the pre-check's "between Regular and Medium" finding: that estimate compared against unkerned widths.

**Character spacing: metric kerning.** History: the first export used InDesign *optical* kerning, which is set per letter pair by InDesign's own algorithm and cannot be reproduced outside InDesign for pairs it never set. On 18 Nov 2026 Adam re-exported the template with **metric kerning**.

How spacing appears in the PDF: each run has a tracking value (Tc) plus a TJ number between some glyphs. Total spacing between two glyphs = Tc × 1000 − TJ, in 1/1000 em. (The PDF library sometimes moves a common value into Tc: "A4-07-01" has Tc 0.008 and every TJ is 8 lower, so the totals are unchanged.)

Check of the current PDF against the kit (`tools\build_spacing_and_qr.py`):
- **All seven variable fields:** every letter pair's total spacing equals the GPOS `kern` value of `fonts\Montserrat-Regular.ttf` (difference < 0.2/1000 em, i.e. rounding), with no tracking. Widths: IS-4095 34.407, 6/18/2026 42.488, PM-5087 40.500, FR-5001-1600 59.832, A4-07-01 39.321, Engineering 55.853 pt, all identical to kit Regular + kit kerning.
- **All Regular text (3,244 pairs):** 3,168 match. 76 occurrences of 10 letter pairs differ, because the PDF used Montserrat 9.000 and the kit is 8.000 (different kerning tables). As PDF / kit: KG −39/−25, ay −19/−10, ey −6/−10, it −9/0, ly −4/0, ra −41/−47, sy 0/−10, ta −20/0, va −20/−16, wa −20/−16. None involve digits, "/" or "-", so S/N and dates are exact. In free-text Batch or Roll ID those pairs can differ by up to 20/1000 em (0.18 pt, about half a printer dot) each.

**Decision (Adam, 18 Nov 2026): follow the PDF as closely as possible; template now uses metric kerning.** Engine rule:
1. Font: `fonts\Montserrat-Regular.ttf`, 9 pt, tracking 0.
2. Between each pair of characters, add the kit's metric kerning. The values are exported to `assets\kerning_kit_regular.json` → `pairs` (2,502 non-zero pairs over printable ASCII + space, font units; add value × 9/1000 pt). Pairs not in the table get 0. This is the font's own GPOS `kern` feature (lookup 0, pair adjustment), read with fontTools. Pillow here has no Raqm, so the engine places glyphs itself rather than relying on Pillow to kern.
3. The fit check (section 2.2) uses this same layout.
4. The kit stays at Montserrat 8.000 (IO font kit); the 10 pair differences above are accepted.

The earlier optical-kerning table (`kerning_regular_9pt.json`) and the InDesign kerning sample (`docs\kerning-sample\`) were removed; they are no longer needed.

### 2.4 Colors on the PRINT LAYER pages

The file is CMYK. PyMuPDF's RGB values are its default CMYK→RGB conversion.

| CMYK in the PDF | RGB | Used for | Near-black (all ≤ 0x30)? |
| --- | --- | --- | --- |
| 0.729 0.669 0.664 0.822 (rich black) | #121312 | Title, headings, black box | Yes |
| 0 0 0 1 (K only) | #231f20 | Field values, body text, QR modules | Yes |
| 0.692 0.634 0.622 0.587 | #333232 | All rules (0.75 and 1.25 pt) and the 3-line address block | **No** (0x33) |

Non-near-black elements, identical across the three PRINT LAYER pages apart from rule positions:

- Address text, 6 pt #333232, right-aligned at x 269.96: "3455 Commercial Ave" (205.12, 394.23, 269.96, 402.89), "Northbrook, IL 60062" (206.34, 401.23, 269.96, 409.89), " (847) 400-9582" (223.30, 408.23, 269.96, 416.89)
- Rules, #333232 stroke:
  - Carbon Fiber: 1.25 pt at y 72.20 (x 18–187.5) and y 204.29 (x 18.32–187.5); 0.75 pt at y 92.78, 127.36, 161.95 (left x 18.35–130.93 and right x 148.5–261.08), y 241.84 and 302.44 (x 18–139.5)
  - Ink: 1.25 pt at y 72.20 and 170.29; 0.75 pt at y 92.78 and 127.36 (both columns), y 208.19 and 302.79 (x 18–100.5)
  - PEEK: 1.25 pt at y 72.20 and 170.29; 0.75 pt at y 92.78 and 127.36 (both columns), y 209.84 and 270.44 (x 18–139.5)

No images, gradients, shadings, patterns or transparency on any PRINT LAYER page. A non-antialiased raster at 203 dpi has exactly four colors: #ffffff, #131313, #231f20, #333333. **No surprises.**

**Decision (pre-approved by Adam):** #333232 rules and the address block are converted to solid black. The print path renders each page at the printer dpi (300) and thresholds to 1-bit, with every non-white pixel of the print layer becoming black, so all three blacks print as solid black.

### 2.5 Pre-printed elements (COLOR minus PRINT)

For all three labels, exactly these are on COLOR and not on PRINT LAYER, at identical positions:

| Element | Kind | Rect (pt) |
| --- | --- | --- |
| Yellow title rule | Vector stroke #ffc846, 4 pt | y 42.62, x 18.0–270.0 |
| IO logo (circle mark + wordmark) | Image 307 x 112 px, JPEG + soft mask | 17.394, 391.885, 91.069, 418.636 (visible 18.43, 392.91, 90.49, 417.63) |
| GHS diamond (exclamation) | Image 114 x 114 px, indexed PNG + soft mask | 19.000, 340.129, 46.342, 367.471 |
| GHS diamond (health hazard) | Image 114 x 114 px, indexed PNG + soft mask | 51.849, 340.129, 79.191, 367.471 |

Nothing is on PRINT LAYER that is not on COLOR. **Matches the expected set exactly.** The image xrefs are shared, so all three labels use the same art.

### 2.6 Black box over the GHS diamonds

| Label | On PRINT LAYER | Rect (pt) | Color |
| --- | --- | --- | --- |
| PEEK | Yes | 14.700, 336.100, 83.400, 371.800 | #121312 (rich black), opaque |
| Carbon Fiber | Yes | 14.700, 336.100, 83.400, 371.800 | #121312, opaque |
| Ink | No | – | – |

The box is also on the PEEK and Carbon Fiber COLOR pages, drawn over the diamonds, so the COLOR preview already shows the finished look. It matches the suggested enlarged box exactly.

Extent of the diamond art: Ink COLOR rendered at 600 dpi, every non-white pixel (any channel < 250) in the diamond area: **x 18.96–79.20, y 340.08–367.56 pt**. This includes anti-aliased pink edges, so it is conservative. Strictly red pixels (R ≥ 120, G and B < 110) give x 19.20–79.20, y 340.32–367.32.

Margin of the box beyond the art, conservative extent:

| Side | pt | mm | dots @ 300 | dots @ 203 | Under 1 mm? |
| --- | --- | --- | --- | --- | --- |
| Left | 4.26 | 1.50 | 17.8 | 12.0 | No |
| Top | 3.98 | 1.40 | 16.6 | 11.2 | No |
| Right | 4.20 | 1.48 | 17.5 | 11.8 | No |
| Bottom | 4.24 | 1.50 | 17.7 | 12.0 | No |

**All four sides pass (min 1.40 mm, target ≥ 1 mm).** The PEEK and CF composites show 0 red pixels around the diamonds. The InDesign fix worked. The app does not draw its own box.

### 2.7 QR code

- Stored as **vector**: 246 filled rectangles (`re` paths), K-only black #231f20, on all six pages at the same position (it is not pre-printed).
- BBox: **223.929, 332.110, 267.866, 376.065 pt** (43.94 x 43.96 pt, about 15.5 mm).
- Module pitch 1.5151 x 1.5157 pt, 29 x 29 modules (QR version 3), 434 dark. All three finder patterns and the timing row check out. The grid is saved as `assets\qr_modules_29x29.txt` (1 = dark, row by row).
- A module is 6.31 dots at 300 dpi (4.27 at 203), not a whole number of dots. Left alone, the rasterized modules alternate 6 and 7 dots (4 and 5 at 203).

**Decision (Adam, 18 Nov 2026): snap the QR to whole dots.** Engine rule:
- Draw the QR from `qr_modules_29x29.txt` on whole printer dots. **At 300 dpi (the printer): 6 dots per module, 174 x 174 dots = 41.760 pt** (5.0% smaller than the template's 43.94 pt; 7 dots would be 203 dots = 48.7 pt, larger than the template bbox). At 203 dpi: 4 dots per module, 116 dots = 41.143 pt. Placement for both is in section 5.4.
- Keep the template's centre (245.897, 354.087 pt = dot 693.29, 998.33). **Top-left at dot (635, 940)** = 225.222, 333.399 pt; bottom-right at dot (751, 1056) = 266.365, 374.541 pt. These are page dots before the user's X/Y registration offset, which moves the whole label equally.
- The template's own vector QR must not print. The engine removes its 246 rectangles (redaction over the bbox 223.929, 332.110, 267.866, 376.065 pt, section 5.4) on the print layer and the COLOR page, then draws the snapped grid. The snapped grid sits entirely inside that bbox, and nothing else is in it.
- Same position and content on all three labels.
- Static for now (dynamic QR hook built but off). The encoded content was not decoded in Prompt 1.
- 1200 dpi render: `docs\inspection\qr_1200dpi.png`.

### 2.8 IO logo for the app header and .ico

- The label PDF's logo is one RGB JPEG of 307 x 112 px (placed at 300 ppi) with a separate soft mask. Extracted with alpha to `docs\inspection\label_pdf_logo_307x112.png`.
- The circle mark within it is at px (4, 6)–(105, 107): **101 x 101 px** (`docs\inspection\label_pdf_circle_mark_crop.png`). That is **not enough for a 256 px .ico** (upscaling by 2.5x would blur it), and it is JPEG-compressed.
- **Decision (Adam, 18 Nov 2026): use Adam's supplied logo.** `assets\io-logo-dark-text.png`: 1920 x 1081 px RGBA PNG, transparent background, circle mark plus "Impossible Objects®" wordmark in dark gray (#333 range), for light backgrounds. SHA-256 `f922739e8297ff11c82091f348a367d7d093eabed80b31caa281c4b46ccf61e3`. Artwork bbox px (107, 245)–(1816, 844).
  - Circle mark: px (107, 245)–(707, 844), **600 x 599 px**. Saved square as `assets\io-circle-mark-600.png` (600 x 600, transparent). That is enough for a sharp 256 px .ico and for the app header. The .ico and header sizes get built from this file (Prompts 3 and 5).
  - The header uses the circle mark alone; "IMPOSSIBLE OBJECTS" is set in Montserrat Bold caps by the app, per the standards.
- **Light version (Adam, 18 Nov 2026), for dark backgrounds.** `assets\io-logo-light-text.png`: 1920 x 1081 px RGBA PNG, transparent background, light-gray wordmark, lighter gray arcs in the mark. SHA-256 `4fc85b8b6d6c62c22dd9cf30a742a5409b044608e31baf960b36b82038a8b534`. Artwork bbox px (104, 241)–(1816, 840).
  - Circle mark: px (104, 241)–(704, 840), 600 x 599 px. Saved square as `assets\io-circle-mark-light-600.png` (600 x 600, transparent).
- **Which file where:** Light appearance header → `io-circle-mark-600.png` (dark artwork). Dark appearance header → `io-circle-mark-light-600.png`. The header swaps the image when the appearance changes (System follows Windows). The .ico (`assets\io-label-maker.ico`) uses the full-colour mark (section 9.2).
- Earlier finding, now reference only: every standards HTML file embeds the same **vector SVG of the circle mark** (`<img alt="IO circle mark">`, viewBox 664.5 x 663.24, gray/white and yellow gradients, no lettering). Copied to `assets\io-circle-mark_from-standards-html.svg`, SHA-256 `39c9f0de…7d11e`. Being vector, it can produce a sharp 256 px icon and any header size.
  - Only one version is present (colored for a light background). No dark-background version was found.
  - PyMuPDF does not apply the SVG's CSS class styles (it renders solid black), so the .ico and header PNGs must be rasterized with a proper SVG renderer, or supplied as PNGs.
  - The identity master says to use the supplied light/dark artwork; whether this standards-package SVG counts as approved artwork is Adam's call.
- No other logo files in this folder. `branding.py` references `IO_Logo_2020_White-Text.png` and `io_logo_ico_slicer*.ico`, which are not in the package.

### 2.9 Renders

At 203 dpi (812 x 1218 px) in `docs\inspection\renders\`: `p0`–`p5` for each page, `preprinted_stock_from_Ink_COLOR_203dpi.png` (pixels where Ink COLOR ≠ Ink PRINT, i.e. the shared stock), and `composite_PEEK_…` / `composite_CarbonFiber_…` (PRINT LAYER multiplied over the stock).

---

## 3. Deviations from instructions

| Deviation | Reason |
| --- | --- |
| Created `.venv\` and `tools\` (not in the folder plan) | PyMuPDF was not installed; the inspection is a re-runnable script so measurements can be rebuilt |
| Created `docs\inspection\` | Holds the report, renders and comparison images |
| Copied a circle-mark SVG into `assets\` | Prompt asked to check for usable logo art; it was found embedded in the standards HTML. Superseded by Adam's PNG |
| QR printed 5.0% smaller than the template at 300 dpi (41.76 vs 43.94 pt; 6.4% at 203 dpi) | Adam chose whole-dot snapping; 6 dots/module (4 at 203) is the largest whole size that fits |
| 10 letter pairs kern slightly differently from the template (≤ 0.18 pt each) | Template font is Montserrat 9.000, the IO kit is 8.000; none of these pairs occur in S/N or dates (section 2.3) |
| Prompt 2 round-trip test: "pixel-identical, ≤ 1% may differ" is applied to the layout (drawn with the template's own font); the shipping kit font is held to ≤ 20% edge pixels and ±12% weight | The kit font has no TrueType hinting and the template's does; with anti-aliasing off MuPDF hints only the template text. Positions, size and spacing are exact (0 px). See 5.7 |
| Print-layer purity allows one extra colour, #080706 | The engine draws RGB 0,0,0; through the page's DeviceCMYK transparency group it renders as #080706 before thresholding. See 5.5 |
| QR rectangles are drawn 0.25 dot right/down of the whole-dot grid | Needed so MuPDF's no-antialias fill gives exactly n x n pixels per module. See 5.4 |
| Free-text characters are checked against the font's glyphs, plus a non-printable check | Tab, newline and other control characters have no visible glyph |
| Prompt 3: SAVE PDF, OPEN PDF, PRINT and PRINTER SETUP sit under the preview, not in the form | They act on the previewed labels, and the form column had no height left at 125 % on a 1366 x 768 screen. GENERATE stays the one Yellow button under the form (6.5) |
| Prompt 3: light appearance uses IO Black for focus and hover, not IO Yellow | Yellow on White is about 1.5:1, below the 3:1 a focus indicator needs (6.3) |
| Prompt 3: the engine warning strip spans the window under the header | TK rules 7 put news bars under the header; it no longer takes form height (6.5) |
| Prompt 3: form fields scroll when the window is short | Carbon Fiber with a warning and an error needs about 715 px at 125 %; the summary, GENERATE and status stay pinned (6.5) |
| Prompt 3: Enter on a focused button presses that button | Elsewhere Enter generates, as asked; pressing Enter on SAVE PDF should save, not regenerate (6.6) |
| Prompt 3: `pytest.ini` sets `--capture=sys` | Default fd capture breaks Tcl file reads when a second Tk window starts in one test run (6.1) |
| Prompt 4: ZPL includes `^FS` after the `^GF` field | ZPL ends a field with `^FS`; it is a field separator, not a configuration command (7.2) |
| Prompt 4: an Uncompressed (hex) ZPL graphics option besides Z64 | The Z64 CRC can only be confirmed on the real printer; a fallback that needs no CRC avoids a dead end at the first print (7.2) |
| Prompt 4: Turn print 180° option, done in the bitmap | In case the roll's art comes out upside down; avoids sending `^PO` (7.3) |
| Prompt 4: the status says "Sent", not "Printed" | Windows confirms only that the job reached the printer (7.6) |
| Prompt 5: the combobox arrow is a plain arrow element taken from Tk's "default" theme, inside the field | clam's own arrow is a bevelled button that took the focus colour; a plain element was the clean fix, still under the clam theme (8.1) |
| Prompt 5: `selftest.py` ships inside the .exe | The prompt asked to test the built .exe, not the script; the self-test runs only when `LABELMAKER_SELFTEST` is set, so a normal launch never imports it (9.5) |
| Prompt 5: the .exe leaves out pymupdf's layout models, MuPDF developer files and Pillow's AVIF codec, besides the excluded packages | They are copied by PyInstaller's hooks but never loaded; 94 MB → the size in 9.3 (9.3) |
| Prompt 5: `build.bat --skip-tests` option | The window tests need a desktop session; the option allows a build where none is available (9.4) |
| Section 11: the print bitmap threshold is luminance < 128, not "any non-white pixel" | The monochrome template's logo is an anti-aliased bitmap; "any non-white" made the thin wordmark bold. Vector print layers are unchanged (tested) (11.3) |
| Section 11: PDF WITH ARTWORK is disabled for the monochrome template | A monochrome label's print layer already is the whole label (11.4) |

## 4. Open items

- **When the Zebra arrives (Adam):** `docs\FIRST_PRINT_CHECKLIST.md`: install the ZDesigner driver, calibrate, alignment test and offsets, one label of each type, one full operator run. Open questions it answers: Z64 accepted or uncompressed needed; offset; Turn print 180°; black-box coverage; field-value stroke weight vs the template text (hinting, 5.7); 6 pt address; QR scan (7.10).
- **Printer PC font check (Adam):** `docs\PRINTER_PC_CHECK.md` (6.4, 9.5).
- Nothing else is open in the code. Accepted gaps: tkcalendar's small month/year arrows (Page Up / Page Down work); hover and pressed states are defined in `theme.py` but not captured in screenshots.

---

## 5. Label engine (Prompt 2)

### 5.1 Files

| File | Role |
| --- | --- |
| `label_config.py` | All per-type data: page indexes, fields (placeholder, origin, InDesign frame, 110.88 pt fit limit), S/N prefix and format, QR bbox/centre, limits. A new label type or re-exported template is a change here only |
| `labelgen.py` | Engine and CLI: parsing, layout, fit check, build, `print_bitmap`, `export_pdf`, QR hook |
| `tests/test_labelgen.py`, `tests/conftest.py` | 60 engine tests (part of the 114 in the full suite, all pass): `.venv\Scripts\python -m pytest -q` |
| `tools/render_samples.py` | Writes one sample job per type to `output\` and renders at the printer dpi (300) to `output\renders\` |
| `requirements.txt` | Runtime, pinned: pymupdf 2.1, numpy 2.4.6, pillow 13.0.0, qrcode 8.2 |
| `requirements-dev.txt` | Adds pytest 9.2.0, opencv-python-headless 5.1.0.95 (QR decoding in tests), fonttools 4.68.0 (tools) |
| `docs/inspection/roundtrip_300dpi.json`, `roundtrip_203dpi.json` | Round-trip pixel counts written by the test |

Python 3.11.9 in `.venv\`. Bundled files are found via `resource_path()` (works from source and from a PyInstaller one-file .exe through `sys._MEIPASS`).

### 5.2 Inputs and parsing

Label types (key / name / pages COLOR, PRINT): `ink` / Ink / 2, 3; `peek` / PEEK / 4, 5; `cf` / Carbon Fiber / 0, 1.

| Input | Rule |
| --- | --- |
| Ink / PEEK starting S/N | Spaces become dashes, case ignored. Accepts `4095`, `IS-4095`, `IS4095`, `is 4095`: optional letters, optional dash, 1 to 5 digits. Letters must equal the type's prefix (IS / PM), else "This S/N starts with PM, but Ink serials start with IS." Printed as PREFIX-NNNN (zero-padded to 4) |
| Carbon Fiber starting S/N | **Changed in section 10:** the operator types only the number (`5001`); the suffix is always `1600`. Also accepted: `FR-5001`, `FR-5001-1600`, `FR50011600`, `fr 5001 1600`; any other suffix is refused ("Carbon Fiber S/Ns always end in -1600. Type just the four digits, for example 5001."). Prefix, if typed, must be FR. Printed FR-NNNN-1600 |
| Increment | Ink/PEEK: the number. Carbon Fiber: the middle number only, suffix unchanged |
| Past 9999 | Printed with 5 digits (IS-10000, FR-10000-1600), never wraps. Warning in `job.warnings`: "S/N passes 9999: IS-10000 and later print with 5 digits." Past 99999 is an error |
| Number of S/Ns | Whole number 1–100 (`MAX_SERIALS`; **10 since section 18**); bool, float, string rejected |
| Labels per S/N | Whole number 1–10 (`MAX_LABELS_PER_SERIAL`; **6 since section 18**) |
| Manufacture date (Ink, PEEK) | A `datetime.date`; `None` means today. Printed `f"{d.month}/{d.day}/{d.year}"`, e.g. 1/5/2026, 11/18/2026 |
| Batch, Roll ID (Carbon Fiber) | *Changed in section 16: Batch is three pairs of letters/digits; Roll ID is one per S/N.* Required, stripped, at most 40 characters. Any character the font lacks (or a non-printable one) is rejected by name: "The label font can't print '✓'. Please remove or replace it." |
| dpi | Whole number 100–600, default 300 (`label_config.PRINTER_DPI`) |

Errors are `FieldError(ValueError)` with plain-language messages and a `.field` attribute (`serial`, `serial_count`, `labels_per_serial`, `date`, `batch`, `roll_id`) so the UI can show the message under the right field. `validate()` checks everything without rendering, for the UI.

### 5.3 Text layout and fit check

- `layout(text)`: kit `fonts\Montserrat-Regular.ttf` at 9 pt, tracking 0. Advance = font advance × 9; between each pair add `kerning_kit_regular.json` value × 9/1000 pt (missing pairs 0). Glyphs are placed one by one with a PyMuPDF `TextWriter` at the field's origin (left edge, baseline). Spaces advance but are not drawn.
- Reproduces every placeholder width to < 0.002 pt (test `test_layout_matches_template_widths`).
- `fit_check(type, field, text)` → `fits`, `width_pt`, `limit_pt` (110.88), `excess_pt`, `shorten_by` N = ceil(excess / (width / characters)), and `message` "Too long to fit on the label. Shorten by about N characters." Example: "Engineering trial roll for customer XYZ" (171.6 pt) → N = 14, and removing 14 characters does fit.
- `build()` runs the fit check on every field, using the widest S/N of the run for the S/N field, and raises `FieldError` with that message. Text is never shrunk.

### 5.4 Rendering

For each unique S/N, the template's PRINT LAYER page and COLOR page are copied into two job documents and filled the same way:

1. **Page group:** `insert_pdf` drops the template page's `/Group` (transparency, `/CS /DeviceCMYK`); the engine copies it back, also on export. Without it MuPDF converts the CMYK colours slightly differently (#131313 → #121211).
2. **Fields:** a redaction per field over its InDesign frame rect (2.2), applied with `images=PDF_REDACT_IMAGE_NONE, graphics=PDF_REDACT_LINE_ART_NONE`, no fill. Asserted: drawing count unchanged, the frame's text empty, every word outside the frames and QR unchanged.
3. **Template QR:** a redaction over the QR bbox + 0.5 pt with `graphics=PDF_REDACT_LINE_ART_REMOVE_IF_COVERED, text=PDF_REDACT_TEXT_NONE` removes the 246 module rectangles (asserted exactly 246) and nothing else.
4. **Values:** drawn with the layout above. Print layer: RGB 0,0,0. COLOR page: CMYK 0/0/0/1, the template's K-only colour.
5. **QR:** the 29 x 29 grid (or dynamic matrix, 5.6) drawn as merged filled rectangles in the same colours, on whole printer dots:

| dpi | Dots/module | Code size | Top-left dot | Position (pt) |
| --- | --- | --- | --- | --- |
| **300 (printer)** | **6** | **174 dots = 41.760 pt** | **(938, 1388)** | **225.120, 333.120 – 266.880, 374.880** |
| 203 | 4 | 116 dots = 41.143 pt | (635, 940) | 225.222, 333.399 – 266.365, 374.542 |

   Dots per module = the largest whole number that keeps the code inside the template bbox, centred on the template centre, top-left snapped to a whole dot (`qr_placement`). In the PDF every rectangle edge is moved +0.25 dot (`QR_EDGE_NUDGE_DOTS`): MuPDF's no-antialias fill sets a pixel when its centre is inside the path, and an edge exactly on a pixel boundary lost a whole pixel column after the 5-decimal pt rounding in the content stream. With the nudge every module is exactly n x n pixels at 203 and 300 dpi (tested).
6. Everything else (rules, black box, artwork, static text) is untouched (tested against the template).

`build()` returns a `LabelJob`: `label_type`, `dpi`, `items` (one `LabelItem` per S/N: `serial`, `copies`, `values`, `print_page`, `color_page`), `warnings`, `qr_dots_per_module`. Pages are not duplicated for copies.

### 5.5 Output

- `print_bitmap(page, dpi=300)` → PIL mode "1" image (1200 x 1800 at 300 dpi): render with anti-aliasing off (`fitz.TOOLS.set_aa_level(0)`, previous level restored in `finally`), then every non-white pixel becomes black (**since section 11.3: black where luminance < 128**, which gives the same result for all vector art). This is the only place the near-black template colours (#131313, #231f20, #333333) and the engine's black become solid black.
- Before thresholding, a built print-layer page contains only #ffffff, #131313, #231f20, #333333 (template, 2.4) and #080706 (engine black through the CMYK page group). Tested on all three types at 300 and 203 dpi.
- `preview_image(page, dpi)` → smooth RGB render for on-screen previews.
- `export_pdf(job, path, with_artwork=False)`: one page per physical label, grouped by S/N (S1 × copies, S2 × copies …). False = print layer, True = COLOR. Fonts subset, garbage-collected; about 30 KB (print) / 57 KB (COLOR) for 6 labels.
- `default_filename(job, with_artwork)`: `{Ink|PEEK|CarbonFiber}_{first}_to_{last}_x{copies}.pdf`, `_artwork` added for COLOR; a single S/N omits `_to_…`. Example `Ink_IS-4095_to_IS-4097_x2.pdf`.
- CLI: `python labelgen.py --type cf --start FR-5001-1600 --serials 3 --per 2 --batch A4-07-01 --roll Engineering [--date 2026-06-18] [--artwork] [--dpi 300] [--out path]`. Default path `output\<default filename>`. Exit code 2 with "Error (field): message" on bad input.

### 5.6 QR hook (off)

- *Superseded by section 16 (2 Dec 2026): `DYNAMIC_QR` is now True and every S/N gets a JSON QR.* As first built: `DYNAMIC_QR = False` and `qr_payload(type, fields)` returned `None`, so every label printed the template's QR (decodes to `https://impossible-objects.com/`).
- **To enable:** make `qr_payload` return the string to encode (it receives the field values including `serial`), and set `DYNAMIC_QR = True`. The payload is encoded with `qrcode` 8.2, error correction M, no quiet zone (the label's white space is the quiet zone), and drawn with the same whole-dot placement inside the template QR bbox on both pages. If the code would get fewer than 3 dots per module (`QR_MIN_DOTS_PER_MODULE`), build raises "The QR content is too long …". If `qr_payload` returns `None` while enabled, the static template QR is used.
- Tested with a per-S/N URL (decodes correctly on each label) and with a 600-character payload (rejected).

### 5.7 Placeholder round trip (`print_bitmap`, field frame + 1 pt)

Each label is built with its own placeholder values and compared with the untouched template.

**300 dpi (the printer):**

| Field | Template black px | Same layout, template's own font | Kit font: differing px | Kit font: black px change |
| --- | --- | --- | --- | --- |
| Ink S/N IS-4095 | 950 | 0 | 133 (14.0%) | −5.4% |
| Ink date 6/18/2026 | 1361 | 0 | 146 (10.7%) | −4.7% |
| PEEK S/N PM-5087 | 1207 | 0 | 155 (12.8%) | −6.5% |
| PEEK date 6/18/2026 | 1361 | 0 | 146 (10.7%) | −4.7% |
| CF S/N FR-5001-1600 | 1703 | 0 | 220 (12.9%) | −7.8% |
| CF Batch A4-07-01 | 939 | 0 | 127 (13.5%) | −5.2% |
| CF Roll ID Engineering | 1468 | 0 | 151 (10.3%) | −0.7% |

At 300 dpi the kit-font values are consistently 1–8% lighter than the template's hinted text (hinting fattens stems slightly to whole dots).

**203 dpi:**

| Field | Template black px | Same layout, template's own font | Kit font: differing px | Kit font: black px change |
| --- | --- | --- | --- | --- |
| Ink S/N IS-4095 | 425 | 0 | 47 (11.1%) | +1.6% |
| Ink date 6/18/2026 | 602 | 0 | 73 (12.1%) | +5.8% |
| PEEK S/N PM-5087 | 519 | 0 | 71 (13.7%) | −0.2% |
| PEEK date 6/18/2026 | 602 | 0 | 73 (12.1%) | +5.8% |
| CF S/N FR-5001-1600 | 760 | 0 | 107 (14.1%) | +2.2% |
| CF Batch A4-07-01 | 434 | 0 | 51 (11.8%) | +1.6% |
| CF Roll ID Engineering | 710 | 0 | 129 (18.2%) | −11.1% |

- **Position, size and spacing are exact:** drawn with the template's embedded Regular subset, the engine's output is pixel-identical (0 px) in every field.
- **The kit-font difference is hinting, not geometry.** Glyph outlines in the kit 8.000 and template 9.000 Regular are identical point for point. The template font carries TrueType hinting (fpgm, cvt, prep) and the kit font does not. With anti-aliasing off MuPDF grid-fits hinted glyphs, so stem edges land on different pixels. Differences are single edge pixels spread along strokes; side-by-side renders look the same.
- Autohinting the kit font with ttfautohint was tried and made it worse (84 px instead of 47 on IS-4095), so it is not used.
- The test runs at 300 and 203 dpi and asserts ≤ 1% for the layout (as the prompt asked) and, for the shipping kit font, ≤ 20% differing pixels and black-pixel count within ±12%.

### 5.8 Samples (checked)

`tools\render_samples.py` → `output\`:

| File | Content |
| --- | --- |
| `Ink_IS-4095_to_IS-4097_x2.pdf` (+ `_artwork`) | 6 pages: IS-4095 ×2, IS-4096 ×2, IS-4097 ×2, date 11/18/2026 |
| `PEEK_PM-9999_to_PM-10000_x1.pdf` (+ `_artwork`) | PM-9999, PM-10000 (5-digit warning), date 1/5/2026 |
| `CarbonFiber_FR-5001-1600_to_FR-5002-1600_x3.pdf` (+ `_artwork`) | FR-5001-1600 ×3, FR-5002-1600 ×3, Batch A4-07-01, Roll ID "Engineering Trial Roll 07" (109.84 of 110.88 pt) |

Checked on every page: correct values and order; no placeholder text; drawings = template rules (+ black box on PEEK/CF) + 1 QR path; COLOR pages keep their 3 images. Renders of each type's last page at 300 dpi (1200 x 1800) in `output\renders\` (print layer via `print_bitmap`, COLOR via `preview_image`): values sit on the template baselines and left edges, same size and weight; nothing clipped.

### 5.9 Printer resolution: 300 dpi (Adam, 18 Nov 2026)

- The printer is a Zebra ZD421t, part **ZD4A043-301E00EZ**. The ZD4A043 is the 300 dpi printhead variant (ZD4A042 is 203 dpi). This replaces the earlier "Print at 203 dpi" decision (handoff decision log, 17 Nov 2026).
- `label_config.PRINTER_DPI = 300` and `labelgen.DEFAULT_DPI` follow it: `build()`, `print_bitmap()`, `preview_image()`, the CLI and the sample script default to 300. A 4 x 6 label is 1200 x 1800 dots.
- The engine is resolution-independent apart from the QR snap (6 dots/module at 300, section 5.4) and the 1-bit render; 203 stays supported and tested in case a 203 dpi printer is used later (Printer setup in Prompt 3 can offer the choice).
- The saved PDFs are vector and do not depend on dpi, except the QR, which is snapped to the dpi the job was built for (`LabelJob.dpi`). A job built at 300 dpi must be printed at 300 dpi.
- Black box margin at 300 dpi: at least 16.6 dots per side (section 2.6). Thin elements at 300 dpi: 0.75 pt rules = 3.1 dots, 1.25 pt rules = 5.2 dots, 9 pt field stems (74/1000 em) about 2.8 dots.
- Tests: round trip, print-layer purity and template QR decoding run at 300 and 203; `test_default_dpi_is_printer_dpi` checks the 300 default, 6 dots/module and the 1200 x 1800 bitmap. 60 tests pass.

---

## 6. Desktop window (Prompt 3)

### 6.1 Files

| File | Role |
| --- | --- |
| `app.py` | The Tkinter window: startup, header, form, preview, settings, date picker, printer-setup stub. Run `.venv\Scripts\pythonw app.py` |
| `branding.py` | The only file with colour hex values. Palette, semantic roles for dark and light (`ROLES`), font roles, `px()` / `set_ui_scale()`, private font loader, logo paths. Adapted from `docs\standards\branding.py` |
| `theme.py` | Every ttk style, both appearances, under clam (`apply(root, mode)`), plus `calendar_options()` for tkcalendar. Written per TK_INTERFACE_RULES 5 (the reference dark_theme.py was not supplied) |
| `tests/test_app.py` | 13 window tests in Prompt 3, 21 after Prompt 4 (needs a desktop session). Full suite now 114, all pass |
| `pytest.ini` | `--capture=sys`: pytest's default fd-level capture made Tcl fail to read its own `init.tcl` when a second Tk window was created in one run ("couldn't read file ... No error") |
| `tools/capture_ui.py` | Screenshots in both appearances at UI scale 1.0 and 1.5, and the 125 % minimum-size check, into `docs\screenshots\` (throw-away settings folder) |
| `requirements.txt` | Adds `tkcalendar==1.6.1` and its dependency `babel==2.18.0` |

### 6.2 Startup (TK_INTERFACE_RULES 1)

`app.main()` → `prepare_process()`: `multiprocessing.freeze_support()`; Per-Monitor-v2 DPI awareness via `SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))` with argtypes set (fallback `SetProcessDpiAwareness(2)`); AppUserModelID `ImpossibleObjects.LabelMaker.2`; `branding.load_bundled_fonts()` (`AddFontResourceExW` with `FR_PRIVATE` for the three `fonts\Montserrat-*.ttf`, never a system install; returns 3). Then `App()`: root built withdrawn → settings → UI scale (`GetDpiForSystem()/96`, clamped 1.0–4.0; `LABELMAKER_UI_SCALE` overrides it for captures) and `tk scaling` from the same factor → theme → title and icon (`iconbitmap(default=` the app .ico, section 9.2; PNG mark as fallback) → size → widgets → shown with `deiconify` once built.

### 6.3 Appearance

- **System / Light / Dark** control at the header's right. System reads `HKCU\...\Themes\Personalize\AppsUseLightTheme` (0 = dark) and is re-checked every 3 s, so a Windows change follows live. An override is remembered.
- Dark title bar in the dark appearance (`DwmSetWindowAttribute`, attribute 20).
- Roles (`branding.ROLES`):

| Role | Dark | Light |
| --- | --- | --- |
| window / header | IO Black | Off-White |
| panel (preview, warning strip) | CF-Black | White |
| field | IO Black (recessed) | White |
| border (control boundary) | CF-Grey | CF-Grey (≥ 3:1 on White) |
| rule (decorative) | CF-Grey | Silver |
| text / muted | Off-White / Light Grey | IO Black / CF-Grey |
| focus ring, hover frame and text | IO Yellow | **IO Black** |
| CTA | IO Yellow, IO Black text; hover IO Yellow Hover | same |
| selection | IO Yellow, IO Black text | same |
| inline error | Magenta strip, white text (6.5:1) | same |
| warning strip | CF-Black with a 3 px IO Yellow accent | White with the accent |
| toggle on | Teal Quiet fill, Teal frame, Off-White text | same |
| busy bar, scrollbar under the pointer | Teal | Teal |

- **Deviation (light):** focus and hover use IO Black, not IO Yellow. IO Yellow on White is about 1.5:1, below the 3:1 a focus indicator needs (software-design-standards, accessibility). The Yellow CTA keeps its IO Black text (about 12:1).
- Header logo: `assets\io-circle-mark-600.png` (dark artwork) in light, `assets\io-circle-mark-light-600.png` in dark, swapped on every appearance change; 32 px at UI 1.0 (`px(32)`), LANCZOS.

### 6.4 Fonts

- All roles are Montserrat (`branding._FONT_BASE`, negative pixel sizes × UI scale). Captions, buttons and section titles Bold ALL CAPS (the caller writes the capitals); hints Montserrat Medium.
- `TkTextFont`, `TkDefaultFont`, `TkMenuFont` and `TkFixedFont` are set to Montserrat at the body size, and every Entry/Spinbox is created with `font=FONT_BODY`; the combobox list gets its font through the option database.
- **Verified at runtime** (`App.font_check`, test `test_fonts_are_montserrat`): `TkTextFont`, the S/N entry and the body/label roles resolve to family "Montserrat", label weight bold, hints "Montserrat Medium", at 100 % and 150 % in both appearances.
- **Caveat:** this development PC also has Montserrat 9.000 installed system-wide (HKLM Fonts), so the check cannot prove the private load alone makes it work. The loader reports 3 faces registered. Confirm on the printer PC that the fields still show Montserrat where it is not installed: `docs\PRINTER_PC_CHECK.md` (the built .exe passed the same check on this PC, 9.5).

### 6.5 Layout

At UI 1.0: first size 1180 x 720, minimum 960 x 540 (1200 x 675 at 125 %, which fits a 1366 x 768 screen), both clamped to the work area. Every size passes through `px()`.

- **Header (one row):** circle mark, IMPOSSIBLE OBJECTS (Montserrat Bold, 15 px), a 1 px vertical rule, "Label Maker" (regular, muted); APPEARANCE on the right (packed first). A 1 px rule under it.
- **Warning strip:** full width under the header, hidden until the engine reports a warning (TK rules 7: news bars sit under the header).
- **Form (400 px column):** LABEL TYPE; STARTING S/N with its line underneath; NUMBER OF S/Ns and LABELS PER S/N side by side; MANUFACTURE DATE (Ink, PEEK) or BATCH and ROLL ID (Carbon Fiber). The fields sit in a scroll area that shows an arrowless scrollbar only when they do not fit; the summary line, GENERATE and the status line are packed below it and never scroll away. Tabbing to a field scrolls it into view; the mouse wheel scrolls it.
- **Preview panel (the rest):** PREVIEW title and the SHOW PRINT LAYER ONLY toggle; the label; S/N, "S/N 2 of 3   2 copies   300 dpi"; < PREVIOUS S/N and NEXT S/N > (also Page Up / Page Down); then SAVE PDF, OPEN PDF, PRINT, and a second row with PDF WITH ARTWORK and PRINTER SETUP.
- **Deviation:** the prompt lists SAVE PDF, PRINT, OPEN PDF and PRINTER SETUP with the form. They sit under the preview instead, because they act on the labels shown there and the form column had no height left at 125 % on a 1366 x 768 screen. GENERATE stays the single Yellow button, under the form.

### 6.6 Behaviour

- **Live checks use the engine:** `labelgen.serial_range()` for the S/N line (range "IS-4095 to IS-4097", or its error), `clean_free_text()` and `fit_check()` on every keystroke in Batch and Roll ID, then the full `labelgen.validate()` (what `build()` runs). Each `FieldError.field` maps to the line under its field. A field's "empty" message appears only after the user has left it; until then GENERATE is just disabled.
- **Errors are words:** a Magenta strip with white text under the field (`FieldError.TLabel`), never colour alone. Empty message lines take no space.
- **S/N placeholder:** muted "e.g. IS-4095" / "e.g. PM-5087" / "e.g. 5001" (Carbon Fiber, with "FR-" and "-1600" fixed beside the box, section 10), changing with the type, cleared on focus.
- **Spinboxes:** validatecommand allows only digits within 1–100 (S/Ns) and 1–10 (labels per S/N) (*1–10 and 1–6 since section 18*), empty while typing; empty on focus-out reverts to 1.
- **Batch, Roll ID:** *(since section 16: Batch is three boxes, Roll ID one row per S/N)* 40-character cap enforced in the widget (validatecommand); too wide → "Too long to fit on the label. Shorten by about N characters."
- **Summary:** "3 S/Ns x 2 labels = 6 labels" (singular "1 S/N", "1 label").
- **Manufacture date:** read-only field showing M/D/YYYY, default today. Click it, PICK DATE, or Enter / Space on it opens a tkcalendar `Calendar` in a borderless popup under the field (above it if there is no room), styled from the roles, with a title, a ✕ close button and the hint "Arrows move, Enter picks, Esc cancels". Keys: arrows ±1 / ±7 days, Page Up / Page Down month, Home today, Enter or Space picks, Esc cancels, click picks. It grabs the keyboard, is destroyed on close and hands focus back to the date field. TODAY (quiet button) beside the field resets it.
- **Generate:** Enter anywhere in the form generates when valid (Enter on a focused button presses that button instead). `labelgen.build()` runs on a worker thread with `dpi = settings printer_dpi` (default `label_config.PRINTER_DPI` = 300); the window shows GENERATING..., a Teal busy bar and disables the form; the result comes back through a `queue.Queue` polled with `after`. Widgets are touched only on the Tk thread. A `threading.Lock` keeps PyMuPDF on one thread at a time (validation and preview renders skip and retry while a build holds it). 100 S/Ns build without freezing the window (test).
- **Stale labels:** changing any input, the type, the date or the printer dpi drops the generated job: SAVE PDF, OPEN PDF and PRINT disable, the status says "Inputs changed: press GENERATE to update the labels.", and the preview returns to the template.
- **Preview:** colour view = `labelgen.preview_image()` of the COLOR page at the size that fits; print-layer view = `labelgen.print_bitmap()` of the print page at the job's dpi (300: 1200 x 1800 dots, exactly what the Zebra gets), downscaled with LANCZOS for display. Before GENERATE it shows the chosen type's template ("Ink template / Press GENERATE to fill in your values / 300 dpi").
- **SAVE PDF:** a Save dialog in the remembered output folder with `labelgen.default_filename()`; writes the print layer, or the COLOR version when PDF WITH ARTWORK is on (the status says it is for viewing, not for the Zebra). **OPEN PDF** opens the saved file, or writes a copy to `%TEMP%\IO Label Maker\` and opens that.
- **PRINT (Prompt 3 stub; replaced, see 7.6):** status "Printing to the Zebra arrives in the next update. For now, use SAVE PDF." **PRINTER SETUP (Prompt 3 stub; replaced, see 7.5):** dialog with printer resolution 300 dpi (default) or 203 dpi, SAVE / CANCEL, ✕, Esc; saved to settings; focus returns to the button.
- **Settings:** `%APPDATA%\IO Label Maker\settings.json`: `appearance` (System), `label_type` (ink), `output_dir` (Documents), `printer_dpi` (300). Written atomically, best effort; unknown or bad values fall back to the defaults. `LABELMAKER_SETTINGS_DIR` overrides the folder (tests, captures).

### 6.7 Keyboard route

Tab order: LABEL TYPE → STARTING S/N → NUMBER OF S/Ns → LABELS PER S/N → date field → PICK DATE → TODAY (or BATCH → ROLL ID) → GENERATE → preview toggle and actions. Focus is visible on every control (Yellow ring in dark, IO Black in light; field borders take the focus colour). Enter generates; Page Up / Page Down step through S/Ns; Esc closes the date picker and dialogs.

### 6.8 Screenshots and checks (`docs\screenshots\`)

(Prompt 3 set; re-captured in Prompt 5 with the dialogs added, section 8.2.) 25 captures: `{dark,light}_{100,150}_{1_ink, 2_ink_calendar, 3_peek_rollover, 4_cf, 5_cf_print_layer, 6_cf_inline_error}.png`, `min_125_cf_error_rollover.png`, plus `{light,dark}_100_7_printer_setup.png`. The 150 % shots are the native scale of this PC (2560 x 1600 at 150 %); 100 % uses the scale override. `capture_report.json` records the font check and window sizes.

Check against software-design-standards 8, "Verification before release":

| Item | Result |
| --- | --- |
| Same task in both themes; hover, press, selection, focus, read-only, disabled, warning, error | Both appearances captured for every label type. Disabled (GENERATE, SAVE/OPEN/PRINT before a build), focus (Yellow / IO Black ring), read-only (date field), selection (calendar day, list), warning strip and error strip shown. Hover and pressed are mapped for every style in `theme.py` but are not visible in static captures |
| Installed/bundled font resolution and version, licence | Field values, captions and hints resolve to Montserrat (6.4). Bundled faces are the kit's 8.000 with `Montserrat-OFL.txt`. Caveat: Montserrat 9.000 is also installed on this PC |
| Scaling, clipping, minimum size, long labels, image legibility | 100 % and 150 % clean; at 125 % and the minimum size (1200 x 675) the fields scroll, the Roll ID error stays visible and GENERATE stays on screen (`capture_report.json`: `min_125`). Long values: 25-character Roll ID, 5-digit S/Ns, the rollover warning. Label preview legible at every size |
| Keyboard routes, focus visibility, modal return | Full Tab route; Enter generates; date picker fully keyboard-operable with focus returned to the field; Printer setup returns focus to its button (tests) |
| Semantic colours scoped and labelled | Yellow = the one CTA and focus; Magenta = errors, always with words; Teal Quiet = an "on" toggle; the warning strip says WARNING in words |
| Operator workflow with the software owner | Not done here: Adam to try the window (needs the Zebra for printing, Prompt 4) |

### 6.9 Known gaps (accepted for now)

- tkcalendar draws its month/year arrows small; Page Up / Page Down change the month from the keyboard.
- Hover and pressed states are defined but were not captured (static screenshots).
- (Resolved in Prompt 5: the app .ico, section 9.2; the combobox arrow bar and the date picker's left bar, section 8.1.)
- Montserrat is installed system-wide on this development PC (6.4).

---

## 7. Zebra printing (Prompt 4)

### 7.1 Files

| File | Change |
| --- | --- |
| `zebra.py` (new) | Offset/rotation of the 1-bit label, ZPL ^GF encoder (Z64 or hex), whole-job RAW send, printer list/default/driver info, Windows driver fallback, and a ZPL decoder for tests |
| `labelgen.py` | `LabelJob.kind` ("labels" / "alignment") and `LabelJob.params` (the build() arguments); `rebuild(job, dpi)`; `alignment_job(type, dpi)`; `ALIGN_*` constants |
| `app.py` | One worker-thread runner (`_run`) for GENERATE, SAVE PDF, OPEN PDF, the printer check and PRINT; PRINT with a confirm dialog; full PRINTER SETUP with the alignment test; ASCII-only spinbox check; new settings |
| `tests/test_zebra.py` (new, 33 tests), `tests/test_app.py` (+8, 21 in all) | Full suite: **114 tests, all pass** (`.venv\Scripts\python -m pytest -q`, about 47 s) |
| `output/sample.zpl` | Written by the tests: Carbon Fiber, 2 S/Ns x 2 copies, 300 dpi, Z64 (47 KB) |
| `docs/FIRST_PRINT_CHECKLIST.md` | Step-by-step for the first real print and the operator run |
| `requirements.txt` | Adds `pywin32==312` |

Nothing in development was sent to a real printer: no Zebra is installed on this PC; ZPL tests use a fake sender and the driver test prints to *Microsoft Print to PDF* with an output file.

### 7.2 ZPL

One label format per unique S/N, all formats in **one RAW print job** (`OpenPrinter` → `StartDocPrinter(level 1, (name, None, "RAW"))` → `StartPagePrinter` → `WritePrinter` → `EndPagePrinter` → `EndDocPrinter`; the document is named "IO Labels <first S/N>"):

```
^XA^PW1200^LL1800^FO0,0^GFA,270000,270000,150,:Z64:<base64>:<CRC>^FS^PQ2^XZ
```

- `^PW` / `^LL` = the bitmap's width and height in dots (300 dpi: 1200 x 1800; 203 dpi: 812 x 1218). `^FO0,0` places it at the label origin. `^PQ` = copies of that S/N. Formats follow S/N order, so the printer outputs S1 x copies, S2 x copies, ...
- **Bitmap:** `labelgen.print_bitmap(page, dpi)` (the only renderer), shifted by the offset (7.3), rows packed MSB-first with 1 = black, each row padded to whole bytes with white (`^GFA,total,total,bytes_per_row,data`; 300 dpi: 150 bytes per row, 270,000 bytes per label).
- **Compression: Z64** (default): data = `:Z64:` + base64(zlib level 9 of the packed bytes) + `:` + CRC, where CRC = CRC-16-CCITT (polynomial 0x1021, initial 0x0000, i.e. CRC-16/XMODEM, `binascii.crc_hqx(text, 0)`) of the base64 text as 4 upper-case hex digits. About 23 KB per S/N. **Uncompressed hex** (2 characters per byte, about 540 KB per S/N, no CRC) is selectable in PRINTER SETUP (*ZPL graphics*) in case the printer rejects Z64; ZPL's own ASCII run-length compression is not used.
- **Only these commands are ever sent:** `^XA ^PW ^LL ^FO ^GF ^FS ^PQ ^XZ` (tested on every generated job). Nothing that changes the printer's stored configuration: no `^JU`, darkness (`^MD`, `~SD`), speed (`^PR`), media type or tracking (`^MT`, `^MN`), sensors or calibration (`~JC`), `^LH` or `^PO`. Media setup and calibration stay on the printer.
- **Deviation:** `^FS` (field separator) closes the `^GF` field. The prompt's list did not include it, but ZPL requires a field to be ended; it is not a configuration command.
- **Verified by decoding:** `zebra.decode_zpl()` reads the app's own ZPL back (checks the Z64 CRC, inflates, unpacks) and the tests compare it with `print_bitmap` dot for dot at 300 and 203 dpi, Z64 and hex, offsets (0,0), (7,5), (-9,-4), (100,-100), (-100,100). **Not yet verified on a real Zebra:** that the ZD421t accepts this Z64 CRC (first-print checklist step 3 falls back to uncompressed).

### 7.3 Offset and orientation

- **Offset X and Y** in printer dots, whole numbers -100 to +100 (`zebra.OFFSET_LIMIT`), remembered. **+X moves the print right, +Y moves it down, as you read the label.** At 300 dpi 1 dot = 0.085 mm (12 dots ≈ 1 mm; ±100 dots = ±8.47 mm). PRINTER SETUP shows the mm beside each value.
- Applied by shifting the bitmap inside a label-size canvas (pad one side with white, crop the other), because `^LH` and `^FO` do not take negative values. The driver fallback uses the same shifted bitmap.
- **Turn print 180°** (option, default off): rotates the finished bitmap, after the offset, for a roll whose pre-printed art comes out upside down. Done in the bitmap rather than with `^PO`, so only the whitelisted commands are sent.

### 7.4 Settings added (`settings.json`)

`printer_name` ("" = pick automatically), `print_mode` ("" = automatic, "zpl", "driver"), `offset_x`, `offset_y` (0), `rotate_180` (false), `zpl_compression` ("z64" or "hex"). Bad values fall back to the defaults.

### 7.5 Printer setup

- **Printer:** read-only list of installed printers (`EnumPrinters`, local and connections). Default: the first whose name contains ZD421 or ZDesigner, then one containing Zebra, else the Windows default printer.
- **Print mode:** ZPL (default for a printer whose name or driver contains ZD421, ZDesigner or Zebra) or Windows driver (chosen automatically for other printers such as Microsoft Print to PDF; can be overridden).
- **Printer resolution:** 300 dpi (default, `label_config.PRINTER_DPI`) or 203 dpi; used in ZPL mode. Driver mode uses the driver's own resolution.
- Under the printer list: the driver's resolution and paper from `GetDeviceCaps` (LOGPIXELSX, PHYSICALWIDTH/HEIGHT), read on a worker thread. A Magenta warning when the driver reports a different dpi from the chosen one (ZPL) or the paper is not 4 x 6 in (driver).
- Offset X/Y spinboxes with the mm, Turn print 180°, ZPL graphics (Compressed Z64 / Uncompressed), **ALIGNMENT TEST**, SAVE, CANCEL, ✕, Esc. A dpi change makes generated labels stale (6.6).

### 7.6 PRINT

1. A worker reads the printer's driver info (`zebra.device_info`), so a slow network printer never freezes the window.
2. **Confirm dialog** (`ConfirmPrintDialog`), before anything is sent: printer, mode, resolution, offset (dots and mm, and "turned 180°"), number of physical labels ("6 labels: 3 S/Ns x 2 each"), S/N range. Warnings in a strip: driver dpi differs (ZPL); paper not 4 x 6 (driver); "the labels were generated at N dpi; they will be rebuilt at M dpi before printing". **Focus starts on CANCEL**; Enter presses the focused button, so Enter alone cancels; Esc and ✕ cancel. CANCEL → status "Printing cancelled. Nothing was sent to the printer." The dialog is non-blocking and answers once.
3. On PRINT, a worker thread (with the engine lock and the busy state): builds the alignment job or takes the current job, **rebuilds it if it was built at a different dpi** (`labelgen.rebuild`; the QR is snapped per dpi), renders with `print_bitmap`, encodes and sends (ZPL) or draws (driver). If the labels changed while the dialog was open, nothing is sent and the status says so.
4. Outcome in the status line: "Sent 6 labels to <printer> as ZPL (46 KB) at 300 dpi. The printer has the job; check the labels as they come out." A failure says "Printing failed: <reason>" in the error style; nothing is reported as sent after an error. "Sent" (not "printed") because Windows can only confirm the job was handed to the printer.
5. A rebuilt job replaces the window's job, so the preview shows what was printed.

### 7.7 Windows driver fallback

`zebra.print_driver`: a printer DC (`win32ui.CreatePrinterDC`); resolution from `GetDeviceCaps(LOGPIXELSX)` (the job is rebuilt at that dpi first); each label drawn 1:1 with `PIL.ImageWin.Dib` at its bitmap size (4 x 6 in at the device dpi), moved back by `PHYSICALOFFSETX/Y` so it starts at the paper corner; one page per physical label; no fit-to-page. Printers that write files (Microsoft Print to PDF) get an output file name so no Save dialog appears (tests only).

Tested against **Microsoft Print to PDF** (600 dpi, Letter 8.5 x 11 in, so the confirm dialog warns that the paper is not 4 x 6): 2 pages for 1 S/N x 2; the top-left 2400 x 3600 dots (4 x 6 in at actual size) agree with `print_bitmap` at 600 dpi and with the app's own exported PDF rendered at 600 dpi on more than 99.5 % of dots.

### 7.8 Alignment test

`labelgen.alignment_job(type, dpi)`: one label of the current type with its sample (placeholder) values, plus a **frame 1 mm inside the label edge** and **crosshairs (3 mm arms) at each variable field's origin** (left edge, baseline), all 0.5 pt (about 2 dots at 300 dpi), black on the print layer. Started from PRINTER SETUP → ALIGNMENT TEST (saves the setup first), through the same confirm dialog and worker as PRINT.

### 7.9 Small fixes from the Prompt 3 review

- Spinbox validation accepts ASCII digits only (`p.isascii() and p.isdigit()`): "²" and other Unicode digits are refused instead of raising inside the validatecommand.
- SAVE PDF and OPEN PDF export on the worker thread with the busy state (a 20 x 10 run, 200 pages, is tested). GENERATE, export, printer check and printing share one runner (`App._run`) and one result queue.

### 7.10 Not verified yet (needs the Zebra)

- The ZD421t accepting Z64 with this CRC; uncompressed hex is the fallback.
- The ZDesigner driver reporting 300 dpi and 4 x 6 in.
- The offset direction and size on the real roll, and whether the roll needs Turn print 180°.
- Print quality: black box coverage, field-value stroke weight vs the template text, the 6 pt address, the QR scanning.
- Screenshots of the new PRINTER SETUP and confirm dialogs: the PC's screen was locked when they were taken (captures came out black), so they are not in `docs\screenshots`. Their behaviour is covered by the tests.

All of these are steps in `docs\FIRST_PRINT_CHECKLIST.md`.

---

## 8. Cosmetic fixes (Prompt 5, asked by Adam)

### 8.1 Combobox arrow and date-picker border

- **Combobox (LABEL TYPE, APPEARANCE, the printer list):** clam draws the arrow as a separate bevelled button outside the field, and its light/dark colours followed the focus map, so a focused combobox showed a thick bar in the focus colour. `theme.py` now creates `Plain.Combobox.downarrow` from the "default" theme's arrow element and lays out `TCombobox` with the arrow **inside** `Combobox.field` (right side, vertically centred). The arrow has the field's fill, the text colour (disabled colour when disabled), no separator, and the focus ring is the field's border round the whole control. Both appearances.
- **Date picker:** tkcalendar 1.6.1 keeps a blank week-number corner cell in column 0 even with `showweeknumbers=False`; its width showed as a thick bar down the grid's left edge. `app.open_calendar()` removes that cell (`grid_remove`) and gives the grid frame a 1 px top/left padding, so the thin border (the frame colour between cells) runs on all four sides. Both appearances.
- Printer setup: the empty "driver mode" hint line no longer leaves a gap under the resolution choices; it appears only in driver mode.

### 8.2 Screenshots (`docs\screenshots\`, re-captured on the final code)

`{dark,light}_{100,150}_{1_ink, 2_ink_calendar, 3_peek_rollover, 4_cf, 5_cf_print_layer, 6_cf_inline_error, 7_printer_setup, 8_confirm_print}.png` and `min_125_cf_error_rollover.png` (33 images, all checked non-blank; `capture_report.json` has the font check and window sizes). `*_1_ink` shows the focused LABEL TYPE combobox; `*_2_ink_calendar` the open date picker; `7` and `8` the PRINTER SETUP and print confirm dialogs (missing in Prompt 4 because the screen was locked). The dialogs were captured with a fake "ZDesigner ZD421-300dpi ZPL" entry and PRINT cancelled; no printer was used. The .exe's own screenshots are in `docs\screenshots\exe\` (9.5).

---

## 9. The .exe (Prompt 5)

### 9.1 Files

| File | Role |
| --- | --- |
| `label_maker.spec` | PyInstaller spec: one file, windowed, name "IO Label Maker", icon, data files, hidden imports, excludes, data filtering |
| `build.bat` | Recreate `.venv` → install `requirements-dev.txt` → run the tests (`--skip-tests` to skip) → PyInstaller → `dist\IO Label Maker.exe` |
| `assets\io-label-maker.ico` | App icon, 16 to 256 px, built by `tools\make_icon.py` |
| `selftest.py` | End-to-end check of a built .exe; runs only when `LABELMAKER_SELFTEST` is set (9.5) |
| `README.md` | What the app does, running, rebuilding, settings, Zebra setup, updating a template, dynamic QR |
| `docs\PRINTER_PC_CHECK.md` | One-minute check on the printer PC that the window shows Montserrat (with a reference screenshot) |
| `docs\FIRST_PRINT_CHECKLIST.md` | Now for the .exe, with a step 0 for installing the ZDesigner driver when the printer arrives |

### 9.2 Icon

- **Treatment:** the **full-colour circle mark** (Adam's dark-artwork PNG: yellow and grey arcs with the grey dot) on a transparent background, trimmed to the artwork and squared with a 2 % margin. TK_INTERFACE_RULES 13 gives each IO app its own variant of the same mark (Slicer: filled black-and-white ring; Print Check: yellow outline); the Label Maker's variant is the full-colour mark, so all three tell apart on a taskbar (confirmed beside both other apps' pinned icons: `docs\screenshots\exe\exe_taskbar_icon.png`).
- Sizes 16, 20, 24, 32, 40, 48, 64, 128, 256 px (LANCZOS from 256), 60 KB. Used for the .exe (`icon=` in the spec) and every window and dialog (`iconbitmap(default=branding.APP_ICON)` in a `try`, falling back to the PNG mark).

### 9.3 What is bundled and what is left out

- **Data:** `assets\Thermal Labels.pdf`, `io-circle-mark-600.png`, `io-circle-mark-light-600.png`, `io-label-maker.ico`, `kerning_kit_regular.json`, `qr_modules_29x29.txt`; `fonts\Montserrat-Regular/Medium/Bold.ttf`, `Montserrat-OFL.txt` (licence), `font-manifest.json`. Found at run time through `resource_path()` / `sys._MEIPASS` (checked in the frozen .exe: every file resolves inside `_MEIPASS`).
- **Hidden imports:** tkcalendar, babel.numbers, babel.dates, win32print, win32ui, win32con, pywintypes, qrcode, qrcode.constants, PIL.ImageWin, selftest.
- **babel:** only `global.dat` and the `en`, `en_US` and `root` locales (tkcalendar uses en_US); the other ~800 locale files are dropped.
- **Excluded** (pulled in by pymupdf 2.1 or the dev tools, never imported by the app; checked by importing the app and listing `sys.modules`): pymupdf_layout, pymupdf4llm, onnxruntime, networkx, psutil, yaml, tabulate, cv2, fontTools, pytest, matplotlib, pandas, scipy, IPython, jinja2, sympy, Qt bindings.
- **Dropped data:** `pymupdf\layout\` (ONNX layout models, 51 MB), `pymupdf\mupdf-devel\` and `*.lib` (MuPDF C++ developer files), Pillow's optional AVIF codec (`_avif`, 8 MB).
- **Size:** 94.4 MB before trimming → **46.9 MB** (47.1 MB after section 11 added the monochrome PDF and the bug PNG). The rest is MuPDF itself (`mupdfcpp64.dll` 26 MB + `_mupdf.pyd` 13 MB, compressed in the .exe), NumPy with its OpenBLAS (21 MB), Python and Tcl/Tk.
- UPX off (UPX-packed executables are flagged by antivirus more often). No console window. One file: it unpacks to `%TEMP%\_MEI…` on each start.

### 9.4 Build

`build.bat` (verified end to end on 18 Nov 2026: fresh .venv, pinned installs, 114 tests passed in 51 s, .exe built):

1. `py -3.11` (or `python`) creates a fresh `.venv` (the old one is deleted).
2. `pip install -r requirements-dev.txt` installs the pinned versions (runtime: pymupdf 2.1, numpy 2.4.6, pillow 13.0.0, qrcode 8.2, tkcalendar 1.6.1, babel 2.18.0, pywin32 312; dev: pytest 9.2.0, opencv-python-headless 5.1.0.95, fonttools 4.68.0, pyinstaller 6.22.3, pyinstaller-hooks-contrib 2026.10). pip also installs pymupdf's own dependencies (pymupdf-layout, pymupdf4llm, onnxruntime, ...), which the spec leaves out of the .exe.
3. `pytest -q`: 114 tests (the window tests need a Windows desktop session).
4. `PyInstaller --noconfirm --clean label_maker.spec` → `dist\IO Label Maker.exe`.

### 9.5 Testing the built .exe

The .exe was copied to `%TEMP%\iolm-exe-test\app\` (outside the project) and started there with `LABELMAKER_SELFTEST` pointing at an output folder. `selftest.py`, inside the frozen app, drives the real window and writes `report_phase1.json` / `report_phase2.json`; the .exe's screenshots are copied to `docs\screenshots\exe\`. Results:

| Check | Result |
| --- | --- |
| Frozen, resources from `_MEIPASS` | Pass: template, logos, icon, kerning, QR grid, the three fonts |
| Montserrat in the UI fields | Pass: TkTextFont, the S/N entry and body text resolve to "Montserrat", captions bold, hints "Montserrat Medium". This PC also has Montserrat installed, so the printer PC check (`docs\PRINTER_PC_CHECK.md`) is still needed |
| Montserrat in the labels | Pass: every saved PDF embeds "Montserrat Regular" (the kit font) for the field values, plus the template's own Montserrat subsets |
| Ink, PEEK, Carbon Fiber end to end | Pass: generate (Ink IS-4095–4096 x 2; PEEK PM-9999–10000 with the 5-digit warning; Carbon Fiber FR-5001/5002-1600 x 3 with a 25-character Roll ID); SAVE PDF print layer (no images) and with artwork (3 images), right page counts and S/Ns |
| OPEN PDF | Pass: the Ink PDF opened in the PDF viewer; Peek and Carbon Fiber calls recorded |
| PRINT, driver fallback | Pass: Carbon Fiber printed to Microsoft Print to PDF (rebuilt at the driver's 600 dpi; 6 pages); the 4 x 6 in area agrees with the saved print-layer PDF on 99.69 % of dots; status "Sent 6 labels to Microsoft Print to PDF through the Windows driver at 600 dpi." |
| PRINT, ZPL mode | Pass: confirm dialog shows the fake ZD421, ZPL (Zebra), 300 dpi, offset, "4 labels: 2 S/Ns x 2 each", "IS-4095 to IS-4096"; focus on CANCEL; CANCEL sent nothing (the ZPL encoder is covered by the test suite) |
| Both appearances | Pass: screenshots of every type in dark and light |
| Settings across a restart | Pass: Dark, Carbon Fiber, offset 7 / −3 and 300 dpi came back after restarting the .exe |
| Icon | Pass: window and title bar (class icon), the .exe's own icon, and the taskbar (`exe_taskbar_icon.png`) |

The self-test ran twice: on the first build and on the final `build.bat` build (from a fresh `%TEMP%\iolm-exe-test2\` folder); both passed every check. After section 10 the .exe was rebuilt and the self-test passed again (from `%TEMP%\iolm-exe-test3\`), and its screenshots replaced these. In two of the three runs a "Font Capture: Windows - Application Error" window from another program on this PC (exception 0xc06d007e) appeared over the Carbon Fiber screenshots (`exe_cf_dark.png`, `exe_cf_light.png`); it is not from the Label Maker, but it showed up only while the self-test ran, so that program may be reacting to the app registering its private Montserrat fonts. The printer-PC reference picture is cropped from the part of the dark screenshot it does not cover.

### 9.6 Not verified yet

- On a PC without Montserrat installed: `docs\PRINTER_PC_CHECK.md`.
- Everything that needs the Zebra: `docs\FIRST_PRINT_CHECKLIST.md` (driver install, calibration, alignment and offsets, Z64 acceptance, print quality, one operator run).

---

## 10. Carbon Fiber S/N: type only the number (Adam, 18 Nov 2026)

**Decision (Adam):** for Carbon Fiber the only part of the S/N that changes is the four digits in FR-XXXX-1600; the operator should type only those digits.

- `label_config.py`: `LabelType.serial_suffix`; Carbon Fiber has `serial_suffix="1600"` (Ink and PEEK have none).
- `labelgen.parse_serial("cf", …)`: accepts `5001` (the normal entry), and also `FR-5001`, `FR-5001-1600`, `FR50011600`, `fr 5001 1600`; 1 to 5 digits, so the 9999 rollover still works (`9999` → FR-9999-1600, FR-10000-1600 with the 5-digit warning). A typed suffix other than 1600 is refused: "Carbon Fiber S/Ns always end in -1600. Type just the four digits, for example 5001." Anything else: "Type the four-digit number, for example 5001 (it prints as FR-5001-1600)." The printed S/N is always FR-NNNN-1600; the template placeholder FR-5001-1600 is unchanged.
- Window: for Carbon Fiber the STARTING S/N row shows **"FR-"** before the box and **"-1600"** after it (`Affix.TLabel`, text colour), the placeholder is "e.g. 5001", and the line under the box shows the full range ("FR-5001-1600 to FR-5002-1600"). Ink and PEEK are unchanged (no fixed parts shown; they still accept `4095` or `IS-4095`).
- Supersedes the Carbon Fiber row of section 5.2 ("suffix kept as typed").
- Tests: +6 engine (digits-only forms, fixed suffix, wrong suffix refused, build), +1 window (FR- / -1600 shown only for Carbon Fiber, hint, error). 121 tests pass. The capture tool and the .exe self-test now type "5001".

---

## 11. Monochrome print template (Adam, 19 Nov 2026)

**Decision (Adam):** add two buttons to the sidebar so the operator chooses between the **color** print template (pre-printed color roll; the Zebra prints the black layer) and a **full monochrome** template (plain white labels; the Zebra prints the whole label in black).

### 11.1 Source files (from Adam, in `assets\`)

| File | Size, date | SHA-256 | Use |
| --- | --- | --- | --- |
| `monochrome-labels.pdf` | 123,432 bytes, 2026-11-19 11:07 (InDesign 21.6 / Adobe PDF Library 18.0) | `15eaae59d609b8f05d156440544f5a889e5179ccfd690f7a355bfcb58eead057` | The monochrome templates |
| `HI RES Bold - io_logo_ico_slicer_black.png` | 1448 x 1448 RGBA, black outline on transparent | `a7ca9d55901d6195c38339a82b1e2bf5964bf4c9fefe80f2a7cf392f1a31642c` | Icon on the MONOCHROME button (11.4). Adam's message named "HI RES - io_logo_ico_slicer_black.png"; this "Bold" file is the black outline bug in the folder |
| `HI RES - io_logo - color match.png` | 1444 x 1444 RGBA, dark-grey outline | `73f0fd3c25c26fa020d967cc517704ffc8a246efd6bb1b617849d7041bcd4630` | Not used by the app (kept in the repository) |

The project now lives in the git repository `label-maker-v2\label-maker-v2\` (Adam moved it there on 19 Nov 2026; remote `github.com/aslafsky-io/label-maker-v2`).

### 11.2 Inspection of `monochrome-labels.pdf`

- 3 pages, 288 x 432 pt: **0 = Carbon Fiber, 1 = Ink, 2 = PEEK** (`LabelType.mono_page`). One version per type: the page is both preview and print.
- Compared with the colour templates: the yellow title rule is a black rule; the GHS diamonds and the black box are gone (nothing pre-printed to cover); the IO logo is the outline bug (100 x 100 px image) plus the wordmark (198 x 112 px image), both indexed RGB with a soft mask, dark grey. Everything else is the same.
- **Fields, InDesign frames and QR are identical** to the colour templates: every placeholder at the same origin and size (9 pt Montserrat Regular, #231f20), every field frame present, the QR the same 246 rectangles in the same bbox. So `label_config` needs only the page indexes; field origins, frames, fit limit and QR placement are shared.
- **Kerning:** this PDF was exported with **optical** kerning (placeholder widths 35.321 / 43.307 / 41.275 / 61.001 / 40.682 / 55.705 pt, the same as the first colour export, section 2.3), and the address block and Ink body text sit where the optical export had them. The engine still draws every value with kit Montserrat Regular and metric kerning, so values look the same on both templates; only the template's own static text has optical spacing. Re-exporting with metric kerning would make the two templates match exactly (not required).
- Print-layer colours with anti-aliasing off: #ffffff, #131313, #231f20, #333333 (vector), plus the logo images' greys (#363431 to #373633 and their soft-edge blends).

### 11.3 Engine

- `label_config.MONO_TEMPLATE_PDF = "assets/monochrome-labels.pdf"`, `TEMPLATE_VARIANTS = ("color", "mono")`, `LabelType.mono_page` (cf 0, ink 1, peek 2).
- `labelgen._template(variant)` opens either PDF; `labelgen.template_pages(type, variant)` → (document, print page, preview page): colour = PRINT LAYER and COLOR pages; mono = the one monochrome page for both.
- `build(..., template="color" | "mono")`; `LabelJob.template`; `params["template"]`, so `rebuild()` keeps it; `alignment_job(type, dpi, template)`. Field replacement, redaction checks, QR snapping and kerning are unchanged and run on the monochrome page the same way.
- `default_filename`: monochrome adds `_mono` (for example `Ink_IS-4095_to_IS-4096_x2_mono.pdf`); "with artwork" changes nothing for monochrome.
- CLI: `--template color|mono` (default color).
- **`print_bitmap` threshold (changes 5.5):** a pixel now prints black when its luminance is below **128** (`PRINT_THRESHOLD`), instead of "any non-white pixel". Vector art renders with anti-aliasing off and holds only white and the template near-blacks (#131313, #231f20, #333333, engine #080706), so the colour template's print layer is unchanged (tested: black = exactly the non-white pixels). The monochrome logo is an anti-aliased bitmap; with "any non-white" every soft edge printed black and the thin wordmark came out bold. The mid-grey threshold prints it at its drawn weight (the tiny ® mostly drops out at 300 dpi).

### 11.4 Window

- **PRINT TEMPLATE** at the top of the sidebar (above LABEL TYPE): two radio buttons side by side in the toggle look (`Segment.Toolbutton`: Teal Quiet fill and Teal frame when chosen), **COLOR** and **MONOCHROME**, each with a small logo icon (18 px at 100 %): the full-colour circle mark on COLOR, Adam's outline bug on MONOCHROME, recoloured from its alpha to the button's text colour (muted at rest, Off-White when chosen, disabled grey when disabled). A hint line underneath: "Pre-printed color roll: the Zebra prints only the black layer." / "Plain white labels: the Zebra prints the whole label in black."
- The choice is saved in settings (`template`, default `color`). Changing it makes generated labels stale (SAVE / OPEN / PRINT disable until GENERATE), and the resting preview shows that template ("Ink template (monochrome)").
- **PDF WITH ARTWORK** is disabled (and off) while MONOCHROME is chosen.
- The **print confirm dialog** starts with a Template row ("Color: pre-printed roll, black layer only" / "Monochrome: plain white labels, whole label printed"), so the stock in the printer can be checked before anything is sent. The alignment test uses the chosen template.

### 11.5 Tests and build

- +10 tests: monochrome build per type (images, values at the field origins, rules unchanged, QR decodes, black title rule, file name), alignment/rebuild keep the template, unknown template refused, the threshold keeps every colour-template black, CLI `--template mono`, ZPL round trip on a monochrome label at 300 and 203 dpi, and the window's template buttons (setting, stale labels, artwork toggle, confirm row, CANCEL sends nothing). **131 tests** pass (73 engine, 23 window, 35 printing).
- `label_maker.spec` bundles `monochrome-labels.pdf` and the bug PNG. The .exe self-test adds a monochrome Ink run (generate, save: 2 logo images per page, artwork toggle disabled). Screenshots: `docs\screenshots\*_9_cf_monochrome.png`, `*_10_cf_monochrome_print_layer.png`, `docs\screenshots\exe\exe_ink_mono_{dark,light}.png`.

---

## 12. Remembered field entries (Adam, 19 Nov 2026)

**Decision (Adam):** the first time the app opens on a new system the fields are blank. After that, closing and reopening keeps what was entered in every field, **for each label type**, except the manufacture date, which still defaults to today.

- **Stored in** `settings.json` under `fields`, one entry per label type: Ink and PEEK keep `start` (the starting S/N as typed), `count` (number of S/Ns) and `per` (labels per S/N); Carbon Fiber also keeps `batch` and `roll`. Values are kept exactly as typed (strings), including entries that are not valid yet. The date is never stored; the print template, appearance and printer settings were already remembered separately.
- **First run:** no `fields` entry, so STARTING S/N is empty (placeholder shown), Batch and Roll ID are empty, and NUMBER OF S/Ns and LABELS PER S/N start at 1 (the spinboxes' minimum; they cannot be empty). No "Enter …" errors are shown for fields that were only filled in by the app.
- **Per type:** switching LABEL TYPE saves the current type's entries and fills the form with the new type's last entries (blank if that type was never used). Before this change the S/N text stayed in the box when switching types, so an Ink S/N showed up under Carbon Fiber as an error.
- **When it is saved:** 0.6 s after typing stops, and again when the window closes (`App.destroy`). Writes are atomic (temporary file, then replace), as for all settings.
- **On launch:** the last label type is selected (as before) and its entries are filled in; the live checks run straight away, so a complete, valid set of entries shows its S/N range and GENERATE is enabled immediately.
- **Robustness:** unknown label types or field names, non-string values, over-long text and non-digit counts in the file are dropped when it is read (that field then starts blank or at 1). The 40-character cap and every check still apply to restored text.
- **Tests:** +3 window tests (first run blank, per-type memory and restart restore with the date at today, bad stored values dropped); the window-test fixture now uses a fresh settings folder per test. The .exe self-test's restart phase checks that Carbon Fiber's entries came back. 134 tests pass.

---

## 13. Monochrome logo resolution fix (Adam, 19 Nov 2026)

**Problem (Adam: "the monochrome logo looks off"):** on the monochrome templates the outline logo ("bug") looked cut off, its round sides flattened into straight edges.

**Cause:** InDesign's PDF export downsampled the placed bug to **100 x 100 px** (300 ppi at its 23.96 pt / 8.45 mm size). The artwork's outer ring fills its canvas edge to edge (in Adam's 1444 px PNG it touches all four sides within about 1 px), so at 100 px the rightmost, leftmost, top and bottom parts of the ring each fall into the outermost pixel row or column and turn into straight runs of pixels. The source PNGs are not clipped, and neither is the placement (the PDF's clip rectangle equals the image's rectangle). The embedded image matched `HI RES - io_logo - color match.png` scaled to 100 px (same shape, same dark grey), not the Bold black version.

**Fix:** `tools/fix_mono_logo.py` replaces that one image object (shared by all three pages) in `assets\monochrome-labels.pdf` with `HI RES - io_logo - color match.png` at its full **1444 x 1444 px**. The placement, clip and size in the page content are untouched, so the logo sits exactly where it was. It removes the helper image entry PyMuPDF's `replace_image` leaves in page 0's resources, and does nothing when run again. Result: smooth round ring on screen at any zoom, and at the Zebra's 300 dpi an even, round outline instead of flat sides.

- `assets\monochrome-labels.pdf` after the fix: 217,189 bytes, SHA-256 `362b5ff13c64d3fc86df2c036ab31655dc891f37e51da78fdf1df4e3f919cf50` (was 123,432 bytes, `15eaae59…`, section 11.1). The wordmark image (198 x 112 px) is unchanged.
- **If the monochrome PDF is re-exported from InDesign:** set the export's image compression to *Do Not Downsample* for colour/greyscale images, or run `toolsix_mono_logo.py` again afterwards. The new test `test_mono_logo_is_full_resolution` fails if a low-resolution logo comes back.
- 135 tests pass; the .exe was rebuilt with the fixed template.

---

## 14. Monochrome preview: print layer only (Adam, 19 Nov 2026)

**Decision (Adam):** for monochrome, the print layer is the only view ever needed, so the SHOW PRINT LAYER ONLY button is removed for monochrome previews.

- With MONOCHROME chosen (or a monochrome job generated) the preview always shows `labelgen.print_bitmap()` of the label: the exact 1-bit dots the Zebra prints, downscaled for display. The caption no longer adds "print layer" (it is the only view).
- SHOW PRINT LAYER ONLY is hidden (not just disabled) while MONOCHROME is chosen, and comes back with its previous on/off setting when COLOR is chosen. PDF WITH ARTWORK stays visible but disabled for monochrome (section 11.4).
- Test: `test_template_buttons` checks the button is hidden, the monochrome preview comes from `print_bitmap`, and the button returns for COLOR.

---

## 15. Small layout fixes (Adam, 19 Nov 2026)

- **PICK DATE matches the date box:** the date box and PICK DATE share the row in two equal columns with an 8 px gap column between them (so the gap doesn't come out of either), and the button uses `Inline.Secondary.TButton` (low vertical padding) stretched to the field's height. Measured: 144 x 30 and 145 x 30 px at 100 %, 214 x 43 and 215 x 43 px at 150 %. TODAY stays a quiet button at the end of the row.
- **Combobox right border:** after the arrow was moved inside the field (8.1), comboboxes showed no right border line while not focused (most visible on APPEARANCE). Cause: clam's `Combobox.field` element leaves out its right border because the stock arrow button normally draws it. `TCombobox` now uses clam's `Entry.field` as its frame (all four sides), with the plain arrow inside `Combobox.padding`. Checked: all four sides drawn at rest, focused and disabled, both appearances, for APPEARANCE and LABEL TYPE (the PRINTER SETUP printer list uses the same style).

---

## 16. Per-S/N JSON QR, Batch boxes, a Roll ID per S/N (Adam, 2 Dec 2026)

### 16.1 Decisions (Adam)

- **QR per S/N, holding the label's main information as JSON.** Carbon Fiber example given: Product Name (the label heading), S/N, Batch, Roll ID, Grammage, Dimensions, Type. "Any information below Details should not be on the QR code."
- **Ink and PEEK too** (asked; Adam chose "same idea"): Product Name, S/N, Manufacture Date, Product ID, Ink Volume (Ink) / Net. Weight (PEEK).
- **JSON keys are the label's own headings** (asked; Adam chose headings over snake_case): `"Roll ID"`, `"Net. Weight"`, and so on.
- **Carbon Fiber: one Roll ID box per S/N**, following NUMBER OF S/Ns.
- **Batch: three boxes of two characters**, "xx"-"xx"-"xx", always in capitals, the cursor moving to the next box after two characters.

### 16.2 QR content

- `label_config.LabelType.qr_info`: per type, in label reading order, `(JSON key, field key or None, fixed value)`. A field key takes that S/N's value; `None` takes the fixed text printed on the template:

| Type | QR content (in order) |
| --- | --- |
| Carbon Fiber | Product Name "CBAM Carbon Fiber", S/N, Batch, Roll ID, Grammage "17 g/m2", Dimensions "0.513 W x 1600 L (m)", Type "Non-Woven Veil" |
| Ink | Product Name "CBAM INK", S/N, Manufacture Date, Product ID "IO-001-039C", Ink Volume "8 L" |
| PEEK | Product Name "CBAM PEEK", S/N, Manufacture Date, Product ID "IO-017-0002B", Net. Weight "23 KG" |

- The fixed values are the template's text as extracted (Grammage is "17 g/m2": the template sets the 2 as a superscript, and its text is the plain digit). The product name is the heading exactly as printed, so Ink is "CBAM INK" in capitals. `test_qr_fixed_values_are_the_labels_own` checks every fixed value and heading is on both templates, above "Details".
- `labelgen.qr_data()` builds the dict, `qr_payload()` the text: `json.dumps(..., separators=(",", ":"), ensure_ascii=True)`, so compact and ASCII only (an accented Roll ID character becomes a `\u` escape that every scanner decodes the same way). Example: `{"Product Name":"CBAM Carbon Fiber","S/N":"FR-5001-1600","Batch":"A4-07-01","Roll ID":"Engineering","Grammage":"17 g/m2","Dimensions":"0.513 W x 1600 L (m)","Type":"Non-Woven Veil"}` (181 bytes).
- `DYNAMIC_QR = True`. Encoding unchanged from 5.6: `qrcode` 8.2, error correction M, drawn on whole printer dots inside the template QR's bbox (2.7), centred, with the 0.25-dot edge nudge.

### 16.3 Module size

- The JSON needs a bigger code than the template's 29 x 29: Carbon Fiber version 9–10 (53–57 modules), PEEK version 8 (49 modules), Ink version 7 (45 modules). The space is fixed (43.94 pt = 183 dots at 300 dpi), so modules shrink: **Carbon Fiber and PEEK 3 dots (0.254 mm) at 300 dpi**, Ink 4 dots (0.339 mm); 2 dots for all three at 203 dpi. The code is about 0.57 in (14.5 mm) square either way.
- **Minimum is now physical, 0.25 mm per module** (`QR_MIN_MODULE_MM`, replacing `QR_MIN_DOTS_PER_MODULE = 3`): 3 dots at 300 dpi, 2 dots at 203 dpi (0.250 mm). With a dots-only rule every Carbon Fiber label would have been refused at 203 dpi although its modules are the same physical size as at 300. Content needing smaller modules is refused with "The QR content is too long ...".
- Error correction L would give fewer modules (49 for Carbon Fiber) but at 183 dots that is still 3 dots/module, so M (more damage tolerance) costs nothing in size.
- **To verify on the real printer:** a 0.25 mm QR on a 300 dpi thermal head is normal, but it should be scanned on the phones / scanners actually used (`docs\FIRST_PRINT_CHECKLIST.md`). Tests check every printed module is exactly the encoded matrix (at 300 and 203 dpi) and that the printed code decodes to the expected JSON.

### 16.4 Batch

- Engine `labelgen.clean_batch()`: removes spaces and dashes, capitalises, requires exactly 6 letters or digits (A–Z, 0–9), returns "A4-07-01". "a4 07 01" and "A40701" are accepted; anything else: "Batch is 3 pairs of letters or digits, for example A4-07-01." (`cfg.BATCH_PARTS = 3`, `cfg.BATCH_PART_LEN = 2`.)
- Window: three boxes separated by "-" (`Affix.TLabel`), equal widths, centred text. Each box accepts at most two ASCII letters/digits (validatecommand) and shows them in capitals as typed. After the second character, with the cursor at the end, focus moves to the next box with its text selected (typing replaces it). Backspace in an empty box moves back to the previous box. Pasting "A4-07-01" (or "a40701") into any box fills the boxes from there.
- "Enter the Batch." / "Batch is 3 pairs ..." appears only once focus has left all three boxes (moving box to box mid-entry does not count as leaving).
- Remembered as "A4-07-01" in `fields.cf.batch`.

### 16.5 Roll ID per S/N

- Engine: `build()` / `validate()` take `roll_id` as a list with one Roll ID per S/N (exactly `serial_count` entries), or one string used for every S/N (CLI, alignment label, tests). Each is checked like before (required, at most 40 characters, font glyphs, 110.88 pt fit). `FieldError` has a new `.index` (the Roll ID row) and the window prefixes the message with the S/N: "Roll ID for FR-5002-1600: Too long to fit on the label. ..." `validate()` now returns one values dict per S/N (serial included).
- CLI: `--roll R-101 R-102 R-103` (one per S/N) or `--roll Engineering` (all).
- Window: under ROLL ID, one row per S/N: the S/N (FR-5001-1600, ...) then its box. Rows follow NUMBER OF S/Ns and the labels follow the starting S/N (#1, #2 ... while the S/N is not valid). Lowering the count hides rows without losing what was typed; raising it brings the text back. "Enter the Roll ID for FR-5004-1600." appears once a Roll ID box has lost focus. The fields area scrolls when needed (at most 10 rows since section 18).
- Remembered as a list in `fields.cf.rolls`. A settings file from before has a single `roll` string: it loads as the first row.

### 16.6 Tests

- +26 engine (JSON QR per S/N on both templates with key order, fixed values match the templates above Details, module-exact snapping per type at 300 and 203 dpi, physical minimum, too-long refused, static switch, Batch forms and refusals, Roll ID per S/N, row index on errors, CLI with several Roll IDs); window +4 (Batch capitals, auto-advance, refusing a third character and symbols, Backspace back, paste; Batch errors wait until focus leaves; Roll ID rows follow the count and S/N and keep text; old settings with one Roll ID load). Existing tests now use valid batches. **165 tests pass.**
- The .exe self-test and `tools/capture_ui.py` use two Roll IDs for Carbon Fiber.

### 16.7 Error lines wrap to their real width

The re-captured minimum-size screenshot (125 %, 1200 x 675) showed a long Roll ID error running under the fields' scrollbar: message lines wrapped at the fixed column width, but the scrollbar narrows the column when it appears. `MessageLine` now sets its wraplength from its actual width on every resize (minus the error strip's padding), so hints and errors always wrap inside the column. Checked in the re-captured `docs\screenshots\min_125_cf_error_rollover.png`; window tests pass.

### 16.8 Verification for this change

Full pytest (165 pass), screenshots re-captured (`docs\screenshots`), .exe rebuilt (47.2 MB). The .exe self-test (`selftest.py`) was **not** run for this change: the run did not complete and Adam asked to skip it. The `docs\screenshots\exe` images are from the previous build.

---

## 17. Larger QR area (Adam, 2 Dec 2026)

**Decision (Adam):** keep the QR's information as it is (section 16), but make the code less dense by giving it more room: "2mm larger on the top and bottom and 4mm larger on the left edge", with the right edge staying the same distance from the label edge.

- `label_config.QR_AREA` = the template QR box (2.7: 223.929, 332.110, 267.866, 376.065 pt) grown 2 mm (5.669 pt) up and down and 4 mm (11.339 pt) to the left: **212.590, 326.441, 267.866, 381.734 pt**, 55.28 x 55.29 pt (19.5 mm, 230 dots at 300 dpi). The right edge stays at 267.866 pt, **7.10 mm** from the label's right edge.
- **Clear on all nine template pages** (six colour, three monochrome): no vector art, text or image intersects it (only the template's own QR, which is removed). Nearest content: the First Aid line 2.89 mm above (Ink 3.12 mm), the address 4.41 mm below, the black box far to the left. The quiet zone a scanner needs (4 modules, 1.36 mm at 0.34 mm) fits on every side. `test_qr_area_is_the_enlarged_box_and_clear` checks this.
- **Placement:** `qr_placement()` picks the largest whole-dot module that fits the area, puts the code's right edge on the area's right edge (the old QR's right edge, snapped down to a whole dot) and centres it top to bottom. The static website QR (`DYNAMIC_QR = False`) still uses the template box and its centre, exactly as first built.
- **Result at 300 dpi:**

| Type | Modules | Before (section 16) | Now |
| --- | --- | --- | --- |
| Carbon Fiber | 53–57 | 3 dots, 0.25 mm, code 14.5 mm | **4 dots, 0.34 mm, code 19.3 mm** (57 modules) |
| PEEK | 49 | 3 dots, 0.25 mm, 12.4 mm | **4 dots, 0.34 mm, 16.6 mm** |
| Ink | 45 | 4 dots, 0.34 mm, 15.2 mm | **5 dots, 0.42 mm, 19.1 mm** |

  At 203 dpi: Carbon Fiber 2 dots (0.25 mm), Ink and PEEK 3 dots (0.38 mm).
- Tests: the module-exact check runs on the new area (Carbon Fiber, Ink, PEEK at 300 dpi; Carbon Fiber and Ink at 203) and also checks the right edge and vertical centring; +2 engine tests. Expected module sizes updated in the engine and printing tests. 167 tests.

---

## 18. Lower count limits (Adam, 2 Dec 2026)

**Decision (Adam):** NUMBER OF S/Ns is at most **10** (was 100) and LABELS PER S/N at most **6** (was 10), so one GENERATE makes at most 60 labels.

- `label_config.MAX_SERIALS = 10`, `MAX_LABELS_PER_SERIAL = 6`. Everything reads these: the engine's checks ("Number of S/Ns must be from 1 to 10.", "Labels per S/N must be from 1 to 6."), the spinboxes' range and typing check (an 11 or a 7 cannot be typed), the window's messages, the CLI help, and the Roll ID rows (at most 10).
- **Remembered entries:** a count above the new limits saved before the change (for example 50 S/Ns) is dropped when the settings load, so that field starts at 1 instead of showing an error.
- Tests: the engine refuses 11 S/Ns and 7 labels per S/N; the threaded-build and threaded-save window tests now use the largest job (10 S/Ns, 10 x 6 = 60 pages); +1 window test (limits, typing check, old remembered counts dropped). 170 tests.
- Verification for sections 17 and 18: full pytest (170 pass) and the .exe rebuilt (47.2 MB). Not run, at Adam's request (from now on he asks for it): screenshot re-capture and the .exe self-test. The images in `docs\screenshots` still show the smaller QR from section 16 and the old 100 / 10 limits.

---

## 19. CBAM 2 Ink labels and "PLACE GHS STICKER HERE" (Adam, 3 Dec 2026)

### 19.1 Decisions (Adam)

- Two new Ink labels from Adam: `assets\Internal CBAM 2 Ink.pdf` and `assets\External CBAM 2 Ink.pdf`. **Monochrome only** (there is no colour roll for them).
- With LABEL TYPE = Ink, buttons **CBAM 25** (the original Ink label) and **CBAM 2**; with CBAM 2, a second row **INTERNAL** / **EXTERNAL**.
- **Internal:** Bag ID and manufacture date. Bag ID is `BC` + 3 digits; the operator types the 3 digits of the first bag and the number of ink bags; **one label per bag**, the number going up by one each (BC001, BC002, ...).
- **External:** Ink Mix ID and manufacture date. Ink Mix ID is `IS-` + 4 digits; the IDs **count up like S/Ns**: the first ID, the number of Ink Mix IDs and labels per Ink Mix ID.
- **"PLACE GHS STICKER HERE"** in lighter grey on Ink labels: **monochrome only**. The colour CBAM 25 roll already has the GHS diamonds printed there, so nothing is added on colour.

### 19.2 The templates

- Each is one 288 x 432 pt page with the same 29 x 29 template QR (246 rects at `QR_BBOX`) and the same frame and lines as the monochrome CBAM 25 page. Field placeholders, right-aligned at x 148.5 pt like CBAM 25: `BC001` / `IS-0001` (baseline 104.152) and `6/18/2026` (138.737). Printed fixed values: title "CBAM 2 INK", Product ID "IN-2058-1", Ink Volume "1 L"; headings "Bag ID" (internal) and "Ink Mix" (external).
- The enlarged QR area (section 17) is clear on both pages.
- **Logo:** InDesign's export had downsampled the outline logo to 100 x 100 px again (section 13). `tools\fix_mono_logo.py` now fixes all three monochrome PDFs (or those given on the command line) and was run on both:
  - Internal: sha256 39f5d94d... -> `b37f1321c37a0a23a065018872a524afd128803f1c7500f8c0e51f263716dcce` (188,130 bytes)
  - External: sha256 e3ae9f06... -> `064a6263f7b28a35db6c2c46108283b5fed2d58b760d0b103580f2cb22cedab0` (222,299 bytes)
- Both are bundled in the .exe (`label_maker.spec`).

### 19.3 Engine

- New label types `ink2_int` ("CBAM 2 Ink (internal)") and `ink2_ext` ("CBAM 2 Ink (external)") in `label_config.py`. New `LabelType` fields, all defaulting to the old behaviour: `mono_pdf` (its own template file), `serial_sep` / `serial_digits` / `serial_max` (BC + 3 digits up to 999 with no separator; IS- + 4 digits), `serial_affix` (the prefix is shown beside the box, only digits typed), `id_name` / `id_plural` ("Bag ID" / "ink bags", "Ink Mix ID" / "Ink Mix IDs"; "S/N" / "S/Ns" for the others), `labels_per_id` (internal: always 1) and `ghs_text`. `color_page = -1` marks a monochrome-only type: asking for colour is refused ("... labels are monochrome only: choose the MONOCHROME template.").
- Typing: "7", "007" and "BC007" all start at BC007; "0012", "12" and "IS-0012" at IS-0012. A Bag ID run past 999 is refused ("These ink bags would go past 999 ..."); an Ink Mix ID past 9999 prints with 5 digits and a warning, like an S/N rollover.
- Messages and captions name the ID: STARTING BAG ID, NUMBER OF INK BAGS, STARTING INK MIX ID, LABELS PER INK MIX ID, "Enter a starting Bag ID.", and so on.
- **QR** (section 16, keys are the label headings): internal `{"Product Name":"CBAM 2 INK","Bag ID":"BC001","Manufacture Date":"6/18/2026","Product ID":"IN-2058-1","Ink Volume":"1 L"}`; external the same with `"Ink Mix":"IS-0001"`. At 300 dpi: internal 5 dots per module, external 4 (its JSON is 124 characters, one QR size up); 3 at 203 dpi.
- **GHS text on monochrome CBAM 25:** `draw_ghs_text()` writes "PLACE GHS" / "STICKER HERE" in kit Montserrat Regular 12 pt, colour #5d5e5f, centred on x 79 pt, baselines 352.408 and 366.808 pt: the same place, size and colour as on the CBAM 2 templates (checked span by span in a test).
- **Printing grey:** the Zebra prints only black dots, so a plain threshold would print the grey text solid black. Inside `GHS_RECT` (28-130 x 336-376 pt) `print_bitmap` prints mid-grey pixels (luminance 70 to 199) as a checkerboard, every other dot, so the words come out about half as dark. Darker art there (the PEEK and Carbon Fiber black box, luminance about 19) prints exactly as before (tested). Same at 203 dpi.

### 19.4 Window

- Under LABEL TYPE, for Ink: CBAM 25 | CBAM 2, and for CBAM 2 a second row INTERNAL | EXTERNAL (the same toggle buttons as the print template). The list still says "Ink"; choosing Ink goes back to the Ink label last used (`ink_variant` in settings.json). Each Ink label remembers its own entries (section 12).
- `BC` / `IS-` shown beside the box, like Carbon Fiber's FR- and -1600; placeholders "e.g. 001" / "e.g. 0001".
- Internal hides LABELS PER (always 1); the summary reads "3 ink bags = 3 labels".
- CBAM 2 selects MONOCHROME and turns COLOR off, with the hint "CBAM 2 Ink (...) labels are monochrome only ...". The saved template choice is not changed, so the other labels go back to it.
- PREVIOUS / NEXT and the preview line name the ID ("NEXT BAG ID >", "Bag ID 1 of 3"); the print confirmation row is "Bag ID" / "Ink Mix ID".

### 19.5 Tests and verification

- +10 engine tests (numbering, limits, refusals, monochrome only, fields and QR JSON decoded from the print bitmap, QR area clear, logo resolution, GHS text and dither at 300 and 203 dpi, nothing added on colour, PEEK or Carbon Fiber, GHS text matching the template), +3 window tests (buttons, captions, monochrome only, memory across a restart). The .exe self-test also builds both CBAM 2 labels and checks both PDFs are bundled. 183 tests (191 with the updater tests of section 20).
- Run: the engine, window and printing test files (114 + 34 + 35 pass). Not run, at Adam's request: screenshot re-capture and the .exe self-test. The .exe has **not** been rebuilt with this change yet. Not printed on a Zebra: how light the dithered grey looks on the real printer is still to be seen at the first print.

---

## 20. Updates from a shared network folder (Adam, 3 Dec 2026)

**Decision (Adam):** Adam asked for an "update from GitHub" button pulling the release tagged `latest`. The repository is private, so the app would have needed a GitHub token built into the .exe (anyone with the .exe could read it). Adam chose a **shared network folder** instead.

- **Version:** `updater.APP_VERSION` (now **2.1.0**, the first build with updates). Raise it for every build put in the folder.
- **The folder** holds `latest.json` (`version`, `file`, `sha256`, `size`, `published`) and one `IO Label Maker <version>.exe` per version. `tools\publish_update.py <folder>` copies `dist\IO Label Maker.exe` there and checks the copy. It writes `latest.json` last, in one step, so a label maker never sees a manifest pointing at a half-copied file. It refuses a version that is not newer than the one already there (`--force` overrides).
- **In the app:**
  - **UPDATES** sits at the top right. The dialog shows this version, the update folder (chosen with CHOOSE..., saved as `update_folder` in settings.json), CHECK NOW, and UPDATE when the folder has a newer version.
  - About 1.5 s after start the app checks the folder off the Tk thread, since a share can be slow or unreachable. When the folder has a newer version, the button reads **UPDATE TO x.y.z** and the status line says so. A missing folder or a bad manifest is shown in the dialog only, never as a pop-up.
- **Installing:**
  1. Copy the new .exe next to the running one (`.exe.new`).
  2. Check its size and SHA-256 against `latest.json`. On a mismatch nothing changes: "the update folder may still be being written to".
  3. Rename the running .exe to `.exe.old`. Windows allows renaming a running program, not deleting it.
  4. Move the new one into place. If that fails, the old one is put back.
  5. Start it with `PYINSTALLER_RESET_ENVIRONMENT=1`, so the new process unpacks its own files instead of reusing this one's. Then close.
  
  The next start deletes the `.old` file.
- **Not while busy:** UPDATES does nothing while labels are being built or printed.
- **From source** (`python app.py`) nothing is replaced. The dialog says a newer version is available and keeps UPDATE off.
- **Trust:** the SHA-256 in `latest.json` catches a broken or half-finished copy, not a deliberate swap. Anyone who can write to the folder can publish a build, so keep write access to the people who build the label maker.
- **Tests:** `tests\test_updater.py`, 8 tests:
  - version order
  - refused manifests (path tricks, wrong types)
  - publish, then check
  - install swapping the files and keeping `.old`
  - a mismatched copy changing nothing
  - source never installing
  - the header button showing an available update
  - the dialog end to end (folder choice, errors, and a simulated .exe update with the restart stubbed out)
- **Not verified yet:** a real update of the built .exe from a real network share. The first time, publish a test version, then update one PC while watching it. The share path is not set yet; Adam will give it.

---

## 21. CBAM 2 PEEK labels (Adam, 4 Dec 2026)

### 21.1 Decisions (Adam)

- Two new PEEK labels from Adam: `assets\Internal CBAM 2 PEEK.pdf` and `assets\External CBAM 2 PEEK.pdf`. They follow the same rules as the CBAM 2 Ink labels (section 19), under LABEL TYPE = **PEEK**, with **no** "PLACE GHS STICKER HERE".
- **Internal:** Jug ID **J-PE-SV-001**. "J-PE-SV-" is fixed and the operator types the 3 digits. As with internal Ink there is one label per jug, the number goes up by one each time, and the highest is 999.
- **External:** S/N **PM-0001**. "PM-" is fixed and the operator types the 4 digits. As with external Ink, it takes the first S/N, the number of S/Ns and labels per S/N.

### 21.2 The templates

- Each is one 288 x 432 pt page with the same 246-rect template QR at `QR_BBOX`. The 9 other drawings are identical to the monochrome CBAM 25 PEEK page. The placeholders are in the same places: `J-PE-SV-001` / `PM-5087` (right column, baseline 104.152) and `6/18/2026` (138.737).
- Fixed values: title "CBAM 2 PEEK", Product ID "PW-2049-1", Net. Weight "1.5 KG". The headings are "Jug ID" (internal) and "S/N" (external).
- The enlarged QR area (section 17) is clear on both.
- **Logo:** the export had downsampled the outline logo to 100 x 100 px again. `tools\fix_mono_logo.py` now covers all five monochrome PDFs and put the 1444 px artwork back:
  - Internal: sha256 4f00ed9d... -> `54d1432f939404379c25bd11bb0b824cb636348207d00ecf9d4f53e1cee231e9` (186,306 bytes)
  - External: sha256 748a44f9... -> `f59fb3f6beb17e75958adb0af59de752b9c930eba49c610a6fe500e1aab8ccb3` (186,137 bytes)
- Both are bundled in the .exe (`label_maker.spec`).

### 21.3 Engine

- New label types `peek2_int` ("CBAM 2 PEEK (internal)": prefix `J-PE-SV`, separator "-", 3 digits up to 999, `id_name` "Jug ID", `id_plural` "jugs", `labels_per_id` 1) and `peek2_ext` ("CBAM 2 PEEK (external)": prefix `PM`, 4 digits, "S/N"). Both have `color_page` -1, so they are monochrome only. `ghs_text` stays off.
- **Prefixes with hyphens:** the S/N parser now accepts a prefix that contains hyphens. Hyphens don't matter when comparing prefixes, so "10", "010", "J-PE-SV-010", "JPESV010" and "J PE SV 010" all start at J-PE-SV-010. A wrong prefix is refused, for example: "This Jug ID starts with PM, but CBAM 2 PEEK (internal) Jug IDs start with J-PE-SV." The other label types parse exactly as before.
- **QR:**
  - Internal: `{"Product Name":"CBAM 2 PEEK","Jug ID":"J-PE-SV-001","Manufacture Date":...,"Product ID":"PW-2049-1","Net. Weight":"1.5 KG"}`
  - External: the same, with `"S/N":"PM-0001"`.
  - Module size: 4 dots at 300 dpi, 3 at 203.
- J-PE-SV-999 fits the field easily. There is no warning for the width.

### 21.4 Window

- The CBAM 25 | CBAM 2 and INTERNAL | EXTERNAL buttons from section 19 now show for PEEK as well, with the same layout and behaviour. They are shared between Ink and PEEK and keyed by family (`FAMILIES` in `app.py`). Carbon Fiber has no buttons.
- `peek_variant` in settings.json remembers the PEEK label last used, as `ink_variant` does for Ink. Each label keeps its own remembered entries.
- Internal shows "J-PE-SV-" beside the box, with captions STARTING JUG ID and NUMBER OF JUGS. LABELS PER is hidden, and the summary reads "3 jugs = 3 labels". External shows "PM-" with the usual S/N captions.
- The summary line for one-label-per-ID types now comes from the type's `id_plural` (ink bags, jugs) instead of a fixed "ink bag".

### 21.5 Tests and verification

- **Engine:** +2 tests (Jug ID numbering, every accepted way of typing it, the 999 limit and refusals; PM- numbering and labels per S/N). The CBAM 2 tests now cover all four labels: monochrome only, field values and QR JSON decoded from the print bitmap, placeholders gone, fixed values on the template, QR area clear, logo resolution. Another test checks that no GHS text appears on CBAM 2 PEEK.
- **Window:** +1 test for the PEEK buttons, captions, prefixes, summary, generate, and the Ink and PEEK choices remembered separately.
- **Self-test:** the .exe self-test builds all four CBAM 2 labels and checks that their PDFs are bundled.
- **Results:** engine 120, window 35, updater 8 and printing 35 tests pass (198). Not run: screenshot re-capture and the .exe self-test. The .exe has not been rebuilt with this change. No CBAM 2 PEEK label has been printed on the Zebra.
