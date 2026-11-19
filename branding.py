"""Impossible Objects brand tokens for the IO Label Maker.

Adapted from docs/standards/branding.py (the CBAM Print Check / Slicer module) per
TK_INTERFACE_RULES.md and IO Software Design Standards 1.4. This is the ONLY file in the app
that holds colour hex values; theme.py and app.py read every colour, font and size from here.

Differences from the reference module (DECISIONS.md section 6):
- Two appearances. ROLES["dark"] and ROLES["light"] map semantic roles (window, panel, field,
  text, ...) to palette tokens; light follows software-design-standards section 7.
- Fonts and logos live in this project's fonts/ and assets/ folders and are found through
  resource_path(), so the same code works from source and from a PyInstaller one-file .exe.
- Rockwell Nova / FONT_TITLE are dropped: the app uses Montserrat only (Typography 1.1 allows
  Montserrat with preserved hierarchy when the display face is not packaged).
"""
import os
import sys

APP_NAME = "Label Maker"
COMPANY_NAME = "IMPOSSIBLE OBJECTS"
APP_USER_MODEL_ID = "ImpossibleObjects.LabelMaker.2"


def resource_path(rel):
    """Path to a bundled file, from source or from a PyInstaller one-file build."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


# -----------------------------------------------------------------------------
# Palette (IO Identity Master 2.4, section 3; TK_INTERFACE_RULES section 2)
# -----------------------------------------------------------------------------
IO_YELLOW = "#ffc843"
IO_YELLOW_HOVER = "#e6b43c"
IO_BLACK = "#141413"
CF_BLACK = "#343333"
CF_GREY = "#545759"
MAGENTA = "#9e3867"
TEAL = "#61b4b7"
TEAL_QUIET = "#486d6e"
LIGHT_GREY = "#c1bfbb"
SILVER = "#d2d0cc"
OFF_WHITE = "#f7f6f4"
WHITE = "#ffffff"

# -----------------------------------------------------------------------------
# Semantic roles per appearance. theme.py and app.py ask for roles, never palette names.
#
#   window      the window and header background
#   panel       a card one step up (the preview pane, the warning strip)
#   field       entry / combobox / spinbox background
#   border      boundary of a control a user must find (>= 3:1 against its background)
#   rule        decorative hairlines and dividers
#   text        primary text
#   muted       captions, hints, secondary buttons at rest
#   disabled    text of a disabled control (dimmer than rest, still legible)
#   focus       focus ring and hover frame/text on controls
#   cta, cta_hover, cta_text      the one Yellow primary action
#   select, select_text           selection (dropdown list, calendar day)
#   error, error_text             inline error strip (Magenta fill, white text; 6.5:1)
#   warn_accent                   3 px accent at the left of the warning strip
#   toggle_on, toggle_on_text, toggle_on_border   an "on" toggle (Teal Quiet in a Teal frame)
#   progress                      busy bar
#   label_edge                    1 px outline drawn round the label in the preview
#
# Light-mode notes (DECISIONS 6.3): IO Yellow on White is about 1.5:1, below the 3:1 needed for
# a focus indicator or hover frame, so in light mode focus/hover use IO Black. Yellow stays the
# CTA fill (its IO Black text is 12:1).
# -----------------------------------------------------------------------------
ROLES = {
    "dark": {
        "window": IO_BLACK, "panel": CF_BLACK, "field": IO_BLACK,
        "border": CF_GREY, "rule": CF_GREY,
        "text": OFF_WHITE, "muted": LIGHT_GREY, "disabled": CF_GREY,
        "focus": IO_YELLOW,
        "cta": IO_YELLOW, "cta_hover": IO_YELLOW_HOVER, "cta_text": IO_BLACK,
        "cta_disabled": CF_BLACK, "cta_disabled_text": CF_GREY,
        "select": IO_YELLOW, "select_text": IO_BLACK,
        "error": MAGENTA, "error_text": WHITE,
        "warn_accent": IO_YELLOW,
        "toggle_on": TEAL_QUIET, "toggle_on_text": OFF_WHITE, "toggle_on_border": TEAL,
        "progress": TEAL,
        "label_edge": CF_GREY,
        "calendar_other_month": CF_GREY,
    },
    "light": {
        "window": OFF_WHITE, "panel": WHITE, "field": WHITE,
        "border": CF_GREY, "rule": SILVER,
        "text": IO_BLACK, "muted": CF_GREY, "disabled": LIGHT_GREY,
        "focus": IO_BLACK,
        "cta": IO_YELLOW, "cta_hover": IO_YELLOW_HOVER, "cta_text": IO_BLACK,
        "cta_disabled": SILVER, "cta_disabled_text": CF_GREY,
        "select": IO_YELLOW, "select_text": IO_BLACK,
        "error": MAGENTA, "error_text": WHITE,
        "warn_accent": IO_YELLOW,
        "toggle_on": TEAL_QUIET, "toggle_on_text": OFF_WHITE, "toggle_on_border": TEAL,
        "progress": TEAL,
        "label_edge": SILVER,
        "calendar_other_month": LIGHT_GREY,
    },
}

# Header logo: the dark artwork reads on a light window, the light artwork on a dark one
# (DECISIONS 2.8).
CIRCLE_MARK = {
    "light": resource_path(os.path.join("assets", "io-circle-mark-600.png")),
    "dark": resource_path(os.path.join("assets", "io-circle-mark-light-600.png")),
}
# Adam's black outline "bug" (the logo used on the monochrome templates). Icon on the MONOCHROME
# template button, tinted to the button's text colour from its alpha (DECISIONS 11.4).
MONO_BUG = resource_path(os.path.join("assets", "HI RES Bold - io_logo_ico_slicer_black.png"))

# The Label Maker's .ico (16 to 256 px, built by tools/make_icon.py; DECISIONS 9.2): window,
# dialogs, taskbar and the .exe.
APP_ICON = resource_path(os.path.join("assets", "io-label-maker.ico"))

# -----------------------------------------------------------------------------
# Typography: Montserrat only, in named roles. Sizes are NEGATIVE (Tk pixels) at UI scale 1.0
# and are multiplied by set_ui_scale(). Read FONT_* at widget-build time, never at import.
# -----------------------------------------------------------------------------
FONT_UI = "Montserrat"
FONT_UI_MEDIUM = "Montserrat Medium"
FONT_DIR = resource_path("fonts")
MONTSERRAT_FILES = {
    "regular": os.path.join(FONT_DIR, "Montserrat-Regular.ttf"),
    "medium": os.path.join(FONT_DIR, "Montserrat-Medium.ttf"),
    "bold": os.path.join(FONT_DIR, "Montserrat-Bold.ttf"),
}

UI_SCALE = 1.0

_FONT_BASE = {
    "FONT_COMPANY": (FONT_UI, -15, "bold"),        # IMPOSSIBLE OBJECTS in the header
    "FONT_APP_NAME": (FONT_UI, -15),               # "Label Maker", quieter subtitle
    "FONT_PANEL_TITLE": (FONT_UI, -14, "bold"),    # section headings, ALL CAPS
    "FONT_BODY": (FONT_UI, -13),                   # body and field values (TkTextFont)
    "FONT_BODY_MEDIUM": (FONT_UI_MEDIUM, -12),     # hints
    "FONT_LABEL": (FONT_UI, -11, "bold"),          # field captions, ALL CAPS
    "FONT_BUTTON": (FONT_UI, -12, "bold"),         # buttons, ALL CAPS
    "FONT_STATUS": (FONT_UI, -12),                 # status line, warnings, errors
    "FONT_SMALL": (FONT_UI, -11),                  # preview caption
    "FONT_CALENDAR": (FONT_UI, -13),               # date picker days
}


def _scaled_font(spec, scale):
    fam, size = spec[0], spec[1]
    return (fam, -max(1, int(round(abs(size) * scale)))) + tuple(spec[2:])


def set_ui_scale(scale):
    """Scale every font role and px() by dpi/96 (clamped 1.0 to 4.0). Safe to call again."""
    global UI_SCALE
    UI_SCALE = min(4.0, max(1.0, float(scale)))
    g = globals()
    for name, spec in _FONT_BASE.items():
        g[name] = _scaled_font(spec, UI_SCALE)


def px(n):
    """n pixels at UI scale 1.0, at the current scale (at least 1)."""
    return max(1, int(round(n * UI_SCALE)))


FONT_COMPANY = FONT_APP_NAME = FONT_PANEL_TITLE = FONT_BODY = FONT_BODY_MEDIUM = None
FONT_LABEL = FONT_BUTTON = FONT_STATUS = FONT_SMALL = FONT_CALENDAR = None
set_ui_scale(1.0)

# Layout constants at UI scale 1.0 (always pass through px()).
MIN_W, MIN_H = 960, 540         # fits a 1366x768 screen at 125 % (1200 x 675 + title bar)
FIRST_W, FIRST_H = 1180, 720
HEADER_H = 56
MARK_SIZE = 32
FORM_W = 400
PAD = 16


def load_bundled_fonts():
    """Register the bundled Montserrat faces for THIS PROCESS only (FR_PRIVATE): no install,
    no admin rights, nothing left behind. Call before the first Tk window. Returns the number
    of faces loaded; 0 is not fatal (Tk falls back to a system face)."""
    if sys.platform != "win32":
        return 0
    try:
        import ctypes
        add_font = ctypes.windll.gdi32.AddFontResourceExW
        add_font.argtypes = [ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]
        add_font.restype = ctypes.c_int
    except (AttributeError, OSError):
        return 0
    FR_PRIVATE = 0x10
    loaded = 0
    for path in MONTSERRAT_FILES.values():
        if os.path.isfile(path):
            try:
                loaded += bool(add_font(path, FR_PRIVATE, None))
            except OSError:
                pass
    return loaded
