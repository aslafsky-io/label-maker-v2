# Next prompt: Prompt 5 (cosmetic fixes and the .exe)

Prepared by the executive agent, 18 Nov 2026, after the Prompt 4 review (`exec/reviews/prompt-4-review.md`). Updated because the ZD421t is still shipping: run this now; the first real print happens with the .exe once the printer arrives.

**How to run:** start Claude Code from `Documents\Claude\My Apps\label-maker-v2`, paste everything inside the box below, and let it finish. Then tell me "Prompt 5 is done."

**What it does:** your two cosmetic fixes (combobox arrow bar, date-picker left bar) with fresh screenshots; the Printer setup and confirm dialog screenshots Prompt 4 couldn't take; the single .exe with the IO icon, lean (without the unused PDF extras); build.bat; README; a printer-PC font check; and the first-print checklist switched to the .exe, with a driver-install step for when the printer arrives.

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
