"""Impossible Objects brand tokens.

Single source of truth for colors, fonts, and brand asset paths used by the
slicer GUI. Values transcribed from the IO Identity Master 2026 reference,
section 02 (Typography), 03 (Color Palette), and 05 (UI Component Patterns).
"""

import os
import sys

# -----------------------------------------------------------------------------
# Primary brand colors (section 03)
# -----------------------------------------------------------------------------
IO_YELLOW = "#ffc843"   # Primary action color: CTA, active nav, highlights, metric accents
IO_BLACK = "#141413"    # Topbar background, primary text, wordmark base

# -----------------------------------------------------------------------------
# Secondary brand colors
# -----------------------------------------------------------------------------
CF_BLACK = "#343333"
CF_GREY = "#545759"
MAGENTA = "#9e3867"
TEAL = "#61b4b7"

# -----------------------------------------------------------------------------
# Neutral colors
# -----------------------------------------------------------------------------
LIGHT_GREY = "#c1bfbb"
SILVER = "#d2d0cc"
OFF_WHITE = "#f7f6f4"
WHITE = "#ffffff"

# Card / divider hairline (section 05: card border 1px solid #e8e6e2)
CARD_BORDER = "#e8e6e2"

# -----------------------------------------------------------------------------
# Semantic / status colors (section 03). Each entry: (background, text).
# Keys are the canonical status names used by the GUI state machine.
# -----------------------------------------------------------------------------
STATUS_COLORS = {
    "ok":       ("#EAF3DE", "#2d6b0a"),  # Success: build passed, file ready
    "warning":  ("#FAEEDA", "#7a4a0a"),  # Review: sparse data, review needed
    "flag":     ("#FAECE7", "#7a2e10"),  # Wabash: anomaly, naming error
    "critical": ("#fdf5f4", "#c0392b"),  # Error: missing data, invalid file
    "info":     ("#e8f7f7", "#1a6668"),  # Projected: CBAM 25 projected recipes
}


def status_bg(name):
    """Background color for a semantic status name (default: info)."""
    return STATUS_COLORS.get(name, STATUS_COLORS["info"])[0]


def status_fg(name):
    """Text color for a semantic status name (default: info)."""
    return STATUS_COLORS.get(name, STATUS_COLORS["info"])[1]


# -----------------------------------------------------------------------------
# Dark theme surface tokens.
#
# The GUI runs in dark mode. Every surface/text role below maps to an existing
# brand color (section 03) -- no invented shades -- so the app stays on-brand:
#   app background  -> IO Black      (the manual's hero panels are IO Black)
#   elevated cards  -> CF-Black      (sits one step above the black app bg)
#   input fields    -> CF-Black
#   hairline border -> CF-Grey
#   primary text    -> Off-White
#   muted text      -> Light Grey
#   accent / CTA    -> IO Yellow (unchanged; reads on dark)
# -----------------------------------------------------------------------------
DARK_BG = IO_BLACK          # window / app background
DARK_SURFACE = CF_BLACK     # cards, topbar inner, elevated panels
DARK_FIELD = CF_BLACK       # entry / combobox field background
DARK_BORDER = CF_GREY       # hairline borders / dividers
DARK_TEXT = OFF_WHITE       # primary text
DARK_TEXT_MUTED = LIGHT_GREY  # secondary / helper text
DARK_ACCENT = IO_YELLOW     # CTA, active nav, highlights

# IO Yellow's hover / pressed shade. It was typed inline in several styles
# (Main.TButton, SendReady, the checker's keypad); one token now.
IO_YELLOW_HOVER = "#e6b43c"

# (fill, text on the fill) per assessment kind: the one place the four status
# meanings are written down, so the Live Outfeed Checker's verdict block, its
# status pill and its history rail cannot drift apart. Teal = fine, IO Yellow =
# needs a look, Magenta = wrong, CF-Black = nothing to judge. Keys match
# live_outfeed.analysis.assess().kind.
KIND_COLOURS = {
    'info': (DARK_SURFACE, DARK_TEXT),
    'good': (TEAL, IO_BLACK),
    'warn': (DARK_ACCENT, IO_BLACK),
    'bad': (MAGENTA, WHITE),
}

# A recessive 'good': Teal mixed 45% into CF-Black. The review video's
# cartridge strip and per-cartridge tiles hold dozens of bands, nearly all
# fine; at full Teal they drown the few CHECK / BAD bands, so 'good' steps
# back and Yellow / Magenta carry the eye. Same meaning, quieter. Text on it
# is DARK_TEXT.
TEAL_QUIET = "#486d6e"

# -----------------------------------------------------------------------------
# Typography (section 02). The brand pairing is Rockwell Nova (display) +
# Montserrat (body/UI). Both families are installed on the system; FONT_DISPLAY
# falls back through the documented chain if Rockwell Nova is ever missing.
#
# Sizes are NEGATIVE on purpose: Tk treats a negative font size as pixels, so
# these match the manual's px specs directly (positive would be points).
#
# DPI SCALING: the base px sizes below are for a 96-dpi (100%) display. Tk's
# `tk scaling` only scales POINT sizes, never pixel sizes, so on a HiDPI/4K
# panel these would render tiny. `set_ui_scale(dpi/96)` -- called once at
# startup from cbam_slicer_app before the UI is built -- multiplies every UI
# font by the display's scale factor. Consumers read branding.FONT_* at
# widget-build time (never captured at import), so the scaled values flow
# everywhere, including the ttk styles built in set_styles(). Print-output
# fonts are unaffected: page_margin / slicefileclassv2 use their own TrueType
# sizes, so slice BMPs stay bit-exact regardless of screen DPI.
# -----------------------------------------------------------------------------
FONT_DISPLAY = 'Rockwell Nova'   # headings / display (section 02)
FONT_UI = 'Montserrat'           # body / UI; has a bold face for weight 700
FONT_UI_MEDIUM = 'Montserrat Medium'  # weight 500 (helper / hint text)

UI_SCALE = 1.0   # current UI font scale factor (dpi/96); see set_ui_scale()

# Base role tuples (family, px_size_at_96dpi[, weight]) per section 02. The
# public FONT_* names are derived from these by set_ui_scale(); edit sizes
# HERE, not on the public names (set_ui_scale overwrites those).
_FONT_BASE = {
    'FONT_TITLE': (FONT_DISPLAY, -17, 'bold'),    # card / section headings
    'FONT_PANEL_TITLE': (FONT_UI, -17, 'bold'),   # headings, Montserrat variant
    'FONT_BODY': (FONT_UI, -12),                   # body & field text, 12px
    'FONT_BODY_MEDIUM': (FONT_UI_MEDIUM, -12),     # helper / hint, 500 Medium
    'FONT_LABEL': (FONT_UI, -11, 'bold'),          # form labels, Bold ALL CAPS
    'FONT_BUTTON': (FONT_UI, -11, 'bold'),         # buttons, Bold ALL CAPS
    'FONT_NAV': (FONT_UI, -11, 'bold'),            # nav tabs, Bold ALL CAPS
    'FONT_STATUS': (FONT_UI, -12),                 # status line, Regular
    'FONT_PILL': (FONT_UI, -10, 'bold'),           # status pills, Bold ALL CAPS
    # The Live Outfeed Checker's history rail (task #32):
    'FONT_SMALL': (FONT_UI, -11),                  # rail detail lines, notes
    'FONT_TICK': (FONT_UI, -10),                   # times, axis labels, footer, header count
    'FONT_BADGE': (FONT_UI, -9, 'bold'),           # REPRINT / REPRINTED / PAUSED HERE
}


def _scaled_font(spec, scale):
    """(family, px_size[, weight]) with px_size multiplied by scale, kept
    negative (Tk pixel size) and at least 1px."""
    fam, size = spec[0], spec[1]
    px = -max(1, int(round(abs(size) * scale)))
    return (fam, px) + tuple(spec[2:])


def set_ui_scale(scale):
    """Scale every UI font to the display DPI. ``scale`` is dpi/96 -- 1.0 at
    100%, 1.5 at 150%, 2.0 at 200%. Clamped to a sane range. Mutates the
    FONT_* module globals in place; call ONCE before the UI is built. Safe to
    re-call (always derives from _FONT_BASE, so it never compounds)."""
    global UI_SCALE
    UI_SCALE = min(4.0, max(0.5, float(scale)))
    g = globals()
    for name, spec in _FONT_BASE.items():
        g[name] = _scaled_font(spec, UI_SCALE)


def px(n):
    """``n`` pixels at UI scale 1.0, at the current UI scale (at least 1).

    For fixed-pixel layout sizes (pane widths, bar heights, icon sizes): both
    apps are DPI aware (README #36), so a window is in real pixels and a size
    that should look the same on a 200% screen must grow with the fonts. At
    1.0 it returns ``n`` unchanged, so a 100% screen is untouched."""
    return max(1, int(round(n * UI_SCALE)))


# Populate the public FONT_* names at 1.0 so `import branding` works
# standalone (headless tools, tests) before any set_ui_scale() call.
FONT_TITLE = FONT_PANEL_TITLE = FONT_BODY = FONT_BODY_MEDIUM = None
FONT_LABEL = FONT_BUTTON = FONT_NAV = FONT_STATUS = FONT_PILL = None
FONT_SMALL = FONT_TICK = FONT_BADGE = None
set_ui_scale(1.0)

# -----------------------------------------------------------------------------
# UI pattern constants (section 05)
# -----------------------------------------------------------------------------
TOPBAR_HEIGHT = 50          # section 05: logo row height 46-50px
CARD_ACCENT_THICKNESS = 3   # section 05: accent top border 3px solid IO Yellow
CARD_PAD = 16               # section 05: card padding 14-18px

# -----------------------------------------------------------------------------
# Brand asset paths. Logo/icon files are copied into data/branding/ alongside
# this module. ICONS_SRC points at the canonical .ico set shipped in the repo.
# -----------------------------------------------------------------------------
_DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
_BRANDING_DIR = os.path.join(_DATA_DIR, "branding")

# White-text logo for the dark (IO Black) topbar.
LOGO_WHITE = os.path.join(_BRANDING_DIR, "IO_Logo_2020_White-Text.png")
# Window / exe icons (.ico). Each app has its own so the two tell apart on a
# taskbar (user, 2026-10-28).
#: The CBAM Slicer: the black-and-white ring mark. A multi-size .ico (256,
#: 128, 64, 48, 32, 24, 16) built with Pillow LANCZOS from the user's 256 px
#: original, which is kept for provenance at
#: docs/branding/io_logo_ico_slicer_256_src.ico -- not here, because both
#: specs ship this whole folder.
SLICER_ICON = os.path.join(_BRANDING_DIR, "io_logo_ico_slicer.ico")
#: The Live Outfeed Checker (Print Check): the yellow outline. Also its tray
#: icon (#90).
CHECKER_ICON = os.path.join(_BRANDING_DIR, "io_logo_ico_slicer_yellow.ico")
#: The pre-split name, from when both apps shared the yellow icon. An alias of
#: CHECKER_ICON for any caller (tool, skill) not moved to a named icon; new
#: code picks SLICER_ICON or CHECKER_ICON.
WINDOW_ICON = CHECKER_ICON

#: Brand typefaces shipped beside the logos. Montserrat is SIL Open Font
#: License, so redistributing it inside our executables is explicitly allowed
#: (OFL.txt travels with the faces). Rockwell Nova -- FONT_TITLE/FONT_DISPLAY
#: -- is Monotype commercial and is deliberately NOT bundled; where it is
#: absent Tk falls back, which is cosmetic.
FONT_DIR = os.path.join(_BRANDING_DIR, "fonts")
#: The Montserrat faces in FONT_DIR, by weight. Headless renderers (the review
#: video, slicing.review_frames) load these by path with PIL -- no Tk, no
#: installed font -- so they render the same from source and frozen.
MONTSERRAT_FILES = {
    'regular': os.path.join(FONT_DIR, "Montserrat-Regular.ttf"),
    'medium': os.path.join(FONT_DIR, "Montserrat-Medium.ttf"),
    'bold': os.path.join(FONT_DIR, "Montserrat-Bold.ttf"),
}


def load_bundled_fonts():
    """Register the bundled faces for THIS PROCESS only, and say how many.

    Uses AddFontResourceEx with FR_PRIVATE, so a frozen build renders in the
    brand face on a machine where nobody installed it: no installer, no admin
    rights, and nothing left behind when the process exits. Call it before the
    first Tk window, since that is when font families get resolved.

    Returning 0 is not a failure -- Tk just falls back to a system face, which
    costs appearance and nothing else, so this never raises.
    """
    if sys.platform != "win32" or not os.path.isdir(FONT_DIR):
        return 0
    try:
        import ctypes
        add_font = ctypes.windll.gdi32.AddFontResourceExW
    except (AttributeError, OSError):
        return 0
    FR_PRIVATE = 0x10
    loaded = 0
    for name in sorted(os.listdir(FONT_DIR)):
        if name.lower().endswith((".ttf", ".otf")):
            try:
                loaded += bool(add_font(os.path.join(FONT_DIR, name),
                                        FR_PRIVATE, 0))
            except OSError:
                pass
    return loaded


def asset_exists(path):
    """True if a brand asset file is present on disk."""
    return bool(path) and os.path.isfile(path)
