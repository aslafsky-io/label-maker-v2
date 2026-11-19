# One-minute font check on the printer PC

**Why:** the app carries its own copy of the Montserrat font and loads it privately when it starts, so the printer PC does not need Montserrat installed. The development PC already had Montserrat installed, so this could not be proven there. Check it once on the printer PC.

**Labels are not affected either way:** the label PDFs and the printed labels embed their own Montserrat. This check is about the window only.

## Steps

1. On the printer PC, make sure Montserrat is **not** installed: open *Settings → Personalization → Fonts* and search "Montserrat". If it is installed, the check proves nothing; note that and stop.
2. Start **IO Label Maker.exe**.
3. **Look at the status line** at the bottom left of the window, under GENERATE. If the app could not load Montserrat it says, in a Magenta strip: *"The Montserrat font could not be loaded, so a system font is shown."* No such message = the app found Montserrat.
4. **Compare with the reference picture** `docs\screenshots\exe\printer_pc_reference_fields.png` (below). Choose Carbon Fiber and type 5001 in STARTING S/N so your screen shows the same text. Check:
   - **Captions** (LABEL TYPE, STARTING S/N, NUMBER OF S/NS): bold capitals with round, wide letters: the O and the S are nearly circular.
   - **Field text** ("Carbon Fiber", "5001", and the line "FR-5001-1600 to FR-5002-1600" under it): the digits are wide and round; the **1 has a small flag and no foot**; the 0 is a wide oval, not a narrow one.
   - **Header:** IMPOSSIBLE OBJECTS in bold capitals; the M has straight vertical sides.
   - If instead the text looks **narrower and smaller**, with a narrow 0 and a plainer 1 (that is Windows' Segoe UI), the font did not load. Write down what the status line says.

![Reference: the form in Montserrat (dark appearance, 150 %; Carbon Fiber with "5001" typed between the fixed FR- and -1600)](screenshots/exe/printer_pc_reference_fields.png)

Result: Montserrat in the window? **yes / no**   Status line message, if any: ______________________
