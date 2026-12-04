# First real print on the Zebra ZD421t (300 dpi, ZD4A043)

For Adam, at the printer PC, with **IO Label Maker.exe**. Nothing has been sent to a Zebra yet; this is the first time. Note anything odd in the "Notes" lines and send them back.

## 0. When the printer arrives (once)

1. **Install Zebra's ZDesigner driver for the ZD421t** from Zebra's support site (ZD421 → Drivers → *ZDesigner Windows Printer Driver*). Run the installer and choose the ZD421-300dpi model when asked.
2. **Connect the printer by USB** and switch it on. Windows should add it as something like *ZDesigner ZD421-300dpi ZPL* under *Settings → Bluetooth & devices → Printers & scanners*.
3. In that printer's **Printing preferences** (driver settings), set the **label size to 4 x 6 in** (width 4.00 in, height 6.00 in), portrait.
4. Load the ribbon and a plain or pre-printed roll, and **print the driver's own test label** (*Printer properties → Print Test Page*, or the driver's Tools tab). It should come out cleanly on one label.
5. Do the one-minute font check in `docs\PRINTER_PC_CHECK.md` while you are there.

Notes: ______________________________________________

## Before you start

- The ZDesigner driver is installed and the test label printed (step 0).
- The pre-printed 4 x 6 roll and the ribbon are loaded.
- Run **IO Label Maker.exe** (copy it anywhere, for example the desktop; it needs no install and no Python).

## 1. Printer calibration (on the printer, not in the app)

1. Load the pre-printed roll.
2. Run the ZD421t's own media calibration: with the printer on and ready, press and hold **PAUSE + CANCEL** for 2 seconds (SmartCal). The printer feeds a few labels and stops at the start of a label. (If your printer's quick-reference card shows a different button combination, follow the card.)
3. The app never changes darkness, speed, media type, sensors or calibration, so whatever the printer is set to now is what it uses.

Notes: ______________________________________________

## 2. Printer setup in the app

1. Click **PRINTER SETUP**.
2. **Printer:** the ZD421t (its name contains ZDesigner or ZD421). Under the list it should say *Driver: 300 dpi, paper 4.00 x 6.00 in.* If it shows a Magenta warning about the resolution, stop and tell me what it says.
3. **Print mode:** *ZPL, sent straight to the Zebra (recommended)*.
4. **Printer resolution:** 300 dpi.
5. **Position offset:** X 0, Y 0 for now. **Turn print 180°:** off. **ZPL graphics:** Compressed (Z64).
6. Click **SAVE**.

## 3. Alignment test

1. Choose the label type you are about to print (start with **PEEK** or **Carbon Fiber**: they have the black box).
2. **PRINTER SETUP → ALIGNMENT TEST.** Read the confirm dialog (printer, ZPL, 300 dpi, offset 0 / 0, 1 alignment test label), then click **PRINT**.
3. On the printed label look at:
   - the **thin black frame** 1 mm inside the label edge: is it even on all four sides?
   - the **small crosshairs** at each value's start: do they sit at the left end of each value, on the line under the heading?
   - the **black box**: does it cover the red diamonds with an even border, and no red showing at any edge?
   - **Is the black print upside down** relative to the pre-printed art? If so, turn on **Turn print 180°** and repeat.
4. If the black layer is shifted: measure how far, in mm, and in which direction, then set the offset. 1 mm is about **12 dots** at 300 dpi. **+X moves the print right, +Y moves it down** (as you read the label). The setup dialog shows the mm for the dots you type.
5. Print the alignment test again until the frame is even and the box covers the diamonds. Write the final offset here:

Offset X: ______ dots   Offset Y: ______ dots   Turned 180°: yes / no

**If the alignment label comes out blank, or the printer shows an error or prints a line of text instead of the label:** open PRINTER SETUP, set **ZPL graphics: Uncompressed**, SAVE, and try again. Tell me which one worked (this tells me whether the printer accepted the Z64 compression).

## 4. One real label of each type

For each type: fill in the form, **GENERATE**, check the preview, **PRINT**, confirm. Use **1 S/N x 1 label**.

| Type | S/N to use | Other values |
| --- | --- | --- |
| Ink | IS-4095 | today's date |
| PEEK | PM-5087 | today's date |
| Carbon Fiber | type 5001 (FR- and -1600 are fixed; it prints FR-5001-1600) | Batch A4-07-01, Roll ID Engineering |

Check each label:

- [ ] **PEEK and Carbon Fiber:** no red shows around or through the black box, even at the corners.
- [ ] **Ink:** the red diamonds are fully visible (no black box).
- [ ] **S/N and date strokes** look as even and as heavy as the printed static text beside them (for example "IO-001-039C" next to the S/N). The app draws the values with the IO kit font, which has no hinting; the template text does. If the values look thinner or patchier, tell me.
- [ ] **Monochrome Ink (CBAM 25 and CBAM 2):** "PLACE GHS STICKER HERE" prints clearly lighter than the black text (it is every other dot) but is still readable. If it is too faint or too dark, tell me. Print one **CBAM 2 INTERNAL** (Bag ID 001) and one **CBAM 2 EXTERNAL** (Ink Mix ID 0001) label on plain stock too, and scan their QR codes.
- [ ] **CBAM 2 PEEK:** print one **INTERNAL** (Jug ID 001, prints J-PE-SV-001) and one **EXTERNAL** (S/N 0001, prints PM-0001) label on plain stock and scan their QR codes. No GHS text on these.
- [ ] The **6 pt address** (3455 Commercial Ave ...) is legible.
- [ ] The **QR code** scans on a phone (and on any handheld scanner you use) and shows that label's information as text, for example `{"Product Name":"CBAM Carbon Fiber","S/N":"FR-5001-1600","Batch":"A4-07-01","Roll ID":"Engineering",...}`. The code holds more than the old website QR, so it is larger (about 19 mm) with 0.34 mm squares for Carbon Fiber and PEEK; if it is slow or won't read, tell me. Also check that nothing printed touches the code.
- [ ] Text is crisp and fully black (no grey or speckled areas); the rules under headings are solid.
- [ ] The label lands in the same place on the roll each time (print a second one to compare).

Notes: ______________________________________________

## 5. One full operator run

Do one run the way an operator would, start to finish, without help:

1. Pick the label type.
2. Type the starting S/N.
3. Set the number of S/Ns (for example 3) and labels per S/N (for example 2).
4. Pick the manufacture date from the calendar (Ink, PEEK), or (Carbon Fiber) type the Batch in its three boxes and a Roll ID for each S/N.
5. **GENERATE**, then step through the preview with NEXT S/N, and try **SHOW PRINT LAYER ONLY**.
6. **PRINT**, read the confirm dialog, **PRINT**.
7. Check the labels come out in order: S/N 1, S/N 1, S/N 2, S/N 2, S/N 3, S/N 3.

Write down anything awkward: a word that was unclear, a step that felt slow, a click that did nothing, anything you had to look for.

Notes: ______________________________________________

## If something goes wrong

- **Nothing prints, status says "Printing failed: ...":** the message says why (printer offline, queue paused, wrong name). Fix it in Windows and press PRINT again.
- **Status says "Sent ... The printer has the job" but nothing comes out:** check the Windows print queue for the ZD421t and the printer's light. Try **ZPL graphics: Uncompressed**.
- **Wrong size (label too small or too big):** the resolution setting doesn't match the printer; it must be 300 dpi for the ZD4A043.
