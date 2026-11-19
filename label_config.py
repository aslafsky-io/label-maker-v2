"""Per-label-type configuration for the IO Label Maker engine.

Every number here comes from DECISIONS.md section 2 (measured from assets/Thermal Labels.pdf by
tools/inspect_template.py). A new label type or a re-exported template should only need changes here.
Coordinates are PDF points, origin top-left, y down (PyMuPDF), on a 288 x 432 pt page.
"""
from dataclasses import dataclass, field

TEMPLATE_PDF = "assets/Thermal Labels.pdf"
# Full monochrome templates for plain white labels (Adam, 19 Nov 2026; DECISIONS 11): one page per type,
# printed whole. Fields, field frames and the QR sit exactly where they are on the colour templates.
MONO_TEMPLATE_PDF = "assets/monochrome-labels.pdf"
TEMPLATE_VARIANTS = ("color", "mono")   # "color" = pre-printed roll + black layer; "mono" = plain labels
FONT_FILE = "fonts/Montserrat-Regular.ttf"           # DECISIONS 2.3
KERNING_FILE = "assets/kerning_kit_regular.json"    # DECISIONS 2.3
QR_MODULES_FILE = "assets/qr_modules_29x29.txt"     # DECISIONS 2.7

PAGE_SIZE_PT = (288.0, 432.0)
# Zebra ZD421t, part ZD4A043-301E00EZ: 300 dpi printhead (Adam, 18 Nov 2026). Label = 1200 x 1800 dots.
PRINTER_DPI = 300
FONT_SIZE_PT = 9.0
FIT_LIMIT_PT = 110.88          # InDesign frame width, DECISIONS 2.2
TEXT_CMYK_COLOR = (0, 0, 0, 1)  # K only = the template's #231f20 (DECISIONS 2.2, 2.4); COLOR page only
PRINT_RGB_COLOR = (0, 0, 0)     # pure black on the print layer

MAX_SERIALS = 100
MAX_LABELS_PER_SERIAL = 10
FREE_TEXT_MAX_CHARS = 40       # outer cap for Batch / Roll ID; the width check is the real test

# Template QR, identical on all six pages (DECISIONS 2.7)
QR_BBOX = (223.929, 332.110, 267.866, 376.065)
QR_CENTRE = (245.897, 354.087)
QR_TEMPLATE_DRAWINGS = 246     # filled rectangles that make up the template QR
QR_URL = "https://impossible-objects.com/"
QR_MIN_DOTS_PER_MODULE = 3     # dynamic QR: refuse anything smaller


@dataclass(frozen=True)
class FieldSpec:
    key: str                    # "serial", "date", "batch", "roll_id"
    label: str                  # heading on the label
    placeholder: str            # text in the template
    origin: tuple               # (x, baseline y) of the placeholder
    frame: tuple                # InDesign text frame rect: redaction area (DECISIONS 2.2)
    fit_limit: float = FIT_LIMIT_PT


@dataclass(frozen=True)
class LabelType:
    key: str
    name: str                   # display name
    file_tag: str               # used in default file names
    color_page: int             # page index in TEMPLATE_PDF (DECISIONS 2.1)
    print_page: int
    serial_prefix: str
    serial_format: str          # "simple" = PREFIX-NNNN, "cf" = PREFIX-NNNN-SSSS
    serial_suffix: str = ""     # fixed suffix: the operator types only the number (DECISIONS 10)
    mono_page: int = -1         # page index in MONO_TEMPLATE_PDF (DECISIONS 11)
    fields: tuple = field(default_factory=tuple)

    def field(self, key):
        for f in self.fields:
            if f.key == key:
                return f
        raise KeyError(f"{self.name} labels have no {key} field")

    @property
    def field_keys(self):
        return tuple(f.key for f in self.fields)


_RIGHT_TOP = (148.50, 95.44, 259.38, 107.50)
_RIGHT_BOTTOM = (148.50, 130.03, 259.38, 142.08)
_LEFT_TOP = (18.00, 95.44, 128.88, 107.50)
_LEFT_BOTTOM = (18.00, 130.03, 128.88, 142.08)
_TOP_BASELINE = 104.152
_BOTTOM_BASELINE = 138.737

LABEL_TYPES = {
    "ink": LabelType(
        key="ink", name="Ink", file_tag="Ink", color_page=2, print_page=3, mono_page=1,
        serial_prefix="IS", serial_format="simple",
        fields=(
            FieldSpec("serial", "S/N", "IS-4095", (148.50, _TOP_BASELINE), _RIGHT_TOP),
            FieldSpec("date", "Manufacture Date", "6/18/2026", (148.50, _BOTTOM_BASELINE), _RIGHT_BOTTOM),
        )),
    "peek": LabelType(
        key="peek", name="PEEK", file_tag="PEEK", color_page=4, print_page=5, mono_page=2,
        serial_prefix="PM", serial_format="simple",
        fields=(
            FieldSpec("serial", "S/N", "PM-5087", (148.50, _TOP_BASELINE), _RIGHT_TOP),
            FieldSpec("date", "Manufacture Date", "6/18/2026", (148.50, _BOTTOM_BASELINE), _RIGHT_BOTTOM),
        )),
    "cf": LabelType(
        key="cf", name="Carbon Fiber", file_tag="CarbonFiber", color_page=0, print_page=1, mono_page=0,
        serial_prefix="FR", serial_format="cf", serial_suffix="1600",  # FR-NNNN-1600, Adam 18 Nov 2026
        fields=(
            FieldSpec("serial", "S/N", "FR-5001-1600", (18.00, _TOP_BASELINE), _LEFT_TOP),
            FieldSpec("batch", "Batch", "A4-07-01", (148.50, _TOP_BASELINE), _RIGHT_TOP),
            FieldSpec("roll_id", "Roll ID", "Engineering", (18.00, _BOTTOM_BASELINE), _LEFT_BOTTOM),
        )),
}
