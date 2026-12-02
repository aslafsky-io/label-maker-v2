"""Printing tests without the Zebra. Nothing here sends to a real printer: ZPL goes to a fake
sender, and the driver fallback prints to "Microsoft Print to PDF" with an output file."""
import binascii
import datetime as dt
import os
from pathlib import Path

import numpy as np
import pymupdf as fitz
import pytest

import labelgen as lg
import zebra

D = dt.date(2026, 6, 18)
CF = dict(start="FR-5001-1600", batch="A4-07-01", roll_id="Engineering")
PDF_PRINTER = "Microsoft Print to PDF"


def shifted(black, dx, dy):
    """Independent reference for the offset: move content by (dx, dy), white fill, crop."""
    h, w = black.shape
    out = np.zeros_like(black)
    ys, xs = np.nonzero(black)
    keep = (xs + dx >= 0) & (xs + dx < w) & (ys + dy >= 0) & (ys + dy < h)
    out[ys[keep] + dy, xs[keep] + dx] = True
    return out


def test_crc_is_ccitt_xmodem():
    # CRC-16/XMODEM check value (poly 0x1021, init 0): "123456789" -> 0x31C3
    assert zebra.crc16_ccitt(b"123456789") == "31C3"
    assert binascii.crc_hqx(b"123456789", 0) == 0x31C3


@pytest.mark.parametrize("dpi", [300, 203])
@pytest.mark.parametrize("dx,dy", [(0, 0), (7, 5), (-9, -4), (100, -100), (-100, 100)])
@pytest.mark.parametrize("compression", ["z64", "hex"])
def test_zpl_round_trip_pixel_exact(dpi, dx, dy, compression):
    job = lg.build("cf", **CF, dpi=dpi)
    page = job.items[0].print_page
    ref = ~np.asarray(lg.print_bitmap(page, dpi))  # True = black
    black = zebra.label_bitmap(page, dpi, dx, dy)
    assert np.array_equal(black, shifted(ref, dx, dy))
    zpl = zebra.zpl_label(black, 3, compression)
    (img, copies), = zebra.decode_zpl(zpl)
    assert copies == 3 and img.shape == ref.shape
    assert np.array_equal(img, black)  # every dot, at 300 and 203 dpi
    w = ref.shape[1]
    assert f"^PW{w}^LL{ref.shape[0]}" in zpl and f",{-(-w // 8)}," in zpl  # bytes per row


def test_rotate_180():
    job = lg.build("ink", "IS-4095", date=D, dpi=300)
    a = zebra.label_bitmap(job.items[0].print_page, 300, 5, -3)
    r = zebra.label_bitmap(job.items[0].print_page, 300, 5, -3, rotate_180=True)
    assert np.array_equal(r, a[::-1, ::-1])


@pytest.mark.parametrize("bad", [101, -101, 2.5, True, "3"])
def test_offset_limits(bad):
    job = lg.build("ink", "IS-4095", date=D)
    with pytest.raises(ValueError):
        zebra.label_bitmap(job.items[0].print_page, 300, bad, 0)


def test_zpl_job_whitelist_and_sample_file():
    job = lg.build("cf", serial_count=2, labels_per_serial=2, **CF, dpi=300)
    zpl = zebra.zpl_job(job)
    cmds = zebra.zpl_commands(zpl)
    assert set(cmds) <= set(zebra.ALLOWED_ZPL), set(cmds) - set(zebra.ALLOWED_ZPL)
    assert "~" not in zpl
    for forbidden in ("^JU", "^MD", "~SD", "^PR", "^MN", "^MT", "^JS", "~JC", "^MM", "^LH", "^PO"):
        assert forbidden not in zpl
    assert cmds.count("^XA") == 2 and cmds.count("^XZ") == 2
    decoded = zebra.decode_zpl(zpl)
    assert [c for _, c in decoded] == [2, 2]
    for (img, _), item in zip(decoded, job.items):
        assert np.array_equal(img, ~np.asarray(lg.print_bitmap(item.print_page, 300)))
    out = Path("output/sample.zpl")
    out.parent.mkdir(exist_ok=True)
    out.write_text(zpl, encoding="ascii")
    assert out.stat().st_size > 1000


def test_print_zpl_uses_sender_once():
    sent = []
    job = lg.build("ink", "IS-4095", 3, 2, date=D)
    nbytes, labels = zebra.print_zpl(job, "Fake ZD421", sender=lambda p, d, n: sent.append((p, d, n)))
    assert labels == 6 and len(sent) == 1  # the whole job is one RAW job
    printer, data, name = sent[0]
    assert printer == "Fake ZD421" and data.startswith(b"^XA") and len(data) == nbytes
    assert data.count(b"^XA") == 3


def test_default_printer_prefers_zebra():
    assert zebra.default_printer(["HP LaserJet", "ZDesigner ZD421-300dpi ZPL", "PDF"]) == "ZDesigner ZD421-300dpi ZPL"
    assert zebra.default_printer(["HP", "Zebra Label"]) == "Zebra Label"
    assert zebra.is_zebra("ZDesigner ZD421-300dpi ZPL", "") and not zebra.is_zebra(PDF_PRINTER, "Microsoft Print To PDF")


def test_alignment_job_has_frame_and_crosshairs():
    job = lg.alignment_job("cf", 300)
    assert job.kind == "alignment" and job.total_labels == 1
    black = ~np.asarray(lg.print_bitmap(job.items[0].print_page, 300))
    inset = round(lg.ALIGN_FRAME_INSET_PT * 300 / 72)  # 1 mm = about 12 dots
    assert black[inset, 600] or black[inset - 1, 600] or black[inset + 1, 600]  # top frame line
    assert black[900, inset] or black[900, inset - 1] or black[900, inset + 1]  # left frame line
    x, y = (round(v * 300 / 72) for v in (18.0, 104.152))  # S/N origin
    assert black[y - 20:y - 10, x - 1:x + 2].any()  # vertical arm of the crosshair above the baseline
    assert lg.rebuild(job, 203).kind == "alignment"


def test_rebuild_at_other_dpi():
    job = lg.build("ink", "IS-4095", 2, 3, date=D, dpi=300)
    r = lg.rebuild(job, 203)
    assert r.dpi == 203 and r.qr_dots_per_module == 3  # JSON QR, 45 modules in the enlarged area (DECISIONS 17)
    assert job.qr_dots_per_module == 5
    assert [(i.serial, i.copies) for i in r.items] == [(i.serial, i.copies) for i in job.items]


pdf_printer = pytest.mark.skipif(
    PDF_PRINTER not in (zebra.list_printers() if os.name == "nt" else []),
    reason="Microsoft Print to PDF is not installed")


@pdf_printer
def test_driver_fallback_against_microsoft_print_to_pdf(tmp_path):
    info = zebra.device_info(PDF_PRINTER)
    assert info.dpi_x == 600 and not info.paper_is_4x6  # Letter: the confirm dialog warns
    job = lg.build("cf", **CF, labels_per_serial=2, dpi=info.dpi_x)
    out = tmp_path / "driver.pdf"
    labels = zebra.print_driver(job, PDF_PRINTER, output_file=str(out))
    assert labels == 2 and out.is_file()
    doc = fitz.open(out)
    assert doc.page_count == 2
    page = doc[0]
    pix = page.get_pixmap(dpi=600, alpha=False, colorspace=fitz.csGRAY)
    got = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w)[:3600, :2400] < 128  # top-left 4 x 6 in
    want = ~np.asarray(lg.print_bitmap(job.items[0].print_page, 600))
    assert got.shape == want.shape == (3600, 2400)  # 4 x 6 in at actual size
    agree = (got == want).mean()
    assert agree > 0.995, agree
    # and against the app's own exported PDF at actual size
    exported = tmp_path / "export.pdf"
    lg.export_pdf(job, str(exported))
    ex = fitz.open(exported)[0]
    assert (round(ex.rect.width), round(ex.rect.height)) == (288, 432)
    ref = ~np.asarray(lg.print_bitmap(ex, 600))
    assert (got == ref).mean() > 0.995


@pytest.mark.parametrize("dpi", [300, 203])
def test_zpl_round_trip_monochrome(dpi):
    job = lg.build("peek", "PM-5087", date=D, dpi=dpi, template="mono")
    zpl = zebra.zpl_job(job, 4, -6)
    (img, copies), = zebra.decode_zpl(zpl)
    assert np.array_equal(img, zebra.label_bitmap(job.items[0].print_page, dpi, 4, -6))
    assert set(zebra.zpl_commands(zpl)) <= set(zebra.ALLOWED_ZPL)
