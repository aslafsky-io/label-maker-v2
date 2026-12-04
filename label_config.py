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

MAX_SERIALS = 10              # per GENERATE (Adam, 2 Dec 2026; was 100), DECISIONS 18
MAX_LABELS_PER_SERIAL = 6     # copies of each S/N (Adam, 2 Dec 2026; was 10)
FREE_TEXT_MAX_CHARS = 40       # outer cap for Roll ID; the width check is the real test
BATCH_PARTS = 3                # Batch = three pairs of letters/digits, "A4-07-01" (Adam, 2 Dec 2026)
BATCH_PART_LEN = 2

# Template QR, identical on all six pages (DECISIONS 2.7)
QR_BBOX = (223.929, 332.110, 267.866, 376.065)
QR_CENTRE = (245.897, 354.087)
QR_TEMPLATE_DRAWINGS = 246     # filled rectangles that make up the template QR
QR_URL = "https://impossible-objects.com/"  # what the template's own QR holds (no longer printed)
# Per-S/N QR (Adam, 2 Dec 2026; DECISIONS 16): a JSON object of the label's main information. The
# smallest module the engine will print, by physical size so it means the same at 300 and 203 dpi:
# 3 dots at 300 dpi (0.254 mm) and 2 dots at 203 dpi (0.250 mm) pass, 2 dots at 300 dpi do not.
QR_MIN_MODULE_MM = 0.25
# Where the per-S/N QR may go (Adam, 2 Dec 2026; DECISIONS 17): the template QR's box made 2 mm larger
# at the top and bottom and 4 mm larger on the left; the right edge stays where it was (7.10 mm from
# the label edge), and the code is drawn flush with it, centred top to bottom. 55.28 pt (230 dots at
# 300 dpi) square; checked clear of everything on all nine template pages.
_MM = 72 / 25.4
QR_AREA = (QR_BBOX[0] - 4 * _MM, QR_BBOX[1] - 2 * _MM, QR_BBOX[2], QR_BBOX[3] + 2 * _MM)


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
    mono_page: int = -1         # page index in mono_pdf (DECISIONS 11)
    fields: tuple = field(default_factory=tuple)
    # --- added for the CBAM 2 Ink labels (DECISIONS 19) ---
    mono_pdf: str = MONO_TEMPLATE_PDF  # the monochrome template file this type's mono_page is in
    serial_sep: str = "-"       # between prefix and number: "IS-4095"; "" gives "BC001"
    serial_digits: int = 4      # zero-padded width of the number
    serial_max: int = 99999     # highest number; past 10**digits - 1 prints wider with a warning
    serial_affix: bool = False  # show the fixed prefix (and suffix) beside the box; type only digits
    id_name: str = "S/N"        # what the numbered field is called in the window and messages
    id_plural: str = "S/Ns"
    labels_per_id: int = 0      # 0 = the operator chooses labels per ID; n = always n (field hidden)
    ghs_text: bool = False      # engine prints PLACE GHS STICKER HERE (mono page only; the CBAM 2
                                # templates carry it themselves)

    @property
    def mono_only(self):
        """No colour (pre-printed roll) version: printed only on plain labels."""
        return self.color_page < 0
    # QR content (DECISIONS 16), in label order: (JSON key, field key or None, fixed value). A field
    # key takes that S/N's value; None takes the fixed text printed on the template. Everything under
    # "Details" stays off the QR. Keys are the label's own headings.
    qr_info: tuple = field(default_factory=tuple)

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
        serial_prefix="IS", serial_format="simple", ghs_text=True,
        fields=(
            FieldSpec("serial", "S/N", "IS-4095", (148.50, _TOP_BASELINE), _RIGHT_TOP),
            FieldSpec("date", "Manufacture Date", "6/18/2026", (148.50, _BOTTOM_BASELINE), _RIGHT_BOTTOM),
        ),
        qr_info=(("Product Name", None, "CBAM INK"), ("S/N", "serial", None),
                 ("Manufacture Date", "date", None), ("Product ID", None, "IO-001-039C"),
                 ("Ink Volume", None, "8 L"))),
    "peek": LabelType(
        key="peek", name="PEEK", file_tag="PEEK", color_page=4, print_page=5, mono_page=2,
        serial_prefix="PM", serial_format="simple",
        fields=(
            FieldSpec("serial", "S/N", "PM-5087", (148.50, _TOP_BASELINE), _RIGHT_TOP),
            FieldSpec("date", "Manufacture Date", "6/18/2026", (148.50, _BOTTOM_BASELINE), _RIGHT_BOTTOM),
        ),
        qr_info=(("Product Name", None, "CBAM PEEK"), ("S/N", "serial", None),
                 ("Manufacture Date", "date", None), ("Product ID", None, "IO-017-0002B"),
                 ("Net. Weight", None, "23 KG"))),
    "cf": LabelType(
        key="cf", name="Carbon Fiber", file_tag="CarbonFiber", color_page=0, print_page=1, mono_page=0,
        serial_prefix="FR", serial_format="cf", serial_suffix="1600",  # FR-NNNN-1600, Adam 18 Nov 2026
        fields=(
            FieldSpec("serial", "S/N", "FR-5001-1600", (18.00, _TOP_BASELINE), _LEFT_TOP),
            FieldSpec("batch", "Batch", "A4-07-01", (148.50, _TOP_BASELINE), _RIGHT_TOP),
            FieldSpec("roll_id", "Roll ID", "Engineering", (18.00, _BOTTOM_BASELINE), _LEFT_BOTTOM),
        ),
        qr_info=(("Product Name", None, "CBAM Carbon Fiber"), ("S/N", "serial", None), ("Batch", "batch", None),
                 ("Roll ID", "roll_id", None), ("Grammage", None, "17 g/m2"),
                 ("Dimensions", None, "0.513 W x 1600 L (m)"), ("Type", None, "Non-Woven Veil"))),
    # CBAM 2 Ink (Adam, 3 Dec 2026; DECISIONS 19): monochrome only, one single-page PDF each. Same
    # field places, frames, rules and QR as the CBAM 25 Ink label; the templates print the grey
    # "PLACE GHS STICKER HERE" themselves.
    "ink2_int": LabelType(
        key="ink2_int", name="CBAM 2 Ink (internal)", file_tag="Ink-CBAM2-Internal",
        color_page=-1, print_page=-1, mono_page=0, mono_pdf="assets/Internal CBAM 2 Ink.pdf",
        serial_prefix="BC", serial_format="simple", serial_sep="", serial_digits=3, serial_max=999,
        serial_affix=True, id_name="Bag ID", id_plural="ink bags", labels_per_id=1,
        fields=(
            FieldSpec("serial", "Bag ID", "BC001", (148.50, _TOP_BASELINE), _RIGHT_TOP),
            FieldSpec("date", "Manufacture Date", "6/18/2026", (148.50, _BOTTOM_BASELINE), _RIGHT_BOTTOM),
        ),
        qr_info=(("Product Name", None, "CBAM 2 INK"), ("Bag ID", "serial", None),
                 ("Manufacture Date", "date", None), ("Product ID", None, "IN-2058-1"),
                 ("Ink Volume", None, "1 L"))),
    "ink2_ext": LabelType(
        key="ink2_ext", name="CBAM 2 Ink (external)", file_tag="Ink-CBAM2-External",
        color_page=-1, print_page=-1, mono_page=0, mono_pdf="assets/External CBAM 2 Ink.pdf",
        serial_prefix="IS", serial_format="simple", serial_affix=True,
        id_name="Ink Mix ID", id_plural="Ink Mix IDs",
        fields=(
            FieldSpec("serial", "Ink Mix", "IS-0001", (148.50, _TOP_BASELINE), _RIGHT_TOP),
            FieldSpec("date", "Manufacture Date", "6/18/2026", (148.50, _BOTTOM_BASELINE), _RIGHT_BOTTOM),
        ),
        qr_info=(("Product Name", None, "CBAM 2 INK"), ("Ink Mix", "serial", None),
                 ("Manufacture Date", "date", None), ("Product ID", None, "IN-2058-1"),
                 ("Ink Volume", None, "1 L"))),
    # CBAM 2 PEEK (Adam, 4 Dec 2026; DECISIONS 21): the same rules as CBAM 2 Ink, under PEEK, with no
    # GHS text. Same field places, frames, black box and QR as the monochrome CBAM 25 PEEK label.
    "peek2_int": LabelType(
        key="peek2_int", name="CBAM 2 PEEK (internal)", file_tag="PEEK-CBAM2-Internal",
        color_page=-1, print_page=-1, mono_page=0, mono_pdf="assets/Internal CBAM 2 PEEK.pdf",
        serial_prefix="J-PE-SV", serial_format="simple", serial_digits=3, serial_max=999,
        serial_affix=True, id_name="Jug ID", id_plural="jugs", labels_per_id=1,
        fields=(
            FieldSpec("serial", "Jug ID", "J-PE-SV-001", (148.50, _TOP_BASELINE), _RIGHT_TOP),
            FieldSpec("date", "Manufacture Date", "6/18/2026", (148.50, _BOTTOM_BASELINE), _RIGHT_BOTTOM),
        ),
        qr_info=(("Product Name", None, "CBAM 2 PEEK"), ("Jug ID", "serial", None),
                 ("Manufacture Date", "date", None), ("Product ID", None, "PW-2049-1"),
                 ("Net. Weight", None, "1.5 KG"))),
    "peek2_ext": LabelType(
        key="peek2_ext", name="CBAM 2 PEEK (external)", file_tag="PEEK-CBAM2-External",
        color_page=-1, print_page=-1, mono_page=0, mono_pdf="assets/External CBAM 2 PEEK.pdf",
        serial_prefix="PM", serial_format="simple", serial_affix=True,
        fields=(
            FieldSpec("serial", "S/N", "PM-5087", (148.50, _TOP_BASELINE), _RIGHT_TOP),
            FieldSpec("date", "Manufacture Date", "6/18/2026", (148.50, _BOTTOM_BASELINE), _RIGHT_BOTTOM),
        ),
        qr_info=(("Product Name", None, "CBAM 2 PEEK"), ("S/N", "serial", None),
                 ("Manufacture Date", "date", None), ("Product ID", None, "PW-2049-1"),
                 ("Net. Weight", None, "1.5 KG"))),
}

# "PLACE GHS STICKER HERE" (Adam, 3 Dec 2026; DECISIONS 19): on monochrome Ink labels, in grey. The
# CBAM 2 templates have it; on monochrome CBAM 25 the engine draws it the same way: kit Montserrat
# Regular 12 pt, colour #5d5e5f, each line centred where the CBAM 2 templates centre it.
GHS_LINES = ("PLACE GHS", "STICKER HERE")
GHS_BASELINES = (352.408, 366.808)
GHS_CENTRE_X = 79.0            # centre of both lines on the CBAM 2 templates (pt)
GHS_SIZE_PT = 12.0
GHS_RGB = (0x5d / 255, 0x5e / 255, 0x5f / 255)
# The Zebra prints only black dots, so grey is printed as an even 50 % dot pattern inside this area
# (vector greys between GHS_GREY_LUM, never the black box or anything near-black).
GHS_RECT = (28.0, 336.0, 130.0, 376.0)
GHS_GREY_LUM = (70, 200)
