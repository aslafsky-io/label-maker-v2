# Prompt 4 review: Zebra printing

Reviewed 18 Nov 2026 by the executive agent. **Result: PASS.** Next: Adam's first real print, then Prompt 5.

## What I checked myself

| Check | Result | Evidence |
| --- | --- | --- |
| `output/sample.zpl` commands | Pass. Only `^XA ^PW ^LL ^FO ^GF ^FS ^PQ ^XZ`, two formats (2 S/Ns), `^PW1200 ^LL1800 ^FO0,0 ^PQ2`. No `^JU`, `^MD`, `~SD`, `^PR`, `^MT`, `^MN`, `~JC`, `^LH`, `^PO` | My own parse of the file |
| Z64 data | Pass. Both graphics inflate to exactly 270,000 bytes (150 bytes x 1800 rows); the CRC matches CRC-16-CCITT, initial 0x0000, over the base64 text, which is the algorithm in Zebra's spec | My own decode; spec quoted in a Zebra developer thread (Sources) |
| Decoded image = print layer | Pass. FR-5001-1600 and FR-5002-1600 with A4-07-01 / Engineering; **0 dots differ** from the template's print layer outside the field boxes and QR | My own decode against the template rendered at 300 dpi |
| Tests | Pass. On Adam's PC, 114 pass. In my Linux run, 91 engine and ZPL tests pass; the only failure needs Windows' `win32print` (expected), and one test was skipped | My own run |
| `^FS` deviation | Accept. It closes the field; it is not a configuration command | DECISIONS 7.2 |
| Safety | Pass. Confirm dialog before anything is sent; focus starts on CANCEL; Enter alone cancels; a test confirms CANCEL sends nothing; labels changed during the dialog → nothing sent; errors are never reported as "sent" | DECISIONS 7.6, `tests/test_app.py` |
| Responsiveness | Pass. GENERATE, SAVE, OPEN, the printer check and PRINT share one worker-thread runner | DECISIONS 7.9 |
| Prompt 3 fixes | Pass. Spinboxes accept ASCII digits only; export runs off the Tk thread | DECISIONS 7.9 |
| First-print checklist | Pass. Calibration, setup, alignment test with offset (12 dots ≈ 1 mm), uncompressed fallback, one label per type, every quality check, operator run, troubleshooting | `docs/FIRST_PRINT_CHECKLIST.md` |

## Good additions beyond the prompt

- **Uncompressed (hex) graphics option**: a way forward if the ZD421t rejects Z64.
- **Turn print 180°**, done in the bitmap, so no `^PO` is sent.
- **"Sent", not "Printed"**: honest about what Windows can confirm.
- **Driver fallback** compared with Microsoft Print to PDF at 600 dpi: more than 99.5% of dots agree at actual size.

## Gaps

| Gap | Where it's handled |
| --- | --- |
| No screenshots of PRINTER SETUP or the confirm dialog (the screen was locked) | Prompt 5 step 1 |
| Nothing verified on a real Zebra: Z64 acceptance, offset, orientation, driver reporting 300 dpi / 4 x 6, print quality | Adam's first print, `docs/FIRST_PRINT_CHECKLIST.md` |
| Adam's requested cosmetic fixes (combobox arrow bar, date-picker left bar) | Prompt 5 step 1 |

## Sources

- [Zebra: B64 and Z64 encoding](https://docs.zebra.com/us/en/printers/software/zpl-pg/c-zpl-zb64-encoding-zb64-encoding-compression/c-zpl-zb64-encoding-b64-z64-encoding.html)
- [ZPL Z64 compression, encoding and CRC-16 (quotes the CCITT polynomial, initial 0x0000)](https://kiwix.lema.org/stackoverflow.com_en_all_2023-11/questions/46798126/zpl-z64-compression-encoding-and-crc-16-in-c)
