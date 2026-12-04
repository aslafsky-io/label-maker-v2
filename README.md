# IO Label Maker

A Windows desktop app that fills in the variable fields on Impossible Objects' 4 x 6 thermal labels (Ink, PEEK, Carbon Fiber) and prints them on a Zebra ZD421t (300 dpi). The labels' colour art (yellow title bar, IO logo, red GHS diamonds) is pre-printed on the roll; the Zebra prints only the black layer: titles, text, rules, the S/N, date, batch and roll values, the QR code, and on PEEK and Carbon Fiber a black box over the GHS diamonds.

Every measurement, rule and decision is in **[DECISIONS.md](DECISIONS.md)**; that file describes the app as built and is the reference for rebuilding it.

## What it does

- Choose the **print template**: **COLOR** (pre-printed color roll; the Zebra prints only the black layer) or **MONOCHROME** (plain white labels; the Zebra prints the whole label in black).
- Choose the label type, the starting S/N, the number of S/Ns (1 to 10) and labels per S/N (1 to 6); pick the manufacture date from a calendar (Ink, PEEK) or (Carbon Fiber) type the Batch in three two-character boxes and one Roll ID per S/N.
- **Ink** has three labels, picked with buttons under the label type: **CBAM 25** (the original) and **CBAM 2**, either **INTERNAL** (Bag IDs BC001, BC002, ...: type the 3 digits and the number of ink bags, one label each) or **EXTERNAL** (Ink Mix IDs IS-0001, ...: the first ID, how many, labels per ID). CBAM 2 is monochrome only. On monochrome, Ink labels carry "PLACE GHS STICKER HERE" in lighter grey (printed as every other dot). DECISIONS 19.
- **PEEK** has the same three: **CBAM 25** and **CBAM 2**, either **INTERNAL** (Jug IDs J-PE-SV-001, ...: type the 3 digits and the number of jugs, one label each) or **EXTERNAL** (S/Ns PM-0001, ...: the first S/N, how many, labels per S/N). Monochrome only, no GHS text. DECISIONS 21.
- Checks everything as you type (S/N format, the 9999 rollover, whether text fits on the label) and shows each problem in words under its field.
- **GENERATE** builds the labels; the preview shows each S/N in colour or as the exact dots the Zebra will print.
- **SAVE PDF** (print layer, or with artwork for viewing), **OPEN PDF**, **PRINT** (ZPL straight to the Zebra, or through a Windows driver), **PRINTER SETUP** (printer, resolution, position offset, alignment test).
- Light and dark appearance, following Windows unless you choose one.

## Running it

- **The .exe:** `dist\IO Label Maker.exe`. One file, no install, no Python needed. Copy it anywhere and double-click.
- **From source** (development): `.venv\Scripts\pythonw app.py`.
- **Command line** (no window, for testing): `.venv\Scripts\python labelgen.py --type cf --start 5001 --serials 3 --per 2 --batch A4-07-01 --roll R-101 R-102 R-103 [--date 2026-06-18] [--artwork] [--dpi 300] [--out path]`.

## Rebuilding the .exe

Run **`build.bat`** in the project folder (needs Python 3.11, 64-bit). It:

1. deletes and recreates `.venv`,
2. installs the pinned versions in `requirements-dev.txt` (which includes `requirements.txt`),
3. runs the test suite (`pytest`; the window tests need a Windows desktop session; `build.bat --skip-tests` skips them),
4. runs PyInstaller with `label_maker.spec` → **`dist\IO Label Maker.exe`** (about 47 MB).

To check a built .exe end to end without a printer, set `LABELMAKER_SELFTEST` to an empty folder and run it (see `selftest.py`).

## Settings

`%APPDATA%\IO Label Maker\settings.json`: appearance, print template, last label type (and the Ink and PEEK labels last used: CBAM 25, CBAM 2 internal or external), the last entries for each label type (S/N, counts, Batch, the Roll IDs; never the date, which always starts at today), output folder, printer, print mode, resolution (300), X/Y offset, Turn print 180°, ZPL graphics, update folder. Delete the file to go back to the defaults.

## Updates (shared folder)

**UPDATES** (top right) shows this version and the shared update folder. When the folder has a newer build the button reads **UPDATE TO x.y.z**; UPDATE swaps the .exe and restarts it (DECISIONS 20).

To publish a build: raise `APP_VERSION` in `updater.py`, run `build.bat`, then

```
.venv\Scripts\python tools\publish_update.py "\server\share\IO Label Maker"
```

## Zebra setup

Full step-by-step for the first print: **[docs/FIRST_PRINT_CHECKLIST.md](docs/FIRST_PRINT_CHECKLIST.md)**.

- **Driver:** install Zebra's **ZDesigner** driver for the ZD421t, connect by USB, set the driver's label size to 4 x 6 in, print the driver's test label.
- **Media calibration** is done on the printer (SmartCal), never by the app. The app sends only `^XA ^PW ^LL ^FO ^GF ^FS ^PQ ^XZ`: it never changes darkness, speed, media type, sensors or calibration.
- **PRINTER SETUP:** choose the ZD421t, mode **ZPL**, **300 dpi**. If the driver reports a different resolution the dialog warns in Magenta.
- **Alignment test** (in PRINTER SETUP): prints one label with sample values, a frame 1 mm inside the edge and crosshairs where each value starts, so you can see how the black layer sits on the pre-printed art.
- **Offsets:** X and Y in printer dots, -100 to 100. +X moves the print right, +Y down, as you read the label. At 300 dpi, 12 dots ≈ 1 mm.
- **Turn print 180°:** only if the roll comes out with its art upside down relative to the print.
- **ZPL graphics: Compressed (Z64)** by default (about 23 KB per label). If the printer prints nothing or an error for the graphic, choose **Uncompressed** (about 540 KB per label, slower, no checksum).
- Every PRINT shows a confirm dialog first (printer, mode, dpi, offset, label count, S/N range); focus starts on CANCEL.
- **Windows driver mode** (for non-Zebra printers or testing): the label is drawn at exactly 4 x 6 in at the driver's resolution, never fitted to the page.

## Updating a label template

The templates are `assets\Thermal Labels.pdf` (color stock: six pages, each label as COLOR (everything) and PRINT LAYER (pre-printed elements hidden); DECISIONS 2) and `assets\monochrome-labels.pdf` (plain stock: one full page per type, Carbon Fiber / Ink / PEEK; DECISIONS 11). The CBAM 2 labels have their own monochrome files, `assets\Internal CBAM 2 Ink.pdf`, `assets\External CBAM 2 Ink.pdf` (DECISIONS 19), `assets\Internal CBAM 2 PEEK.pdf` and `assets\External CBAM 2 PEEK.pdf` (DECISIONS 21); after a new export, run `tools\fix_mono_logo.py` to put the full-resolution logo back. All must keep the variable fields, their InDesign frames and the QR in the same places.

1. Edit the InDesign file and **export the PDF into `context\Thermal Labels.pdf`** (same page order and pairs; metric kerning; keep the placeholder values in the variable fields).
2. **Copy it to `assets\Thermal Labels.pdf`.**
3. Run `.venv\Scripts\python tools\inspect_template.py`: writes `docs\inspection\report.json` and renders. Check field origins, frames, colours, the pre-printed element list and the black box margin.
4. Run `.venv\Scripts\python tools\build_spacing_and_qr.py`: checks the field spacing against the kit font, re-exports `assets\kerning_kit_regular.json` and `assets\qr_modules_29x29.txt`. It stops with an error if a field is no longer set in kit Montserrat Regular with metric kerning.
   For the monochrome PDF, check the same field origins, frames and the 246-rectangle QR on each page (DECISIONS 11.2); `tools\inspect_template.py` reads only the color PDF. Export it with images **not downsampled** (InDesign: Compression → *Do Not Downsample*), or run `.venv\Scripts\python toolsix_mono_logo.py` afterwards to put the full-resolution logo back (DECISIONS 13).
5. Update **`label_config.py`** with any changed page indexes (`mono_page` for the monochrome PDF), placeholders, origins, InDesign frames or QR position (all numbers come from step 3).
6. Run the tests (`.venv\Scripts\python -m pytest -q`): the placeholder round trip compares each field with the new template.
7. Record the new PDF's size, date and SHA-256 and any changed numbers in DECISIONS.md, then run `build.bat`.

A new label type is a new entry in `label_config.LABEL_TYPES` (and its pages in the PDF).

## QR codes

Each S/N gets its own QR holding the label's main information as compact JSON, keyed by the label's own headings, for example:

`{"Product Name":"CBAM Carbon Fiber","S/N":"FR-5001-1600","Batch":"A4-07-01","Roll ID":"Engineering","Grammage":"17 g/m2","Dimensions":"0.513 W x 1600 L (m)","Type":"Non-Woven Veil"}`

Ink and PEEK hold Product Name, S/N, Manufacture Date, Product ID and Ink Volume / Net. Weight. Nothing from "Details" down is included. What goes in is listed per label type in `label_config.py` (`qr_info`); the fixed values must match the template (a test checks). The code is drawn on whole printer dots in an area 2 mm taller at the top and bottom and 4 mm wider on the left than the template's QR (right edge unchanged), at least 0.25 mm per module: 4 dots (0.34 mm) for Carbon Fiber and PEEK, 5 for Ink, at 300 dpi. Setting `DYNAMIC_QR = False` in `labelgen.py` prints the template's website QR instead. See DECISIONS 16.

## Project layout

| Path | What |
| --- | --- |
| `app.py`, `theme.py`, `branding.py` | The window, its ttk styles, the IO brand tokens (the only place with colour values) |
| `labelgen.py`, `label_config.py` | The label engine and the per-type configuration |
| `zebra.py` | ZPL encoding, sending, Windows driver printing |
| `selftest.py` | End-to-end check of a built .exe (runs only with `LABELMAKER_SELFTEST` set) |
| `assets\`, `fonts\` | Template PDF, logos, icon, kerning table, QR grid; Montserrat 8.000 with its OFL licence |
| `tests\` | pytest suite (engine, window, printing) |
| `tools\` | Template inspection, spacing/QR export, icon, screenshots, sample labels |
| `docs\` | Standards copies, inspection output, screenshots, first-print checklist, printer-PC font check |
| `context\` | Source material (InDesign file, PDF exports, IO standards packages): read-only |
| `label_maker.spec`, `build.bat` | The .exe build |
