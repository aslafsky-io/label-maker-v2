"""Tests for the label engine. Run: .venv\\Scripts\\python -m pytest -q"""
import datetime as dt
import json
import math
from pathlib import Path

import cv2
import numpy as np
import pymupdf as fitz
import pytest

import label_config as cfg
import labelgen as lg

D = dt.date(2026, 6, 18)
PLACEHOLDER_ARGS = {
    "ink": dict(start="IS-4095", date=D),
    "peek": dict(start="PM-5087", date=D),
    "cf": dict(start="FR-5001-1600", batch="A4-07-01", roll_id="Engineering"),
}
APPROVED_PRINT_COLOURS = {"#ffffff", "#131313", "#231f20", "#333333",  # template, DECISIONS 2.4
                          "#080706"}  # engine values and QR: RGB 0,0,0 rendered through the page's CMYK group
ROUNDTRIP_LOG = "docs/inspection/roundtrip_{dpi}dpi.json"
# Regular subset embedded in the template (xref 416, DECISIONS 2.3); has every placeholder glyph.
TEMPLATE_FONT = fitz.Font(fontbuffer=lg._template().extract_font(416)[3])


def hexes(rgb):
    cols = np.unique(rgb.reshape(-1, 3), axis=0)
    return {"#%02x%02x%02x" % tuple(c) for c in cols}


def template_page(index):
    return lg._template()[index]


def decode_qr(bitmap, dpi):
    """Decode the QR area of a 1-bit page image with OpenCV."""
    a = np.asarray(bitmap.convert("L"))
    s = dpi / 72
    x0, y0, x1, y1 = (int(v * s) for v in cfg.QR_BBOX)
    crop = a[y0 - 20:y1 + 20, x0 - 20:x1 + 20]
    crop = cv2.copyMakeBorder(crop, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)
    crop = cv2.resize(crop, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)
    text, _, _ = cv2.QRCodeDetector().detectAndDecode(crop)
    return text


# ---------------------------------------------------------------- parsing
@pytest.mark.parametrize("text", ["4095", "IS-4095", "IS4095", "is 4095", " is-4095 "])
def test_ink_serial_forms(text):
    assert lg.parse_serial("ink", text) == ("IS", 4095, None)


def test_peek_serial_and_prefix_mismatch():
    assert lg.parse_serial("peek", "pm5087") == ("PM", 5087, None)
    with pytest.raises(lg.FieldError, match="starts with IS, but PEEK serials start with PM"):
        lg.parse_serial("peek", "IS-5087")


@pytest.mark.parametrize("text", ["5001", " 5001 ", "fr5001", "FR-5001", "FR-5001-1600", "fr-5001-1600",
                                  "FR50011600", "fr 5001 1600", "FR5001-1600"])
def test_cf_serial_forms(text):
    assert lg.parse_serial("cf", text) == ("FR", 5001, "1600")
    assert lg.format_serial(*lg.parse_serial("cf", text)) == "FR-5001-1600"


@pytest.mark.parametrize("type_key,text", [("ink", ""), ("ink", "IS-40A5"), ("ink", "4095-1"),
                                           ("cf", "FR-5001-1700"), ("cf", "5001-"), ("cf", "XX-5001-1600"),
                                           ("cf", "abc")])
def test_bad_serials(type_key, text):
    with pytest.raises(ValueError):
        lg.parse_serial(type_key, text)


def test_increment_and_9999_rollover_warning():
    serials, warnings = lg.serial_range("ink", "IS-9998", 3)
    assert serials == ["IS-9998", "IS-9999", "IS-10000"]
    assert len(warnings) == 1 and "IS-10000" in warnings[0] and "5 digits" in warnings[0]
    assert lg.serial_range("ink", "IS-0007", 2) == (["IS-0007", "IS-0008"], [])


def test_cf_increment_keeps_suffix():
    serials, warnings = lg.serial_range("cf", "FR-9999-1600", 2)
    assert serials == ["FR-9999-1600", "FR-10000-1600"]
    assert warnings


def test_never_wraps_past_99999():
    with pytest.raises(lg.FieldError):
        lg.serial_range("ink", "IS-99999", 2)


@pytest.mark.parametrize("count", [0, 101, 2.0, True, "3"])
def test_serial_count_limits(count):
    with pytest.raises(lg.FieldError):
        lg.serial_range("ink", "IS-4095", count)


@pytest.mark.parametrize("per", [0, 11, 2.5, None])
def test_labels_per_serial_limits(per):
    with pytest.raises(lg.FieldError):
        lg.validate("ink", "IS-4095", 1, per, date=D)


def test_date_format():
    assert lg.format_date(dt.date(2026, 6, 8)) == "6/8/2026"
    assert lg.format_date(dt.date(2026, 12, 25)) == "12/25/2026"
    job = lg.build("ink", "IS-4095", date=dt.date(2026, 1, 2))
    assert "1/2/2026" in job.items[0].print_page.get_text()


def test_date_defaults_to_today():
    _, values, _ = lg.validate("peek", "PM-1")
    assert values["date"] == lg.format_date(dt.date.today())


def test_copies_and_page_order(tmp_path):
    job = lg.build("ink", "IS-4095", 3, 2, date=D)
    assert [(i.serial, i.copies) for i in job.items] == [("IS-4095", 2), ("IS-4096", 2), ("IS-4097", 2)]
    assert len(job._docs[0]) == 3  # one page per unique S/N; copies are a quantity
    path = lg.export_pdf(job, tmp_path / "x.pdf")
    doc = fitz.open(path)
    order = [next(s for s in ("IS-4095", "IS-4096", "IS-4097") if s in p.get_text()) for p in doc]
    assert order == ["IS-4095", "IS-4095", "IS-4096", "IS-4096", "IS-4097", "IS-4097"]
    assert lg.default_filename(job) == "Ink_IS-4095_to_IS-4097_x2.pdf"
    art = fitz.open(lg.export_pdf(job, tmp_path / "a.pdf", with_artwork=True))
    assert art.page_count == 6 and art[0].get_images()  # COLOR version carries the artwork


# ---------------------------------------------------------------- free text and fit check
def test_fit_check_fits_and_rejects():
    ok = lg.fit_check("cf", "roll_id", "Engineering")
    assert ok.fits and ok.shorten_by == 0 and abs(ok.width_pt - 55.853) < 0.01
    bad = lg.fit_check("cf", "roll_id", "Engineering trial roll for customer XYZ")
    assert not bad.fits
    assert 10 <= bad.shorten_by <= 18
    assert bad.message == f"Too long to fit on the label. Shorten by about {bad.shorten_by} characters."
    # Removing N average characters really is about enough
    shorter = "Engineering trial roll for customer XYZ"[:-bad.shorten_by]
    assert lg.fit_check("cf", "roll_id", shorter).fits


def test_build_blocks_too_long_text():
    with pytest.raises(lg.FieldError, match=r"Too long to fit on the label\. Shorten by about \d+ characters\.") as e:
        lg.build("cf", "FR-5001-1600", batch="A4", roll_id="Engineering trial roll for customer XYZ")
    assert e.value.field == "roll_id"


def test_free_text_cap_41_chars():
    with pytest.raises(lg.FieldError, match="at most 40 characters") as e:
        lg.validate("cf", "FR-5001-1600", batch="i" * 41, roll_id="R")
    assert e.value.field == "batch"


@pytest.mark.parametrize("text,char", [("Roll ✓", "✓"), ("日本", "日"), ("A\tB", "U+0009")])
def test_missing_glyph_rejected(text, char):
    with pytest.raises(lg.FieldError, match="can't print") as e:
        lg.validate("cf", "FR-5001-1600", batch="A4", roll_id=text)
    assert char in str(e.value)


def test_free_text_required_and_stripped():
    with pytest.raises(lg.FieldError, match="Enter the Batch"):
        lg.validate("cf", "FR-5001-1600", batch="   ", roll_id="x")
    _, values, _ = lg.validate("cf", "FR-5001-1600", batch="  A4-07-01 ", roll_id="Engineering")
    assert values["batch"] == "A4-07-01"


def test_layout_matches_template_widths():
    # DECISIONS 2.3: kit Regular + kit kerning reproduces every placeholder width
    for text, width in [("IS-4095", 34.407), ("6/18/2026", 42.488), ("PM-5087", 40.500),
                        ("FR-5001-1600", 59.832), ("A4-07-01", 39.321), ("Engineering", 55.853)]:
        assert abs(lg.layout(text)[1] - width) < 0.002, text


# ---------------------------------------------------------------- placeholder round trip
@pytest.mark.parametrize("dpi", [300, 203])
def test_placeholder_round_trip(dpi):
    results = {}
    for key, args in PLACEHOLDER_ARGS.items():
        lt = cfg.LABEL_TYPES[key]
        tpl = np.asarray(lg.print_bitmap(template_page(lt.print_page), dpi))
        built_kit = np.asarray(lg.print_bitmap(lg.build(key, **args, dpi=dpi).items[0].print_page, dpi))
        with pytest.MonkeyPatch.context() as mp:
            # Same engine layout, drawn with the template's own embedded (hinted) Montserrat 9.000 subset.
            mp.setattr(lg, "_font", lambda: TEMPLATE_FONT)
            built_tpl_font = np.asarray(lg.print_bitmap(lg.build(key, **args, dpi=dpi).items[0].print_page, dpi))
        s = dpi / 72
        for f in lt.fields:
            x0, y0, x1, y1 = f.frame
            area = (slice(math.floor((y0 - 1) * s), math.ceil((y1 + 1) * s)),
                    slice(math.floor((x0 - 1) * s), math.ceil((x1 + 1) * s)))
            black = int((~tpl[area]).sum())
            diff_layout = int((tpl[area] != built_tpl_font[area]).sum())
            diff_kit = int((tpl[area] != built_kit[area]).sum())
            black_kit = int((~built_kit[area]).sum())
            results[f"{key}/{f.key}"] = dict(
                placeholder=f.placeholder, template_black_px=black,
                layout_diff_px=diff_layout,                       # position, size, spacing
                kit_font_diff_px=diff_kit, kit_font_diff_pct=round(100 * diff_kit / black, 1),
                kit_font_black_px=black_kit, kit_black_change_pct=round(100 * (black_kit - black) / black, 1))
            assert black > 0
            # 1. Layout is exact: with identical glyphs the field is pixel-identical (prompt's <= 1% rule).
            assert diff_layout <= 0.01 * black, f"{key}/{f.key}: layout differs by {diff_layout} px"
            # 2. Shipping kit font: only hinting differs (DECISIONS 2.3); edge pixels, weight within 12%.
            assert diff_kit <= 0.20 * black, f"{key}/{f.key}: {diff_kit} of {black} px differ"
            assert abs(black_kit - black) <= 0.12 * black, f"{key}/{f.key}: weight {black_kit} vs {black} px"
    Path(ROUNDTRIP_LOG.format(dpi=dpi)).write_text(json.dumps(results, indent=1))
    print(json.dumps(results, indent=1))


# ---------------------------------------------------------------- print-layer purity
@pytest.mark.parametrize("dpi", [300, 203])
@pytest.mark.parametrize("key", ["ink", "peek", "cf"])
def test_print_layer_purity(key, dpi):
    job = lg.build(key, **PLACEHOLDER_ARGS[key], dpi=dpi)
    page = job.items[0].print_page
    assert hexes(lg.print_render_rgb(page, dpi)) <= APPROVED_PRINT_COLOURS
    assert not page.get_images()
    bm = lg.print_bitmap(page, dpi)
    assert bm.size == (round(288 * dpi / 72), round(432 * dpi / 72))
    assert bm.mode == "1"
    assert set(np.unique(np.asarray(bm.convert("L")))) <= {0, 255}


# ---------------------------------------------------------------- QR
@pytest.mark.parametrize("dpi", [300, 203])
def test_template_qr_decodes(dpi):
    assert decode_qr(lg.print_bitmap(template_page(3), dpi), dpi) == cfg.QR_URL


@pytest.mark.parametrize("dpi,n", [(203, 4), (300, 6)])
def test_qr_snapped_modules(dpi, n):
    job = lg.build("ink", "IS-4095", date=D, dpi=dpi)
    assert job.dpi == dpi and job.qr_dots_per_module == n
    matrix = lg._template_qr_matrix()
    N = len(matrix)
    got_n, left, top = lg.qr_placement(N, dpi)
    assert got_n == n
    s = dpi / 72
    x0, y0, x1, y1 = cfg.QR_BBOX
    assert left >= x0 * s and top >= y0 * s and left + N * n <= x1 * s and top + N * n <= y1 * s
    a = ~np.asarray(lg.print_bitmap(job.items[0].print_page, dpi))  # True = black
    code = a[top:top + N * n, left:left + N * n]
    for r in range(N):
        for c in range(N):
            block = code[r * n:(r + 1) * n, c * n:(c + 1) * n]
            assert block.all() if matrix[r][c] else not block.any(), (r, c)
    # nothing printed in the ring just outside the code (quiet zone stays white)
    assert not a[top - 2:top, left:left + N * n].any() and not a[top + N * n:top + N * n + 2, left:left + N * n].any()
    assert not a[top:top + N * n, left - 2:left].any() and not a[top:top + N * n, left + N * n:left + N * n + 2].any()
    assert decode_qr(lg.print_bitmap(job.items[0].print_page, dpi), dpi) == cfg.QR_URL
    # COLOR page gets the same snapped code
    assert decode_qr(lg.print_bitmap(job.items[0].color_page, dpi), dpi) == cfg.QR_URL


def test_dynamic_qr_path(monkeypatch):
    payload = "https://impossible-objects.com/?sn=IS-4095"
    monkeypatch.setattr(lg, "DYNAMIC_QR", True)
    monkeypatch.setattr(lg, "qr_payload", lambda t, f: f"https://impossible-objects.com/?sn={f['serial']}")
    job = lg.build("ink", "IS-4095", 2, date=D)
    assert job.qr_dots_per_module >= cfg.QR_MIN_DOTS_PER_MODULE
    assert job.dpi == 300
    assert decode_qr(lg.print_bitmap(job.items[0].print_page, job.dpi), job.dpi) == payload
    assert decode_qr(lg.print_bitmap(job.items[1].print_page, job.dpi), job.dpi).endswith("IS-4096")
    monkeypatch.setattr(lg, "qr_payload", lambda t, f: "x" * 600)
    with pytest.raises(ValueError, match="QR content is too long"):
        lg.build("ink", "IS-4095", date=D)


def test_dynamic_qr_off_by_default():
    assert lg.DYNAMIC_QR is False and lg.qr_payload("ink", {"serial": "IS-4095"}) is None


# ---------------------------------------------------------------- redaction safety
@pytest.mark.parametrize("key,args", [("ink", dict(start="IS-1234", date=dt.date(2027, 1, 1))),
                                      ("peek", dict(start="PM-1", date=dt.date(2027, 1, 1))),
                                      ("cf", dict(start="7000", batch="B9", roll_id="Test"))])
def test_redaction_safety(key, args):
    lt = cfg.LABEL_TYPES[key]
    job = lg.build(key, **args)
    qr = fitz.Rect(cfg.QR_BBOX) + (-0.5, -0.5, 0.5, 0.5)
    for page, tindex in ((job.items[0].print_page, lt.print_page), (job.items[0].color_page, lt.color_page)):
        tpl = template_page(tindex)
        keep = lambda p: sorted((d["type"], tuple(round(v, 2) for v in d["rect"]), d.get("width"))
                                for d in p.get_drawings() if not qr.contains(d["rect"]))
        assert keep(page) == keep(tpl)  # every rule and the black box survive, unchanged
        text = page.get_text()
        for f in lt.fields:
            assert f.placeholder not in text
        assert len(page.get_images()) == len(tpl.get_images())


def test_aa_level_restored():
    fitz.TOOLS.set_aa_level(5)
    try:
        before = fitz.TOOLS.show_aa_level()
        lg.print_bitmap(template_page(3), 203)
        assert fitz.TOOLS.show_aa_level() == before
    finally:
        fitz.TOOLS.set_aa_level(8)


def test_cli(tmp_path):
    out = tmp_path / "cf.pdf"
    assert lg.main(["--type", "cf", "--start", "FR-5001-1600", "--serials", "2", "--per", "2",
                    "--batch", "A4-07-01", "--roll", "Engineering", "--out", str(out)]) == 0
    assert fitz.open(out).page_count == 4
    assert lg.main(["--type", "ink", "--start", "PM-1", "--out", str(tmp_path / "bad.pdf")]) == 2


def test_default_dpi_is_printer_dpi():
    # Zebra ZD4A043 = 300 dpi printhead (DECISIONS 5.9)
    assert cfg.PRINTER_DPI == 300 and lg.DEFAULT_DPI == 300
    job = lg.build("ink", "IS-4095", date=D)
    assert job.dpi == 300 and job.qr_dots_per_module == 6
    assert lg.print_bitmap(job.items[0].print_page).size == (1200, 1800)


def test_cf_suffix_is_fixed():
    # Carbon Fiber: only the middle number changes; the operator types just the digits (DECISIONS 10)
    assert cfg.LABEL_TYPES["cf"].serial_suffix == "1600"
    assert lg.serial_range("cf", "5001", 3)[0] == ["FR-5001-1600", "FR-5002-1600", "FR-5003-1600"]
    assert lg.serial_range("cf", "9999", 2)[0] == ["FR-9999-1600", "FR-10000-1600"]
    with pytest.raises(lg.FieldError, match="always end in -1600"):
        lg.parse_serial("cf", "FR-5001-1700")
    job = lg.build("cf", "5001", batch="A4-07-01", roll_id="Engineering")
    assert job.items[0].serial == "FR-5001-1600" and "FR-5001-1600" in job.items[0].print_page.get_text()


# ---------------------------------------------------------------- monochrome templates (DECISIONS 11)
MONO_ARGS = {
    "ink": dict(start="IS-1234", date=dt.date(2027, 1, 2)),
    "peek": dict(start="PM-77", date=dt.date(2027, 1, 2)),
    "cf": dict(start="7000", batch="B9", roll_id="Test roll"),
}


@pytest.mark.parametrize("key", ["ink", "peek", "cf"])
def test_mono_build(key):
    lt = cfg.LABEL_TYPES[key]
    job = lg.build(key, serial_count=2, **MONO_ARGS[key], template="mono")
    assert job.template == "mono" and job.params["template"] == "mono"
    tpl = lg._template("mono")[lt.mono_page]
    page = job.items[0].print_page
    # the whole monochrome page is printed: its logo images are on the print page
    assert len(page.get_images()) == len(tpl.get_images()) == 2
    text = page.get_text()
    for f in lt.fields:
        assert f.placeholder not in text
    assert job.items[0].serial in text
    # values sit exactly at the field origins
    spans = [s for b in page.get_text("dict")["blocks"] if b["type"] == 0 for l in b["lines"] for s in l["spans"]]
    for f in lt.fields:
        v = job.items[0].values[f.key]
        s = next(s for s in spans if s["text"].strip() == v)
        assert abs(s["origin"][0] - f.origin[0]) < 0.01 and abs(s["origin"][1] - f.origin[1]) < 0.01
    # every rule survives; the template QR is replaced by the snapped one
    qr = fitz.Rect(cfg.QR_BBOX) + (-0.5, -0.5, 0.5, 0.5)
    keep = lambda p: sorted((d["type"], tuple(round(v, 2) for v in d["rect"])) for d in p.get_drawings()
                            if not qr.contains(d["rect"]))
    assert keep(page) == keep(tpl)
    assert decode_qr(lg.print_bitmap(page, 300), 300) == cfg.QR_URL
    # the black title rule (yellow on the colour stock) prints
    black = ~np.asarray(lg.print_bitmap(page, 300))
    assert black[round(42.62 * 300 / 72), 600]
    name = lg.default_filename(job)
    assert name.endswith("_x1_mono.pdf") and lg.default_filename(job, with_artwork=True) == name


def test_mono_alignment_and_rebuild_keep_template():
    a = lg.alignment_job("peek", 300, "mono")
    assert a.template == "mono" and lg.rebuild(a, 203).template == "mono"
    j = lg.build("cf", "5001", batch="A4", roll_id="R", template="mono")
    assert lg.rebuild(j, 203).template == "mono"


def test_unknown_template_refused():
    with pytest.raises(ValueError, match="Unknown template"):
        lg.build("ink", "IS-4095", date=D, template="sepia")


def test_print_threshold_keeps_template_blacks():
    # every colour the colour-template print layer uses still prints solid black (DECISIONS 2.4, 11.3)
    page = lg.build("cf", **PLACEHOLDER_ARGS["cf"]).items[0].print_page
    rgb = lg.print_render_rgb(page, 300)
    black = ~np.asarray(lg.print_bitmap(page, 300))
    nonwhite = (rgb != 255).any(axis=2)
    assert np.array_equal(black, nonwhite)


def test_cli_mono(tmp_path):
    out = tmp_path / "m.pdf"
    assert lg.main(["--type", "ink", "--start", "4095", "--template", "mono", "--out", str(out)]) == 0
    assert len(fitz.open(out)[0].get_images()) == 2


def test_mono_logo_is_full_resolution():
    # DECISIONS 13: InDesign's export downsampled the outline logo to 100 px and its round edges
    # flattened against the canvas; tools/fix_mono_logo.py puts the 1444 px artwork back.
    doc = lg._template("mono")
    for page in doc:
        sizes = sorted(im[2] for im in page.get_images(full=True))
        assert sizes[-1] >= 1000, f"page {page.number}: logo is only {sizes[-1]} px; run tools/fix_mono_logo.py"
