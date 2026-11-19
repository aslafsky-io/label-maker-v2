# Prompt 2 review: label engine

Reviewed 18 Nov 2026 by the executive agent. **Result: PASS.** Ready for Prompt 3.

## What I checked myself

| Check | Result | Evidence |
| --- | --- | --- |
| Test suite | Pass. **60 passed** in my own run (same pinned PyMuPDF 2.1), matching Claude Code's result on Adam's PC | Ran `tests/test_labelgen.py` against the project's engine, assets and fonts |
| Sample PDFs | Pass. Ink: IS-4095 ×2, IS-4096 ×2, IS-4097 ×2, date 11/18/2026. PEEK: PM-9999, PM-10000 (5 digits), date 1/5/2026. Carbon Fiber: FR-5001-1600 ×3, FR-5002-1600 ×3 (suffix kept). Print versions have no images; artwork versions keep the 3 | Read every page of all six PDFs |
| Renders | Pass. Values sit on the template baselines with matching size and weight; a 25-character Roll ID fits inside its rule; black box solid; QR crisp | 300 dpi print-layer renders |
| 300 dpi | Confirmed. ZD4A043-301E00EZ is the ZD421t 300 dpi model | Vendor listings (see Sources) |
| Scope | Pass. Engine and config only; no UI; `context\` untouched | Folder listing |

## Accepted deviations (all recorded in DECISIONS.md section 3)

| Deviation | My view |
| --- | --- |
| Round-trip test: layout is pixel-identical (0 px) when drawn with the template's own font, but the shipping kit font differs by 10–14% of edge pixels and is 1–8% lighter at 300 dpi. Tolerances for the kit font are ≤ 20% / ±12% | Accept. The geometry is proven exact; the difference is TrueType hinting (the template font has it, the kit font doesn't). The test still catches a wrong weight: Medium would be about +30%. **Judge on the first physical print.** |
| Print-layer purity allows #080706 (engine black inside the CMYK page group) | Accept. Harmless: it becomes solid black in `print_bitmap` |
| QR rectangles nudged +0.25 dot so MuPDF fills exactly n x n dots | Accept. Tested at 203 and 300 dpi; the QR decodes |
| Characters with no glyph, and control characters, are rejected | Accept. Better than the prompt asked |

## Carried into later prompts

| Item | Prompt | Change made |
| --- | --- | --- |
| Printer is 300 dpi, not 203 | 3, 4 | Printer setup defaults to 300, 203 optional; warns if the Zebra driver reports a different resolution; a job built at another dpi is rebuilt before printing (QR snap is per dpi) |
| One renderer only | 3, 4 | UI preview and ZPL path both use `labelgen.print_bitmap()` / `preview_image()`; no second render code |
| UI must use the engine's checks | 3 | `validate()`, `FieldError.field`, `fit_check()` live on Batch and Roll ID |
| 100-S/N runs | 3 | `build()` off the Tk thread with a busy state |
| tkcalendar not yet in requirements | 3 | Add and pin it |
| pymupdf 2.1 pulls in onnxruntime and others | 5 | Exclude unused packages; record .exe size |
| Font hinting | 4 (physical test) | First-print checklist now compares S/N and date strokes with the static text |

## Housekeeping

My previous commit of `EXECUTIVE_AGENT_HANDOFF.md` landed only partly on your PC (status section updated, the rest stale). `NEXT_PROMPT.md` and the Prompt 1 review were complete, so Prompt 2 ran from the right text. This update rewrites the whole handoff file, and I checked its byte size on your PC after writing.

## Sources

- [B&H: Zebra ZD4A043-301E00EZ ZD421 thermal transfer](https://www.bhphotovideo.com/c/product/1900842-REG/zebra_zd4a043_301e00ez_zd421_thermal_transfer_barcode.html)
- [Omega Brand: ZD421 4-inch 300 dpi thermal transfer, ZD4A043-301E00EZ](https://www.omegabrand.com/zebra-zd421-4-inch-300-dpi-6-ips-thermal-transfer-label-printer-usb-lan-zd4a043-301e00ez)
- [DirectMacro: ZD4A043-301E00EZ, ZD421t 300 dpi](https://directmacro.com/zebra-zd4a043-301e00ez.html)
