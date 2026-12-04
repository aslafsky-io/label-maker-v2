"""IO Label Maker v2: label engine (no UI).

Fills the variable fields of the 4x6 thermal label templates in assets/Thermal Labels.pdf and
produces print-layer pages for the Zebra ZD421t (300 dpi, ZD4A043) plus COLOR pages for preview.
DECISIONS.md section 2 is the spec; per-type numbers live in label_config.py.

CLI example:
    python labelgen.py --type cf --start 5001 --serials 3 --per 2 --batch A4-07-01 --roll R-101 R-102 R-103
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import re
import sys
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
import pymupdf as fitz
from PIL import Image

import label_config as cfg

DYNAMIC_QR = True  # per-S/N JSON QR (DECISIONS 16); False puts the template's website QR back
DEFAULT_DPI = cfg.PRINTER_DPI  # 300; any whole dpi 100-600 can be passed to build()


# ---------------------------------------------------------------- errors and resources
class FieldError(ValueError):
    """Bad input for one field. .field is the field key ("serial", "batch", ...), for the UI."""

    def __init__(self, field_key, message, index=None):
        super().__init__(message)
        self.field = field_key
        self.index = index  # which Roll ID row (0-based) when field == "roll_id", else None


def resource_path(rel):
    """Path to a bundled file, working both from source and from a PyInstaller one-file .exe."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


@lru_cache(maxsize=8)
def _pdf(rel):
    return fitz.open(resource_path(rel))


def _template(variant="color"):
    """The template PDF: "color" (COLOR + PRINT LAYER pairs) or "mono" (one full page per type)."""
    if variant not in cfg.TEMPLATE_VARIANTS:
        raise ValueError(f"Unknown template {variant!r}. Choose one of: {', '.join(cfg.TEMPLATE_VARIANTS)}.")
    return _pdf(cfg.MONO_TEMPLATE_PDF if variant == "mono" else cfg.TEMPLATE_PDF)


def template_pages(type_key, variant="color"):
    """(document, print page index, preview page index) for a label type and template.

    Colour: the PRINT LAYER page is printed on the pre-printed roll, the COLOR page is the preview.
    Monochrome: one page is both: the Zebra prints the whole label on plain stock (DECISIONS 11).
    Monochrome-only types (CBAM 2 Ink, DECISIONS 19) refuse the colour template."""
    lt = label_type(type_key)
    _template(variant)  # unknown variant -> ValueError
    if variant == "mono":
        return _pdf(lt.mono_pdf), lt.mono_page, lt.mono_page
    if lt.mono_only:
        raise ValueError(f"{lt.name} labels are monochrome only: choose the MONOCHROME template.")
    return _template(variant), lt.print_page, lt.color_page


@lru_cache(maxsize=1)
def _font():
    return fitz.Font(fontfile=resource_path(cfg.FONT_FILE))


@lru_cache(maxsize=1)
def _kerning():
    with open(resource_path(cfg.KERNING_FILE), encoding="utf-8") as fh:
        return json.load(fh)["pairs"]


@lru_cache(maxsize=1)
def _template_qr_matrix():
    with open(resource_path(cfg.QR_MODULES_FILE), encoding="ascii") as fh:
        return tuple(tuple(int(c) for c in line.strip()) for line in fh if line.strip())


def label_type(key):
    try:
        return cfg.LABEL_TYPES[key]
    except KeyError:
        raise ValueError(f"Unknown label type {key!r}. Choose one of: {', '.join(cfg.LABEL_TYPES)}.") from None


# ---------------------------------------------------------------- text layout and fit check
def layout(text, size=cfg.FONT_SIZE_PT):
    """Glyph positions for text in kit Montserrat Regular with metric kerning, tracking 0 (DECISIONS 2.3).

    Returns ([(char, x_offset_pt), ...], width_pt). Used by both drawing and the fit check.
    """
    font, kern = _font(), _kerning()
    x, out = 0.0, []
    for i, ch in enumerate(text):
        if i:
            x += kern.get(text[i - 1] + ch, 0) * size / 1000
        out.append((ch, x))
        x += font.glyph_advance(ord(ch)) * size
    return out, x


def missing_glyphs(text):
    font = _font()
    return [ch for ch in dict.fromkeys(text) if not ch.isprintable() or not font.has_glyph(ord(ch))]


@dataclass
class FitResult:
    fits: bool
    width_pt: float
    limit_pt: float
    excess_pt: float
    shorten_by: int  # N characters, 0 when it fits

    @property
    def message(self):
        if self.fits:
            return ""
        return f"Too long to fit on the label. Shorten by about {self.shorten_by} characters."


def fit_check(type_key, field_key, text):
    """Does text fit its field at 9 pt? Block-only rule, never shrink (DECISIONS 2.2)."""
    spec = label_type(type_key).field(field_key)
    _, width = layout(text)
    excess = width - spec.fit_limit
    if excess <= 1e-6:
        return FitResult(True, width, spec.fit_limit, 0.0, 0)
    avg = width / len(text)
    return FitResult(False, width, spec.fit_limit, excess, math.ceil(excess / avg))


# ---------------------------------------------------------------- input parsing
def _whole(value, name, lo, hi, field_key):
    if isinstance(value, bool) or not isinstance(value, int):
        raise FieldError(field_key, f"{name} must be a whole number from {lo} to {hi}.")
    if not lo <= value <= hi:
        raise FieldError(field_key, f"{name} must be from {lo} to {hi}.")
    return value


def parse_serial(type_key, text):
    """Parse a starting S/N. Returns (prefix, number, suffix or None). Raises FieldError."""
    lt = label_type(type_key)
    if not isinstance(text, str) or not text.strip():
        raise FieldError("serial", f"Enter a starting {lt.id_name}.")
    s = re.sub(r"\s+", "-", text.strip().upper())
    s = re.sub(r"-+", "-", s)
    if lt.serial_format == "simple":
        # the prefix may itself hold hyphens ("J-PE-SV-001", DECISIONS 21)
        m = re.fullmatch(r"(?:([A-Z](?:-?[A-Z])*)-?)?(\d{1,5})", s)
        sample = format_serial(lt.serial_prefix, 1 if lt.serial_affix else 4095, None, lt.serial_sep,
                               lt.serial_digits)
        digits = sample[len(lt.serial_prefix) + len(lt.serial_sep):]
        example = (f"the {lt.serial_digits} digits, for example {digits} (it prints as {sample})"
                   if lt.serial_affix else f"{sample} or just {digits}")
        if not m:
            raise FieldError("serial", f"That doesn't look like a {lt.name} {lt.id_name}. Type {example}."
                             if lt.serial_affix else
                             f"That doesn't look like a {lt.name} {lt.id_name}. Type it like {example}.")
        prefix, number, suffix = m.group(1), m.group(2), None
    else:
        # Carbon Fiber: FR-NNNN-1600 where only NNNN changes (Adam, 18 Nov 2026). The operator types
        # just the number ("5001"); "FR-5001", "FR-5001-1600" and "FR50011600" are also accepted, but
        # a different suffix is refused.
        fixed = lt.serial_suffix
        m = re.fullmatch(r"(?:([A-Z]+)-?)?(\d{1,5})(?:-?(\d{4}))?", s)
        if not m:
            raise FieldError("serial", f"Type the four-digit number, for example 5001 "
                                       f"(it prints as {lt.serial_prefix}-5001-{fixed}).")
        prefix, number, typed = m.group(1), m.group(2), m.group(3)
        if typed is not None and typed != fixed:
            raise FieldError("serial", f"{lt.name} S/Ns always end in -{fixed}. Type just the four digits, "
                                       f"for example 5001.")
        suffix = fixed
    if prefix is not None and prefix.replace("-", "") != lt.serial_prefix.replace("-", ""):
        what = "serials" if lt.id_name == "S/N" else f"{lt.id_name}s"
        raise FieldError("serial", f"This {lt.id_name} starts with {prefix}, but {lt.name} {what} start with "
                                   f"{lt.serial_prefix}.")
    return lt.serial_prefix, int(number), suffix


def format_serial(prefix, number, suffix=None, sep="-", digits=4):
    core = f"{prefix}{sep}{number:0{digits}d}"
    return f"{core}-{suffix}" if suffix else core


def serial_range(type_key, start, count):
    """List of formatted serials (S/Ns, Bag IDs, Ink Mix IDs) and a list of warnings. Never wraps."""
    lt = label_type(type_key)
    prefix, number, suffix = parse_serial(type_key, start)
    count_name = "Number of S/Ns" if lt.id_name == "S/N" else f"Number of {lt.id_plural}"
    count = _whole(count, count_name, 1, cfg.MAX_SERIALS, "serial_count")
    last = number + count - 1
    fmt = lambda n: format_serial(prefix, n, suffix, lt.serial_sep, lt.serial_digits)
    if last > lt.serial_max:
        many = "S/Ns" if lt.id_name == "S/N" else lt.id_plural
        raise FieldError("serial_count", f"These {many} would go past {lt.serial_max}, which the label "
                                         f"can't show. Use a lower starting {lt.id_name} or fewer {many}.")
    warnings = []
    wide = 10 ** lt.serial_digits
    if last >= wide:
        first = max(number, wide)
        warnings.append(f"{lt.id_name} passes {wide - 1}: {fmt(first)} and later print "
                        f"with {lt.serial_digits + 1} digits.")
    return [fmt(n) for n in range(number, last + 1)], warnings


def format_date(d):
    return f"{d.month}/{d.day}/{d.year}"


def clean_batch(text):
    """Batch = three pairs of letters or digits, "A4-07-01", always in capitals (DECISIONS 16).
    Accepts "a4-07-01", "A4 07 01" or "A40701"; returns "A4-07-01". Raises FieldError("batch")."""
    n, k = cfg.BATCH_PARTS, cfg.BATCH_PART_LEN
    if text is None or not str(text).strip(" -"):
        raise FieldError("batch", "Enter the Batch.")
    s = re.sub(r"[\s-]+", "", str(text)).upper()
    if not re.fullmatch(f"[A-Z0-9]{{{n * k}}}", s):
        raise FieldError("batch", f"Batch is {n} pairs of letters or digits, for example A4-07-01.")
    return "-".join(s[i:i + k] for i in range(0, n * k, k))


def clean_free_text(field_key, label, text, index=None):
    if text is None or not str(text).strip():
        raise FieldError(field_key, f"Enter the {label}.", index)
    t = str(text).strip()
    if len(t) > cfg.FREE_TEXT_MAX_CHARS:
        raise FieldError(field_key, f"{label} can be at most {cfg.FREE_TEXT_MAX_CHARS} characters "
                                    f"(this is {len(t)}).", index)
    bad = missing_glyphs(t)
    if bad:
        names = ", ".join(repr(c) if c.isprintable() else f"U+{ord(c):04X}" for c in bad)
        raise FieldError(field_key, f"The label font can't print {names}. Please remove or replace it.", index)
    return t


def roll_id_list(roll_id, count):
    """Roll IDs, one per S/N (DECISIONS 16). A list or tuple must have exactly count entries; a
    single string is used for every S/N (CLI and tests). Raises FieldError("roll_id")."""
    if isinstance(roll_id, (list, tuple)):
        if len(roll_id) != count:
            raise FieldError("roll_id", f"Enter one Roll ID for each S/N ({count}); got {len(roll_id)}.")
        return list(roll_id)
    return [roll_id] * count


# ---------------------------------------------------------------- QR
def qr_data(type_key, values):
    """The label's main information as an ordered dict keyed by the label's own headings (DECISIONS 16):
    the product name, every field above "Details" with this S/N's values, and the fixed values
    printed on the template. Nothing from Details or below."""
    return {key: (values[fkey] if fkey else fixed) for key, fkey, fixed in label_type(type_key).qr_info}


def qr_payload(type_key, values):
    """QR text for one S/N: compact JSON (no spaces; ASCII only, so every scanner reads it the same)."""
    return json.dumps(qr_data(type_key, values), separators=(",", ":"), ensure_ascii=True)


def qr_min_dots(dpi):
    """Fewest printer dots per QR module at this dpi (cfg.QR_MIN_MODULE_MM, with 1 % tolerance)."""
    return max(1, math.ceil(cfg.QR_MIN_MODULE_MM * 0.99 * dpi / 25.4))


def encode_qr(payload):
    """Module matrix (tuple of rows, 1 = dark, no quiet zone) for payload, error correction M."""
    import qrcode  # runtime dependency, pinned in requirements.txt
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0)
    qr.add_data(payload)
    qr.make(fit=True)
    return tuple(tuple(int(v) for v in row) for row in qr.get_matrix())


def qr_placement(modules, dpi, area=None):
    """Whole-dot QR placement (DECISIONS 2.7, 17).

    Returns (dots_per_module, left_dot, top_dot): the largest module size that keeps the code inside
    the area, top-left snapped to a whole dot. Default (the per-S/N QR): cfg.QR_AREA, the code flush
    with its right edge (where the template QR's right edge was) and centred top to bottom. With
    area=cfg.QR_BBOX (the template's own QR): centred on the template centre, as first built.
    """
    s = dpi / 72
    area = cfg.QR_AREA if area is None else area
    x0, y0, x1, y1 = (v * s for v in area)
    if area == cfg.QR_BBOX:
        cx, cy = (v * s for v in cfg.QR_CENTRE)
        right_align = False
    else:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        right_align = True
    n = int(min(x1 - x0, y1 - y0) // modules)
    while n > 0:
        side = n * modules
        left, top = round(cx - side / 2), round(cy - side / 2)
        if right_align:
            left = math.floor(x1 + 1e-6) - side
        left = min(max(left, math.ceil(x0 - 1e-6)), math.floor(x1 + 1e-6) - side)
        top = min(max(top, math.ceil(y0 - 1e-6)), math.floor(y1 + 1e-6) - side)
        if left >= x0 - 1e-6 and top >= y0 - 1e-6 and left + side <= x1 + 1e-6 and top + side <= y1 + 1e-6:
            return n, left, top
        n -= 1
    raise ValueError("The QR code does not fit in its space on the label.")


def _qr_for(type_key, values, dpi):
    matrix, area = _template_qr_matrix(), cfg.QR_BBOX
    if DYNAMIC_QR:
        payload = qr_payload(type_key, values)
        if payload is not None:
            matrix, area = encode_qr(payload), cfg.QR_AREA
    n, left, top = qr_placement(len(matrix), dpi, area)
    if n < qr_min_dots(dpi):
        raise ValueError(f"The QR content is too long: it needs {len(matrix)} x {len(matrix)} modules, which "
                         f"leaves only {n} printer dots per module at {dpi} dpi (minimum {qr_min_dots(dpi)}). "
                         f"Shorten the QR content.")
    return matrix, n, left, top


QR_EDGE_NUDGE_DOTS = 0.25  # see _draw_qr


def _draw_qr(page, matrix, n, left, top, dpi, color):
    """Dark modules as filled rects on whole printer dots.

    Every edge is moved +0.25 dot. MuPDF's no-antialias fill sets a pixel when its centre is inside the
    path; an edge exactly on a pixel boundary can land a hair short after pt rounding in the content
    stream (5 decimals) and drop a whole column. With the nudge each module still covers exactly n x n
    pixel centres. In the vector PDF the code moves 0.25 dot (0.06 pt at 300 dpi), which is invisible.
    """
    k = 72 / dpi
    left, top = left + QR_EDGE_NUDGE_DOTS, top + QR_EDGE_NUDGE_DOTS
    shape = page.new_shape()
    for r, row in enumerate(matrix):
        c = 0
        while c < len(row):
            if row[c]:
                start = c
                while c < len(row) and row[c]:
                    c += 1
                shape.draw_rect(fitz.Rect((left + start * n) * k, (top + r * n) * k,
                                          (left + c * n) * k, (top + (r + 1) * n) * k))
            else:
                c += 1
    shape.finish(color=None, fill=color, width=0)
    shape.commit()


# ---------------------------------------------------------------- page building
def _words_outside(page, rects):
    rr = [fitz.Rect(r) for r in rects]
    return [tuple(w[:5]) for w in page.get_text("words") if not any(fitz.Rect(w[:4]).intersects(r) for r in rr)]


def _fill_page(page, lt, values, qr, color):
    """Replace every field and the QR on one page (print layer or COLOR). Asserts nothing else changed."""
    frames = [f.frame for f in lt.fields]
    n_draw = len(page.get_drawings())
    words_before = _words_outside(page, frames + [cfg.QR_BBOX])

    # 1. Fields: redact text inside each InDesign frame; never touch images or line art.
    for f in lt.fields:
        page.add_redact_annot(fitz.Rect(f.frame), fill=False, cross_out=False)
    page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE)
    assert len(page.get_drawings()) == n_draw, "field redaction removed vector art"
    for f in lt.fields:
        left = page.get_textbox(fitz.Rect(f.frame)).strip()
        assert not left, f"placeholder text left in {f.key} frame: {left!r}"

    # 2. QR: remove the template's QR rectangles (only paths entirely inside its bbox).
    page.add_redact_annot(fitz.Rect(cfg.QR_BBOX) + (-0.5, -0.5, 0.5, 0.5), fill=False, cross_out=False)
    page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE,
                          graphics=fitz.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
                          text=fitz.PDF_REDACT_TEXT_NONE)
    removed = n_draw - len(page.get_drawings())
    assert removed == cfg.QR_TEMPLATE_DRAWINGS, f"QR removal took {removed} drawings, expected " \
                                                f"{cfg.QR_TEMPLATE_DRAWINGS}"
    assert _words_outside(page, frames + [cfg.QR_BBOX]) == words_before, "text outside the fields changed"

    # 3. New values, glyph by glyph with kerning, at the placeholder's baseline origin.
    font = _font()
    tw = fitz.TextWriter(page.rect)
    for f in lt.fields:
        glyphs, _ = layout(values[f.key])
        ox, oy = f.origin
        for ch, dx in glyphs:
            if ch != " ":
                tw.append((ox + dx, oy), ch, font=font, fontsize=cfg.FONT_SIZE_PT)
    tw.write_text(page, color=color)

    # 4. Snapped QR.
    _draw_qr(page, *qr, color=color)


def draw_ghs_text(page):
    """Grey "PLACE GHS / STICKER HERE" where the CBAM 2 Ink templates have it (DECISIONS 19): kit
    Montserrat Regular 12 pt with kit kerning, each line centred on cfg.GHS_CENTRE_X."""
    font, tw = _font(), fitz.TextWriter(page.rect)
    for text, baseline in zip(cfg.GHS_LINES, cfg.GHS_BASELINES):
        glyphs, width = layout(text, cfg.GHS_SIZE_PT)
        x0 = cfg.GHS_CENTRE_X - width / 2
        for ch, dx in glyphs:
            if ch != " ":
                tw.append((x0 + dx, baseline), ch, font=font, fontsize=cfg.GHS_SIZE_PT)
    tw.write_text(page, color=cfg.GHS_RGB)


def _copy_page_group(src_page, dst_page):
    """insert_pdf drops the page's transparency /Group (CS DeviceCMYK). Without it MuPDF converts the
    template's CMYK colours slightly differently (#131313 -> #121211). Copy it so renders match."""
    kind, val = src_page.parent.xref_get_key(src_page.xref, "Group")
    if kind == "null":
        return
    if kind == "xref":
        val = src_page.parent.xref_object(int(val.split()[0]), compressed=True)
    dst_page.parent.xref_set_key(dst_page.xref, "Group", val)


@dataclass
class LabelItem:
    serial: str
    copies: int
    values: dict
    index: int                                   # page number in the job's print and COLOR documents
    _docs: tuple = field(default=(), repr=False)

    # Page objects are fetched on demand: PyMuPDF invalidates Page references when a document grows.
    @property
    def print_page(self):
        return self._docs[0][self.index]

    @property
    def color_page(self):
        return self._docs[1][self.index]


@dataclass
class LabelJob:
    label_type: str
    dpi: int
    items: list
    warnings: list
    qr_dots_per_module: int
    _docs: tuple = field(default=(), repr=False)  # keeps the page-owning documents alive
    kind: str = "labels"                          # "labels" or "alignment" (alignment_job)
    template: str = "color"                       # "color" (pre-printed roll) or "mono" (plain labels)
    params: dict = field(default_factory=dict, repr=False)  # build() arguments, for a rebuild at another dpi

    @property
    def total_labels(self):
        return sum(i.copies for i in self.items)


def validate(type_key, start, serial_count=1, labels_per_serial=1, date=None, batch=None, roll_id=None):
    """Check every input without rendering. Returns (serials, values, warnings): values is one dict
    per S/N with every field, serial included. roll_id is a list with one Roll ID per S/N, or one
    string used for all of them.

    Raises FieldError (a ValueError) naming the field (and the Roll ID row) for the first problem found.
    """
    lt = label_type(type_key)
    serials, warnings = serial_range(type_key, start, serial_count)
    per_name = "Labels per S/N" if lt.id_name == "S/N" else f"Labels per {lt.id_name}"
    _whole(labels_per_serial, per_name, 1, cfg.MAX_LABELS_PER_SERIAL, "labels_per_serial")
    if lt.labels_per_id and labels_per_serial != lt.labels_per_id:
        raise FieldError("labels_per_serial", f"{lt.name} labels are always {lt.labels_per_id} per "
                                              f"{lt.id_name}.")
    values = {}
    if "date" in lt.field_keys:
        if date is None:
            date = _dt.date.today()
        if not isinstance(date, _dt.date):
            raise FieldError("date", "Pick a manufacture date.")
        values["date"] = format_date(date)
    if "batch" in lt.field_keys:
        values["batch"] = clean_batch(batch)
    rolls = [None] * len(serials)
    if "roll_id" in lt.field_keys:
        rolls = [clean_free_text("roll_id", "Roll ID", r, i)
                 for i, r in enumerate(roll_id_list(roll_id, len(serials)))]
    # Fit check on every field, longest S/N included (block only, DECISIONS 2.2).
    checks = [(k, t, None) for k, t in values.items()]
    checks.append(("serial", max(serials, key=lambda s: layout(s)[1]), None))
    checks += [("roll_id", r, i) for i, r in enumerate(rolls) if r is not None]
    for key, text, index in checks:
        bad = missing_glyphs(text)
        if bad:
            raise FieldError(key, f"The label font can't print {', '.join(map(repr, bad))}.", index)
        r = fit_check(type_key, key, text)
        if not r.fits:
            raise FieldError(key, r.message, index)
    per_serial = []
    for serial, roll in zip(serials, rolls):
        v = dict(values, serial=serial)
        if roll is not None:
            v["roll_id"] = roll
        per_serial.append(v)
    return serials, per_serial, warnings


def build(type_key, start, serial_count=1, labels_per_serial=1, date=None, batch=None, roll_id=None,
          dpi=DEFAULT_DPI, template="color"):
    """Build one print-layer page and one COLOR page per unique S/N. Copies are a quantity, not pages."""
    lt = label_type(type_key)
    if isinstance(dpi, bool) or not isinstance(dpi, int) or not 100 <= dpi <= 600:
        raise ValueError("dpi must be a whole number from 100 to 600.")
    serials, per_serial, warnings = validate(type_key, start, serial_count, labels_per_serial, date, batch, roll_id)
    tpl, print_idx, color_idx = template_pages(type_key, template)
    print_doc, color_doc = fitz.open(), fitz.open()
    items, dots = [], None
    for serial, v in zip(serials, per_serial):
        qr = _qr_for(type_key, v, dpi)
        dots = qr[1] if dots is None else min(dots, qr[1])  # the smallest module in the job
        print_doc.insert_pdf(tpl, from_page=print_idx, to_page=print_idx)
        color_doc.insert_pdf(tpl, from_page=color_idx, to_page=color_idx)
        pp, cp = print_doc[-1], color_doc[-1]
        _copy_page_group(tpl[print_idx], pp)
        _copy_page_group(tpl[color_idx], cp)
        _fill_page(pp, lt, v, qr + (dpi,), cfg.PRINT_RGB_COLOR)
        _fill_page(cp, lt, v, qr + (dpi,), cfg.TEXT_CMYK_COLOR)
        if template == "mono" and lt.ghs_text:
            draw_ghs_text(pp)  # print and preview documents each hold their own copy of the page
            draw_ghs_text(cp)
        items.append(LabelItem(serial, labels_per_serial, v, pp.number, (print_doc, color_doc)))
    params = dict(type_key=type_key, start=start, serial_count=serial_count, labels_per_serial=labels_per_serial,
                  date=date, batch=batch, template=template,
                  roll_id=list(roll_id) if isinstance(roll_id, (list, tuple)) else roll_id)
    return LabelJob(type_key, dpi, items, warnings, dots, (print_doc, color_doc), params=params, template=template)


def rebuild(job, dpi):
    """The same job built at another dpi (the QR is snapped per dpi, DECISIONS 5.9)."""
    if job.kind == "alignment":
        return alignment_job(job.label_type, dpi, job.template)
    p = dict(job.params)
    return build(p.pop("type_key"), dpi=dpi, **p)


ALIGN_FRAME_INSET_PT = 72 / 25.4   # 1 mm inside the label edge
ALIGN_LINE_PT = 0.5                # about 2 dots at 300 dpi
ALIGN_CROSS_ARM_PT = 3 * 72 / 25.4  # 3 mm each way


def alignment_job(type_key, dpi=DEFAULT_DPI, template="color"):
    """One label of the type with its sample (placeholder) values, plus a thin black frame 1 mm
    inside the label edge and small crosshairs at each variable field's origin (left edge,
    baseline), so the operator can see how the black layer sits on the pre-printed art."""
    lt = label_type(type_key)
    sample = {f.key: f.placeholder for f in lt.fields}
    m, d, y = (int(x) for x in sample["date"].split("/")) if "date" in sample else (6, 18, 2026)
    job = build(type_key, sample["serial"], 1, 1, date=_dt.date(y, m, d), batch=sample.get("batch"),
                roll_id=sample.get("roll_id"), dpi=dpi, template=template)
    w, h = cfg.PAGE_SIZE_PT
    i = ALIGN_FRAME_INSET_PT
    for page, color in ((job.items[0].print_page, cfg.PRINT_RGB_COLOR),
                        (job.items[0].color_page, cfg.TEXT_CMYK_COLOR)):
        shape = page.new_shape()
        shape.draw_rect(fitz.Rect(i, i, w - i, h - i))
        for f in lt.fields:
            x, yb = f.origin
            shape.draw_line((x - ALIGN_CROSS_ARM_PT, yb), (x + ALIGN_CROSS_ARM_PT, yb))
            shape.draw_line((x, yb - ALIGN_CROSS_ARM_PT), (x, yb + ALIGN_CROSS_ARM_PT))
        shape.finish(color=color, fill=None, width=ALIGN_LINE_PT)
        shape.commit()
    job.kind = "alignment"
    return job


# ---------------------------------------------------------------- output
def default_filename(job, with_artwork=False):
    lt = label_type(job.label_type)
    first, last = job.items[0].serial, job.items[-1].serial
    rng = first if first == last else f"{first}_to_{last}"
    tag = "_mono" if job.template == "mono" else ""
    tag += "_artwork" if with_artwork and job.template != "mono" else ""
    return f"{lt.file_tag}_{rng}_x{job.items[0].copies}{tag}.pdf"


def export_pdf(job, path, with_artwork=False):
    """One page per physical label, grouped by S/N. Print layer by default, COLOR with with_artwork."""
    out = fitz.open()
    src = job._docs[1] if with_artwork else job._docs[0]
    for item in job.items:
        for _ in range(item.copies):
            out.insert_pdf(src, from_page=item.index, to_page=item.index)
            _copy_page_group(src[item.index], out[-1])
    out.subset_fonts()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    out.save(path, garbage=4, deflate=True)
    out.close()
    return path


def print_render_rgb(page, dpi):
    """Anti-aliasing-off RGB render, the step before thresholding. Restores the previous aa level."""
    prev = fitz.TOOLS.show_aa_level()
    fitz.TOOLS.set_aa_level(0)
    try:
        pix = page.get_pixmap(dpi=dpi, alpha=False, colorspace=fitz.csRGB)
    finally:
        fitz.TOOLS.set_aa_level(prev["graphics"])
    return np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, 3).copy()


PRINT_THRESHOLD = 128  # a pixel prints black when its luminance is below this (0-255)


def print_bitmap(page, dpi=DEFAULT_DPI):
    """1-bit image of what the Zebra prints (DECISIONS 2.4, 11.3).

    Vector art renders with anti-aliasing off, so it holds only its own colours: white and the
    template's near-blacks (#131313, #231f20, #333333, engine black), all far below the threshold, so
    every one prints solid black. Raster images (the monochrome templates' logo) keep their smooth
    edges; the mid-grey threshold gives them their drawn weight instead of fattening every soft edge.

    Grey "PLACE GHS STICKER HERE" (DECISIONS 19): inside cfg.GHS_RECT, mid-grey pixels (between
    cfg.GHS_GREY_LUM) print as a checkerboard, every other dot, so the text comes out lighter than
    black. Near-black art there (the PEEK / Carbon Fiber black box) is untouched.
    """
    rgb = print_render_rgb(page, dpi).astype(np.uint32)
    lum = (rgb[..., 0] * 299 + rgb[..., 1] * 587 + rgb[..., 2] * 114) // 1000
    white = lum >= PRINT_THRESHOLD
    s = dpi / 72
    x0, y0, x1, y1 = (int(round(v * s)) for v in cfg.GHS_RECT)
    area = lum[y0:y1, x0:x1]
    lo, hi = cfg.GHS_GREY_LUM
    grey = (area >= lo) & (area < hi)
    if grey.any():
        yy, xx = np.mgrid[y0:y1, x0:x1]
        checker = (yy + xx) % 2 == 0
        white[y0:y1, x0:x1] = np.where(grey, ~checker, white[y0:y1, x0:x1])
    return Image.fromarray(white)  # bool array -> mode "1", True = white


def preview_image(page, dpi=DEFAULT_DPI):
    """Smooth (anti-aliased) RGB preview of a page. dpi may be fractional (fit-to-window)."""
    z = dpi / 72
    pix = page.get_pixmap(matrix=fitz.Matrix(z, z), alpha=False, colorspace=fitz.csRGB)
    return Image.frombytes("RGB", (pix.w, pix.h), pix.samples)


# ---------------------------------------------------------------- CLI
def main(argv=None):
    p = argparse.ArgumentParser(description="Generate IO thermal labels (print layer PDF).")
    p.add_argument("--type", required=True, choices=sorted(cfg.LABEL_TYPES))
    p.add_argument("--start", required=True, help="starting S/N, e.g. IS-4095 or FR-5001-1600")
    p.add_argument("--serials", type=int, default=1, help=f"number of S/Ns (1-{cfg.MAX_SERIALS})")
    p.add_argument("--per", type=int, default=1, help=f"labels per S/N (1-{cfg.MAX_LABELS_PER_SERIAL})")
    p.add_argument("--date", help="manufacture date YYYY-MM-DD (Ink, PEEK); default today")
    p.add_argument("--batch", help="Batch (Carbon Fiber): three pairs, e.g. A4-07-01")
    p.add_argument("--roll", nargs="+", help="Roll ID (Carbon Fiber): one per S/N, or one for all of them")
    p.add_argument("--artwork", action="store_true", help="write the COLOR version instead of the print layer")
    p.add_argument("--template", choices=cfg.TEMPLATE_VARIANTS, default="color",
                   help="color = pre-printed roll (default); mono = plain labels, whole label printed")
    p.add_argument("--dpi", type=int, default=DEFAULT_DPI)
    p.add_argument("--out", help="output PDF path (default: output/<generated name>)")
    a = p.parse_args(argv)
    try:
        date = _dt.date.fromisoformat(a.date) if a.date else None
    except ValueError:
        p.error("--date must look like 2026-06-18")
    try:
        roll = a.roll[0] if a.roll and len(a.roll) == 1 else a.roll
        job = build(a.type, a.start, a.serials, a.per, date=date, batch=a.batch, roll_id=roll, dpi=a.dpi,
                    template=a.template)
    except ValueError as e:
        field_key = getattr(e, "field", None)
        print(f"Error{f' ({field_key})' if field_key else ''}: {e}", file=sys.stderr)
        return 2
    path = a.out or os.path.join("output", default_filename(job, a.artwork))
    export_pdf(job, path, with_artwork=a.artwork)
    for w in job.warnings:
        print(f"Warning: {w}")
    print(f"Wrote {job.total_labels} label(s), {len(job.items)} S/N(s): {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
