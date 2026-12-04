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
    x0, y0, x1, y1 = (int(v * s) for v in cfg.QR_AREA)
    crop = a[y0 - 1:y1 + 2, x0 - 1:x1 + 2]  # the code only (nearby text can confuse the detector)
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


@pytest.mark.parametrize("count", [0, 11, 101, 2.0, True, "3"])
def test_serial_count_limits(count):
    with pytest.raises(lg.FieldError):
        lg.serial_range("ink", "IS-4095", count)


@pytest.mark.parametrize("per", [0, 7, 11, 2.5, None])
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
    values = values[0]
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
        lg.build("cf", "FR-5001-1600", batch="A4-07-01", roll_id="Engineering trial roll for customer XYZ")
    assert e.value.field == "roll_id"


def test_free_text_cap_41_chars():
    with pytest.raises(lg.FieldError, match="at most 40 characters") as e:
        lg.validate("cf", "FR-5001-1600", batch="A4-07-01", roll_id="i" * 41)
    assert e.value.field == "roll_id"


# ---------------------------------------------------------------- batch format and roll IDs (DECISIONS 16)
@pytest.mark.parametrize("text", ["A4-07-01", "a4-07-01", " A4 07 01 ", "a40701", "A4--07-01"])
def test_batch_forms(text):
    assert lg.clean_batch(text) == "A4-07-01"


@pytest.mark.parametrize("text,msg", [("", "Enter the Batch"), (" - ", "Enter the Batch"),
                                      ("A4", "3 pairs"), ("A4-07-011", "3 pairs"), ("A4-07-0!", "3 pairs"),
                                      ("A4-07-0É", "3 pairs")])
def test_batch_refused(text, msg):
    with pytest.raises(lg.FieldError, match=msg) as e:
        lg.validate("cf", "5001", batch=text, roll_id="R")
    assert e.value.field == "batch"


def test_roll_id_per_serial(tmp_path):
    rolls = ["R-101", "Engineering", "Trial 7"]
    serials, values, _ = lg.validate("cf", "5001", 3, batch="b1-02-03", roll_id=[" R-101 ", "Engineering", "Trial 7"])
    assert [v["roll_id"] for v in values] == rolls and [v["serial"] for v in values] == serials
    assert all(v["batch"] == "B1-02-03" for v in values)
    job = lg.build("cf", "5001", 3, 2, batch="B1-02-03", roll_id=rolls)
    for item, roll in zip(job.items, rolls):
        assert item.values["roll_id"] == roll and roll in item.print_page.get_text()
    assert lg.rebuild(job, 203).params["roll_id"] == rolls
    # one string is used for every S/N (CLI, alignment)
    assert {v["roll_id"] for v in lg.validate("cf", "5001", 2, batch="A4-07-01", roll_id="X")[1]} == {"X"}
    with pytest.raises(lg.FieldError, match="one Roll ID for each S/N") as e:
        lg.validate("cf", "5001", 3, batch="A4-07-01", roll_id=["a", "b"])
    assert e.value.field == "roll_id"


@pytest.mark.parametrize("bad,match", [("", "Enter the Roll ID"), ("Roll ✓", "can't print"),
                                       ("Engineering trial roll for customer XYZ", "Too long")])
def test_roll_id_error_names_the_row(bad, match):
    with pytest.raises(lg.FieldError, match=match) as e:
        lg.validate("cf", "5001", 3, batch="A4-07-01", roll_id=["ok", bad, "ok"])
    assert e.value.field == "roll_id" and e.value.index == 1


@pytest.mark.parametrize("text,char", [("Roll ✓", "✓"), ("日本", "日"), ("A\tB", "U+0009")])
def test_missing_glyph_rejected(text, char):
    with pytest.raises(lg.FieldError, match="can't print") as e:
        lg.validate("cf", "FR-5001-1600", batch="A4-07-01", roll_id=text)
    assert char in str(e.value)


def test_free_text_required_and_stripped():
    with pytest.raises(lg.FieldError, match="Enter the Batch"):
        lg.validate("cf", "FR-5001-1600", batch="   ", roll_id="x")
    _, values, _ = lg.validate("cf", "FR-5001-1600", batch="  a4-07-01 ", roll_id=" Engineering ")
    assert values[0]["batch"] == "A4-07-01" and values[0]["roll_id"] == "Engineering"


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


@pytest.mark.parametrize("key,dpi,n", [("ink", 203, 3), ("ink", 300, 5), ("cf", 203, 2), ("cf", 300, 4),
                                         ("peek", 300, 4)])
def test_qr_snapped_modules(key, dpi, n):
    job = lg.build(key, **PLACEHOLDER_ARGS[key], dpi=dpi)
    assert job.dpi == dpi and job.qr_dots_per_module == n
    payload = lg.qr_payload(key, job.items[0].values)
    matrix = lg.encode_qr(payload)
    N = len(matrix)
    got_n, left, top = lg.qr_placement(N, dpi)
    assert got_n == n
    s = dpi / 72
    x0, y0, x1, y1 = cfg.QR_AREA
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
    assert decode_qr(lg.print_bitmap(job.items[0].print_page, dpi), dpi) == payload
    # COLOR page gets the same snapped code
    assert decode_qr(lg.print_bitmap(job.items[0].color_page, dpi), dpi) == payload
    # DECISIONS 17: flush with the template QR's right edge, centred top to bottom
    assert left + N * n == math.floor(x1 * s + 1e-6)
    assert abs((top + N * n / 2) - (y0 + y1) / 2 * s) <= 1


def test_qr_area_is_the_enlarged_box_and_clear():
    # Adam, 2 Dec 2026: 2 mm larger at top and bottom, 4 mm on the left, right edge unchanged
    mm = 72 / 25.4
    bx0, by0, bx1, by1 = cfg.QR_BBOX
    assert cfg.QR_AREA == pytest.approx((bx0 - 4 * mm, by0 - 2 * mm, bx1, by1 + 2 * mm))
    area = fitz.Rect(cfg.QR_AREA)
    old = fitz.Rect(cfg.QR_BBOX) + (-0.5, -0.5, 0.5, 0.5)
    for variant, pages in (("color", range(6)), ("mono", range(3))):
        for i in pages:
            p = lg._template(variant)[i]
            assert not [d for d in p.get_drawings() if d["rect"].intersects(area) and not old.contains(d["rect"])]
            assert not [b for b in p.get_text("blocks") if fitz.Rect(b[:4]).intersects(area)]
            assert not [r for im in p.get_images(full=True) for r in p.get_image_rects(im[0]) if r.intersects(area)]
    for key in ("ink2_int", "ink2_ext", "peek2_int", "peek2_ext"):  # CBAM 2, DECISIONS 19 and 21
        doc, idx, _ = lg.template_pages(key, "mono")
        p = doc[idx]
        assert not [d for d in p.get_drawings() if d["rect"].intersects(area) and not old.contains(d["rect"])]
        assert not [b for b in p.get_text("blocks") if fitz.Rect(b[:4]).intersects(area)]
        assert not [r for im in p.get_images(full=True) for r in p.get_image_rects(im[0]) if r.intersects(area)]


QR_EXPECTED = {
    "cf": {"Product Name": "CBAM Carbon Fiber", "S/N": "FR-5001-1600", "Batch": "A4-07-01", "Roll ID": "R-101",
           "Grammage": "17 g/m2", "Dimensions": "0.513 W x 1600 L (m)", "Type": "Non-Woven Veil"},
    "ink": {"Product Name": "CBAM INK", "S/N": "IS-4095", "Manufacture Date": "6/18/2026",
            "Product ID": "IO-001-039C", "Ink Volume": "8 L"},
    "peek": {"Product Name": "CBAM PEEK", "S/N": "PM-5087", "Manufacture Date": "6/18/2026",
             "Product ID": "IO-017-0002B", "Net. Weight": "23 KG"},
}


@pytest.mark.parametrize("template", ["color", "mono"])
def test_qr_holds_label_json_per_serial(template):
    # DECISIONS 16: each S/N's QR is a JSON object of the label's main information, in label order
    args = {"cf": dict(start="5001", batch="a4-07-01", roll_id=["R-101", "Trial Roll 07"]),
            "ink": dict(start="IS-4095", date=D), "peek": dict(start="PM-5087", date=D)}
    for key, a in args.items():
        job = lg.build(key, serial_count=2, **a, template=template)
        got = [json.loads(decode_qr(lg.print_bitmap(i.print_page, 300), 300)) for i in job.items]
        assert got[0] == QR_EXPECTED[key] and list(got[0]) == list(QR_EXPECTED[key])  # key order too
        assert got[1]["S/N"] == job.items[1].serial and got[1]["S/N"] != got[0]["S/N"]
        if key == "cf":
            assert got[1]["Roll ID"] == "Trial Roll 07"
        assert lg.qr_payload(key, job.items[0].values) == json.dumps(QR_EXPECTED[key], separators=(",", ":"))


@pytest.mark.parametrize("key", ["ink", "peek", "cf"])
@pytest.mark.parametrize("template", ["color", "mono"])
def test_qr_fixed_values_are_the_labels_own(key, template):
    # Every fixed QR value is printed on that template, above "Details" (nothing from Details or below)
    lt = cfg.LABEL_TYPES[key]
    page = lg._template(template)[lt.color_page if template == "color" else lt.mono_page]
    blocks = page.get_text("blocks")
    details_y = next(b[1] for b in blocks if b[4].strip() == "Details")
    above = " ".join(b[4] for b in blocks if b[1] < details_y)
    for json_key, fkey, fixed in lt.qr_info:
        if fkey is None:
            assert fixed in above, (json_key, fixed)
        else:
            assert fkey in lt.field_keys
        if json_key != "Product Name":
            assert json_key in above  # the key is the label's own heading
    assert lt.qr_info[0][0] == "Product Name" and blocks  # product name = the label heading


def test_qr_too_long_refused(monkeypatch):
    monkeypatch.setattr(lg, "qr_payload", lambda t, f: "x" * 600)
    with pytest.raises(ValueError, match="QR content is too long"):
        lg.build("ink", "IS-4095", date=D)


def test_qr_minimum_module_is_physical():
    # 0.25 mm: 3 dots at 300 dpi, 2 at 203 dpi (DECISIONS 16)
    assert lg.qr_min_dots(300) == 3 and lg.qr_min_dots(203) == 2 and lg.qr_min_dots(600) == 6


def test_static_qr_switch(monkeypatch):
    # DYNAMIC_QR = False puts the template's own website QR back
    monkeypatch.setattr(lg, "DYNAMIC_QR", False)
    job = lg.build("ink", "IS-4095", date=D)
    assert job.qr_dots_per_module == 6
    assert decode_qr(lg.print_bitmap(job.items[0].print_page, 300), 300) == cfg.QR_URL


# ---------------------------------------------------------------- redaction safety
@pytest.mark.parametrize("key,args", [("ink", dict(start="IS-1234", date=dt.date(2027, 1, 1))),
                                      ("peek", dict(start="PM-1", date=dt.date(2027, 1, 1))),
                                      ("cf", dict(start="7000", batch="B9-00-01", roll_id="Test"))])
def test_redaction_safety(key, args):
    lt = cfg.LABEL_TYPES[key]
    job = lg.build(key, **args)
    qr = fitz.Rect(cfg.QR_AREA) + (-0.5, -0.5, 0.5, 0.5)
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
    out2 = tmp_path / "cf2.pdf"
    assert lg.main(["--type", "cf", "--start", "5001", "--serials", "2", "--batch", "A40701",
                    "--roll", "R-1", "R-2", "--out", str(out2)]) == 0
    assert ["R-1" in p.get_text() for p in fitz.open(out2)] == [True, False]
    assert lg.main(["--type", "ink", "--start", "PM-1", "--out", str(tmp_path / "bad.pdf")]) == 2


def test_default_dpi_is_printer_dpi():
    # Zebra ZD4A043 = 300 dpi printhead (DECISIONS 5.9)
    assert cfg.PRINTER_DPI == 300 and lg.DEFAULT_DPI == 300
    job = lg.build("ink", "IS-4095", date=D)
    assert job.dpi == 300 and job.qr_dots_per_module == 5  # JSON QR, 45 modules in the 230-dot area (DECISIONS 17)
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
    "cf": dict(start="7000", batch="B9-00-01", roll_id="Test roll"),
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
    qr = fitz.Rect(cfg.QR_AREA) + (-0.5, -0.5, 0.5, 0.5)
    keep = lambda p: sorted((d["type"], tuple(round(v, 2) for v in d["rect"])) for d in p.get_drawings()
                            if not qr.contains(d["rect"]))
    assert keep(page) == keep(tpl)
    assert json.loads(decode_qr(lg.print_bitmap(page, 300), 300))["S/N"] == job.items[0].serial
    # the black title rule (yellow on the colour stock) prints
    black = ~np.asarray(lg.print_bitmap(page, 300))
    assert black[round(42.62 * 300 / 72), 600]
    name = lg.default_filename(job)
    assert name.endswith("_x1_mono.pdf") and lg.default_filename(job, with_artwork=True) == name


def test_mono_alignment_and_rebuild_keep_template():
    a = lg.alignment_job("peek", 300, "mono")
    assert a.template == "mono" and lg.rebuild(a, 203).template == "mono"
    j = lg.build("cf", "5001", batch="A4-07-01", roll_id="R", template="mono")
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
    for doc in [lg._template("mono")] + [lg._pdf(cfg.LABEL_TYPES[k].mono_pdf)
                                         for k in ("ink2_int", "ink2_ext", "peek2_int", "peek2_ext")]:
        for page in doc:
            sizes = sorted(im[2] for im in page.get_images(full=True))
            assert sizes[-1] >= 1000, f"page {page.number}: logo is only {sizes[-1]} px; run tools/fix_mono_logo.py"


# ---------------------------------------------------------------- CBAM 2 Ink (DECISIONS 19)
def test_cbam2_internal_bag_ids_count_up_one_label_each():
    job = lg.build("ink2_int", "7", serial_count=3, date=D, template="mono")
    assert [i.serial for i in job.items] == ["BC007", "BC008", "BC009"]
    assert all(i.copies == 1 for i in job.items) and job.total_labels == 3
    assert lg.serial_range("ink2_int", "BC010", 2)[0] == ["BC010", "BC011"]  # with the prefix also fine
    assert lg.serial_range("ink2_int", "998", 2)[0] == ["BC998", "BC999"]
    with pytest.raises(lg.FieldError, match="past 999"):
        lg.serial_range("ink2_int", "999", 2)
    with pytest.raises(lg.FieldError, match="always 1 per Bag ID"):
        lg.validate("ink2_int", "001", 1, 2, date=D)
    with pytest.raises(lg.FieldError, match="Type the 3 digits, for example 001 .it prints as BC001."):
        lg.parse_serial("ink2_int", "abc")
    with pytest.raises(lg.FieldError, match="Bag IDs start with BC"):
        lg.parse_serial("ink2_int", "IS-001")


def test_cbam2_external_ink_mix_ids_and_labels_per_id():
    job = lg.build("ink2_ext", "0001", serial_count=2, labels_per_serial=3, date=D, template="mono")
    assert [i.serial for i in job.items] == ["IS-0001", "IS-0002"] and job.total_labels == 6
    assert lg.serial_range("ink2_ext", "IS-0012", 1)[0] == ["IS-0012"]
    assert lg.serial_range("ink2_ext", "12", 1)[0] == ["IS-0012"]
    with pytest.raises(lg.FieldError, match="Number of Ink Mix IDs"):
        lg.validate("ink2_ext", "0001", 0, 1, date=D)


def test_cbam2_peek_internal_jug_ids():
    # DECISIONS 21: J-PE-SV-001.., the prefix itself has hyphens; one label per jug, at most 999
    job = lg.build("peek2_int", "7", serial_count=3, date=D, template="mono")
    assert [i.serial for i in job.items] == ["J-PE-SV-007", "J-PE-SV-008", "J-PE-SV-009"]
    assert all(i.copies == 1 for i in job.items)
    for typed in ("10", "010", "J-PE-SV-010", "j-pe-sv-010", "JPESV010", "J PE SV 010"):
        assert lg.serial_range("peek2_int", typed, 2)[0] == ["J-PE-SV-010", "J-PE-SV-011"], typed
    with pytest.raises(lg.FieldError, match="past 999"):
        lg.serial_range("peek2_int", "999", 2)
    with pytest.raises(lg.FieldError, match="always 1 per Jug ID"):
        lg.validate("peek2_int", "001", 1, 2, date=D)
    with pytest.raises(lg.FieldError, match="Jug IDs start with J-PE-SV"):
        lg.parse_serial("peek2_int", "PM-001")
    with pytest.raises(lg.FieldError, match=r"for example 001 \(it prints as J-PE-SV-001\)"):
        lg.parse_serial("peek2_int", "jug")
    # other prefixes keep working the same (no hyphen inside them)
    assert lg.serial_range("ink", "IS-4095", 1)[0] == ["IS-4095"]
    assert lg.serial_range("ink2_int", "BC007", 1)[0] == ["BC007"]


def test_cbam2_peek_external_serials_and_labels_per_id():
    job = lg.build("peek2_ext", "0001", serial_count=2, labels_per_serial=3, date=D, template="mono")
    assert [i.serial for i in job.items] == ["PM-0001", "PM-0002"] and job.total_labels == 6
    assert lg.serial_range("peek2_ext", "PM-0012", 1)[0] == ["PM-0012"]
    assert lg.serial_range("peek2_ext", "12", 1)[0] == ["PM-0012"]
    with pytest.raises(lg.FieldError, match="start with PM"):
        lg.parse_serial("peek2_ext", "IS-0001")


CBAM2_KEYS = ["ink2_int", "ink2_ext", "peek2_int", "peek2_ext"]


@pytest.mark.parametrize("key", CBAM2_KEYS)
def test_cbam2_is_monochrome_only(key):
    with pytest.raises(ValueError, match="monochrome only"):
        lg.build(key, "1", date=D, template="color")
    doc, pi, ci = lg.template_pages(key, "mono")
    assert len(doc) == 1 and pi == ci == 0


CBAM2_QR = {  # the ID is filled in per label
    "ink2_int": {"Product Name": "CBAM 2 INK", "Bag ID": "", "Manufacture Date": "6/18/2026",
                 "Product ID": "IN-2058-1", "Ink Volume": "1 L"},
    "ink2_ext": {"Product Name": "CBAM 2 INK", "Ink Mix": "", "Manufacture Date": "6/18/2026",
                 "Product ID": "IN-2058-1", "Ink Volume": "1 L"},
    "peek2_int": {"Product Name": "CBAM 2 PEEK", "Jug ID": "", "Manufacture Date": "6/18/2026",
                  "Product ID": "PW-2049-1", "Net. Weight": "1.5 KG"},
    "peek2_ext": {"Product Name": "CBAM 2 PEEK", "S/N": "", "Manufacture Date": "6/18/2026",
                  "Product ID": "PW-2049-1", "Net. Weight": "1.5 KG"},
}


@pytest.mark.parametrize("key", CBAM2_KEYS)
def test_cbam2_fields_and_qr(key):
    job = lg.build(key, "7", serial_count=2, date=D, template="mono")
    for n, item in enumerate(job.items):
        got = json.loads(decode_qr(lg.print_bitmap(item.print_page, 300), 300))
        want = dict(CBAM2_QR[key])
        idkey = list(want)[1]
        want[idkey] = item.serial
        assert got == want and list(got) == list(want)
    # the placeholders are replaced, the values sit where the placeholders were
    text = job.items[0].print_page.get_text()
    assert "6/18/2026" in text and job.items[0].serial in text
    assert cfg.LABEL_TYPES[key].field("serial").placeholder not in text
    # every fixed QR value is printed on the template above "Details"
    lt = cfg.LABEL_TYPES[key]
    page = lg._pdf(lt.mono_pdf)[0]
    blocks = page.get_text("blocks")
    details_y = next(b[1] for b in blocks if b[4].strip() == "Details")
    above = " ".join(b[4] for b in blocks if b[1] < details_y)
    for json_key, fkey, fixed in lt.qr_info:
        assert (fixed in above) if fkey is None else (fkey in lt.field_keys)
        if json_key != "Product Name":
            assert json_key in above


def _ghs_region(bitmap_or_rgb, dpi):
    s = dpi / 72
    x0, y0, x1, y1 = (int(round(v * s)) for v in cfg.GHS_RECT)
    return np.asarray(bitmap_or_rgb)[y0:y1, x0:x1]


@pytest.mark.parametrize("dpi", [300, 203])
def test_ghs_text_on_mono_ink_prints_grey(dpi):
    # "PLACE GHS STICKER HERE" in lighter grey on every monochrome Ink label (CBAM 25 added by the
    # engine, CBAM 2 from its template); grey prints as every other dot.
    for key, start in (("ink", "IS-4095"), ("ink2_int", "1"), ("ink2_ext", "1")):
        page = lg.build(key, start, date=D, template="mono", dpi=dpi).items[0].print_page
        assert "PLACE GHS" in page.get_text() and "STICKER HERE" in page.get_text()
        region = _ghs_region(lg.print_bitmap(page, dpi).convert("L"), dpi)
        black = region < 128
        assert black.sum() > 50
        ys, xs = np.nonzero(black)
        # dithered: no two black dots side by side (a checkerboard)
        assert ((ys + xs) % 2 == 1).all() or ((ys + xs) % 2 == 0).all()


def test_ghs_text_not_on_colour_or_other_labels():
    page = lg.build("ink", "IS-4095", date=D, template="color").items[0].print_page
    assert "PLACE GHS" not in page.get_text()
    for key, a in (("peek", dict(start="PM-5087", date=D)), ("cf", PLACEHOLDER_ARGS["cf"]),
                   ("peek2_int", dict(start="1", date=D)), ("peek2_ext", dict(start="1", date=D))):
        page = lg.build(key, template="mono", **a).items[0].print_page
        assert "PLACE GHS" not in page.get_text()
        # black art in the GHS area (the PEEK / CF box) is not thinned by the grey dither
        rgb = lg.print_render_rgb(page, 300).astype(int)
        lum = (rgb[..., 0] * 299 + rgb[..., 1] * 587 + rgb[..., 2] * 114) // 1000
        want = lum >= lg.PRINT_THRESHOLD
        assert (np.asarray(lg.print_bitmap(page, 300)) == want).all()


def test_ghs_text_matches_the_cbam2_template():
    # the engine's lines on CBAM 25 sit where the CBAM 2 template has them, same size and colour
    eng = lg.build("ink", "IS-4095", date=D, template="mono").items[0].print_page
    tpl = lg._pdf(cfg.LABEL_TYPES["ink2_int"].mono_pdf)[0]

    def spans(p):
        return sorted((round(s["bbox"][0], 0), round(s["origin"][1], 1), s["text"].strip(), round(s["size"], 1),
                       "%06x" % s["color"])
                      for b in p.get_text("dict")["blocks"] for l in b.get("lines", ()) for s in l["spans"]
                      if s["text"].strip() in ("PLACE GHS", "STICKER HERE"))
    e, t = spans(eng), spans(tpl)
    assert [x[2:] for x in e] == [x[2:] for x in t]
    for a, b in zip(e, t):
        assert abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 0.2
