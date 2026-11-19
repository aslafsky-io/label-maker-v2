"""Printing for the IO Label Maker: ZPL to a Zebra (default) or the Windows driver (fallback).

One renderer only: every printed dot comes from labelgen.print_bitmap() (DECISIONS 5.5). This
module shifts that bitmap by the user's X/Y offset, encodes it as a ZPL ^GF graphic and sends the
whole job as one RAW print job, or draws it 1:1 on a Windows printer DC.

ZPL sent, and nothing else (DECISIONS 7): ^XA ^PW ^LL ^FO ^GF ^FS ^PQ ^XZ. No command that changes
the printer's stored configuration (^JU, darkness, speed, media type, sensors, calibration).
"""
from __future__ import annotations

import base64
import binascii
import math
import re
import zlib
from dataclasses import dataclass

import numpy as np
from PIL import Image

import labelgen as lg

ZEBRA_NAME_HINTS = ("ZD421", "ZDESIGNER", "ZEBRA")
ALLOWED_ZPL = ("^XA", "^PW", "^LL", "^FO", "^GF", "^FS", "^PQ", "^XZ")
OFFSET_LIMIT = 100  # printer dots, either direction
LOGPIXELSX, LOGPIXELSY = 88, 90
PHYSICALWIDTH, PHYSICALHEIGHT, PHYSICALOFFSETX, PHYSICALOFFSETY = 110, 111, 112, 113
LABEL_IN = (4.0, 6.0)


class PrintError(Exception):
    """A print job could not be sent. The message is plain words for the status line."""


# ---------------------------------------------------------------- bitmap preparation
def label_bitmap(page, dpi, offset_x=0, offset_y=0, rotate_180=False):
    """Boolean array (True = black) of one label: print_bitmap() shifted by the offset.

    ^LH and ^FO don't take negative values, so the offset moves the image inside a label-size
    canvas instead: pad one side with white, crop the other. Positive X moves the print right,
    positive Y moves it down, both as you read the label. rotate_180 turns the finished image for
    a roll whose pre-printed art comes out upside down; it is applied after the offset, so the
    offset keeps meaning "as you read the label" either way (DECISIONS 7.3).
    """
    for v in (offset_x, offset_y):
        if isinstance(v, bool) or not isinstance(v, int) or abs(v) > OFFSET_LIMIT:
            raise ValueError(f"Offsets must be whole numbers from -{OFFSET_LIMIT} to {OFFSET_LIMIT} dots.")
    black = ~np.asarray(lg.print_bitmap(page, dpi))  # print_bitmap: True = white
    out = np.zeros_like(black)
    h, w = black.shape
    sx0, dx0 = (0, offset_x) if offset_x >= 0 else (-offset_x, 0)
    sy0, dy0 = (0, offset_y) if offset_y >= 0 else (-offset_y, 0)
    cw, ch = w - abs(offset_x), h - abs(offset_y)
    out[dy0:dy0 + ch, dx0:dx0 + cw] = black[sy0:sy0 + ch, sx0:sx0 + cw]
    if rotate_180:
        out = out[::-1, ::-1]
    return out


# ---------------------------------------------------------------- ZPL
def crc16_ccitt(data: bytes) -> str:
    """CRC used by Zebra's Z64 encoding: CRC-16-CCITT (poly 0x1021, initial 0x0000) over the
    base64 text, as four upper-case hex digits."""
    return f"{binascii.crc_hqx(data, 0):04X}"


def encode_gf(black, compression="z64"):
    """^GFA graphic field for a boolean image (True = black).

    Rows are packed MSB-first, 1 = black, each row padded to whole bytes with white.
    compression "z64": data = ":Z64:" + base64(zlib(bytes)) + ":" + CRC (Zebra's Z64 format).
    compression "hex": plain uncompressed hex (2 characters per byte); larger, no CRC, for a
    printer that rejects Z64.
    Returns (gf_text, total_bytes, bytes_per_row).
    """
    h, w = black.shape
    bpr = math.ceil(w / 8)
    packed = np.packbits(black.astype(np.uint8), axis=1, bitorder="big")
    assert packed.shape == (h, bpr)
    raw = packed.tobytes()
    total = len(raw)
    if compression == "z64":
        b64 = base64.b64encode(zlib.compress(raw, 9))
        data = ":Z64:" + b64.decode("ascii") + ":" + crc16_ccitt(b64)
    elif compression == "hex":
        data = raw.hex().upper()
    else:
        raise ValueError(f"Unknown ZPL compression {compression!r}")
    return f"^GFA,{total},{total},{bpr},{data}", total, bpr


def zpl_label(black, copies, compression="z64"):
    """One label format: ^XA ^PW ^LL ^FO0,0 ^GF ^FS ^PQ ^XZ."""
    h, w = black.shape
    gf, _, _ = encode_gf(black, compression)
    return f"^XA^PW{w}^LL{h}^FO0,0{gf}^FS^PQ{int(copies)}^XZ\n"


def zpl_job(job, offset_x=0, offset_y=0, rotate_180=False, compression="z64", progress=None):
    """The whole job as ZPL text: one label format per unique S/N, copies via ^PQ."""
    parts = []
    for i, item in enumerate(job.items):
        black = label_bitmap(item.print_page, job.dpi, offset_x, offset_y, rotate_180)
        parts.append(zpl_label(black, item.copies, compression))
        if progress:
            progress(i + 1, len(job.items))
    return "".join(parts)


def zpl_commands(zpl):
    """Every ^/~ command in a ZPL string (graphic data skipped), for the whitelist test."""
    cmds = []
    for m in re.finditer(r"[\^~][A-Z0-9@]{2}", zpl):
        cmds.append(m.group(0))
    return cmds


def decode_zpl(zpl):
    """Decode this module's own ZPL back to (images, copies) for tests: list of boolean arrays."""
    out = []
    for fmt in re.findall(r"\^XA(.*?)\^XZ", zpl, re.S):
        w = int(re.search(r"\^PW(\d+)", fmt).group(1))
        h = int(re.search(r"\^LL(\d+)", fmt).group(1))
        m = re.search(r"\^GFA,(\d+),(\d+),(\d+),(.*?)\^FS", fmt, re.S)
        total, bpr, data = int(m.group(1)), int(m.group(3)), m.group(4)
        if data.startswith(":Z64:"):
            b64, crc = data[5:].rsplit(":", 1)
            if crc16_ccitt(b64.encode("ascii")) != crc:
                raise ValueError("Z64 CRC mismatch")
            raw = zlib.decompress(base64.b64decode(b64))
        else:
            raw = bytes.fromhex(data)
        assert len(raw) == total
        bits = np.unpackbits(np.frombuffer(raw, np.uint8).reshape(-1, bpr), axis=1, bitorder="big")
        copies = int(re.search(r"\^PQ(\d+)", fmt).group(1))
        out.append((bits[:h, :w].astype(bool), copies))
    return out


# ---------------------------------------------------------------- Windows printers
def list_printers():
    import win32print
    flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
    return [p["pPrinterName"] for p in win32print.EnumPrinters(flags, None, 2)]


def printer_driver(name):
    import win32print
    try:
        h = win32print.OpenPrinter(name)
        try:
            return win32print.GetPrinter(h, 2).get("pDriverName", "") or ""
        finally:
            win32print.ClosePrinter(h)
    except Exception:  # noqa: BLE001 - a printer we can't open is simply "not a Zebra"
        return ""


def is_zebra(name, driver=None):
    text = f"{name} {driver if driver is not None else printer_driver(name)}".upper()
    return any(k in text for k in ZEBRA_NAME_HINTS)


def default_printer(names=None):
    """A printer whose name contains ZD421 or ZDesigner (or Zebra), else the Windows default."""
    import win32print
    names = list_printers() if names is None else names
    for n in names:
        if any(k in n.upper() for k in ("ZD421", "ZDESIGNER")):
            return n
    for n in names:
        if "ZEBRA" in n.upper():
            return n
    try:
        return win32print.GetDefaultPrinter()
    except Exception:  # noqa: BLE001
        return names[0] if names else ""


@dataclass
class DeviceInfo:
    dpi_x: int
    dpi_y: int
    paper_in: tuple       # physical page size in inches
    offset_dots: tuple    # unprintable margin at top-left, device dots

    @property
    def paper_is_4x6(self):
        w, h = self.paper_in
        return (abs(w - 4) < 0.06 and abs(h - 6) < 0.06) or (abs(w - 6) < 0.06 and abs(h - 4) < 0.06)


def device_info(name):
    """Resolution and paper of a printer's driver (GetDeviceCaps). Can be slow for a network
    printer: call it off the Tk thread."""
    import win32ui
    dc = win32ui.CreateDC()
    try:
        dc.CreatePrinterDC(name)
        dx, dy = dc.GetDeviceCaps(LOGPIXELSX), dc.GetDeviceCaps(LOGPIXELSY)
        return DeviceInfo(dx, dy, (dc.GetDeviceCaps(PHYSICALWIDTH) / dx, dc.GetDeviceCaps(PHYSICALHEIGHT) / dy),
                          (dc.GetDeviceCaps(PHYSICALOFFSETX), dc.GetDeviceCaps(PHYSICALOFFSETY)))
    finally:
        dc.DeleteDC()


def send_raw(printer, data: bytes, doc_name="IO Labels"):
    """One RAW print job: StartDocPrinter(datatype RAW), WritePrinter, EndDocPrinter."""
    import win32print
    try:
        h = win32print.OpenPrinter(printer)
    except Exception as e:  # noqa: BLE001
        raise PrintError(f"Could not open the printer {printer!r}: {_win_msg(e)}") from e
    try:
        win32print.StartDocPrinter(h, 1, (doc_name, None, "RAW"))
        try:
            win32print.StartPagePrinter(h)
            written = win32print.WritePrinter(h, data)
            win32print.EndPagePrinter(h)
        finally:
            win32print.EndDocPrinter(h)
        if written != len(data):
            raise PrintError(f"The printer accepted only {written} of {len(data)} bytes.")
        return written
    except PrintError:
        raise
    except Exception as e:  # noqa: BLE001
        raise PrintError(f"The print job to {printer!r} failed: {_win_msg(e)}") from e
    finally:
        win32print.ClosePrinter(h)


def print_zpl(job, printer, offset_x=0, offset_y=0, rotate_180=False, compression="z64", sender=None,
              progress=None):
    """Render, encode and send a job as ZPL. Returns (bytes sent, labels)."""
    data = zpl_job(job, offset_x, offset_y, rotate_180, compression, progress).encode("ascii")
    (sender or send_raw)(printer, data, f"IO Labels {job.items[0].serial}")
    return len(data), job.total_labels


def print_driver(job, printer, offset_x=0, offset_y=0, rotate_180=False, output_file=None, progress=None):
    """Windows driver fallback: draw each label 1:1 at 4 x 6 in on a printer DC (no fit-to-page).

    job must be built at the device dpi (the caller rebuilds it). output_file is for printers
    that write files (Microsoft Print to PDF), so no Save dialog appears.
    """
    import win32ui
    from PIL import ImageWin
    dc = win32ui.CreateDC()
    try:
        dc.CreatePrinterDC(printer)
        dpi = dc.GetDeviceCaps(LOGPIXELSX)
        if dpi != job.dpi:
            raise PrintError(f"The job is at {job.dpi} dpi but the driver prints at {dpi} dpi.")
        ox, oy = dc.GetDeviceCaps(PHYSICALOFFSETX), dc.GetDeviceCaps(PHYSICALOFFSETY)
        if output_file:
            dc.StartDoc(f"IO Labels {job.items[0].serial}", output_file)
        else:
            dc.StartDoc(f"IO Labels {job.items[0].serial}")
        try:
            for i, item in enumerate(job.items):
                black = label_bitmap(item.print_page, job.dpi, offset_x, offset_y, rotate_180)
                img = Image.fromarray(~black).convert("RGB")  # white paper, black dots
                dib = ImageWin.Dib(img)
                h, w = black.shape
                for _ in range(item.copies):
                    dc.StartPage()
                    # Device coordinates start at the printable area; move back to the paper corner.
                    dib.draw(dc.GetHandleOutput(), (-ox, -oy, -ox + w, -oy + h))
                    dc.EndPage()
                if progress:
                    progress(i + 1, len(job.items))
        except Exception:
            dc.AbortDoc()
            raise
        dc.EndDoc()
    except PrintError:
        raise
    except Exception as e:  # noqa: BLE001
        raise PrintError(f"The print job to {printer!r} failed: {_win_msg(e)}") from e
    finally:
        try:
            dc.DeleteDC()
        except Exception:  # noqa: BLE001
            pass
    return job.total_labels


def _win_msg(e):
    args = getattr(e, "args", ())
    if len(args) >= 3 and isinstance(args[2], str):
        return args[2]
    return str(e)
