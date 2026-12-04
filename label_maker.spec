# PyInstaller spec for "IO Label Maker.exe": one file, windowed (DECISIONS 9).
# Build:  build.bat   (or: .venv\Scripts\python -m PyInstaller --noconfirm --clean label_maker.spec)
# -*- mode: python ; coding: utf-8 -*-
import os

ROOT = os.path.abspath(SPECPATH)

# Everything the app reads at run time, found through resource_path() / sys._MEIPASS.
DATAS = [
    ("assets/Thermal Labels.pdf", "assets"),
    ("assets/monochrome-labels.pdf", "assets"),                     # monochrome templates (DECISIONS 11)
    ("assets/Internal CBAM 2 Ink.pdf", "assets"),                   # CBAM 2 Ink, monochrome only (DECISIONS 19)
    ("assets/External CBAM 2 Ink.pdf", "assets"),
    ("assets/Internal CBAM 2 PEEK.pdf", "assets"),                  # CBAM 2 PEEK, monochrome only (DECISIONS 21)
    ("assets/External CBAM 2 PEEK.pdf", "assets"),
    ("assets/HI RES Bold - io_logo_ico_slicer_black.png", "assets"),  # MONOCHROME button icon
    ("assets/io-circle-mark-600.png", "assets"),
    ("assets/io-circle-mark-light-600.png", "assets"),
    ("assets/io-label-maker.ico", "assets"),
    ("assets/kerning_kit_regular.json", "assets"),
    ("assets/qr_modules_29x29.txt", "assets"),
    ("fonts/Montserrat-Regular.ttf", "fonts"),
    ("fonts/Montserrat-Medium.ttf", "fonts"),
    ("fonts/Montserrat-Bold.ttf", "fonts"),
    ("fonts/Montserrat-OFL.txt", "fonts"),
    ("fonts/font-manifest.json", "fonts"),
]

HIDDEN = [
    "tkcalendar", "babel.numbers", "babel.dates",          # date picker (imported inside a method)
    "win32print", "win32ui", "win32con", "pywintypes",     # printing
    "qrcode", "qrcode.constants",                          # dynamic QR hook (off, imported lazily)
    "PIL.ImageWin",
    "selftest",                                            # runs only with LABELMAKER_SELFTEST set
]

# pymupdf 2.1 depends on these but the app never imports them (DECISIONS 4, 9.3).
EXCLUDES = [
    "pymupdf_layout", "pymupdf4llm", "onnxruntime", "networkx", "psutil", "yaml", "tabulate",
    "cv2", "fontTools", "pytest", "_pytest", "numpy.tests", "PIL.ImageQt", "PyQt5", "PySide2",
    "PySide6", "matplotlib", "pandas", "scipy", "IPython", "jinja2", "sympy",
]

# tkcalendar formats dates through babel; the app uses locale en_US only. Keep babel's global data
# and the en / en_US / root locales, drop the other ~800 locale files.
BABEL_KEEP = {"en.dat", "en_US.dat", "root.dat"}

a = Analysis(
    ["app.py"],
    pathex=[ROOT],
    binaries=[],
    datas=[(os.path.join(ROOT, src), dst) for src, dst in DATAS],
    hiddenimports=HIDDEN,
    hookspath=[],
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
)


# Files the pymupdf hook copies wholesale that the app never loads: the layout package's ONNX
# models (pymupdf/layout, about 51 MB) and MuPDF's C++ developer files (pymupdf/mupdf-devel).
# Pillow's AVIF codec (_avif, about 8 MB) is optional in Pillow and unused here.
DROP_PREFIXES = ("pymupdf/layout/", "pymupdf/mupdf-devel/")
DROP_NAMES = ("_avif.",)


def _keep(entry):
    dest = entry[0].replace("\\", "/")
    if "babel/locale-data/" in dest:
        return os.path.basename(dest) in BABEL_KEEP
    if dest.startswith(DROP_PREFIXES) or dest.endswith(".lib"):
        return False
    if any(n in os.path.basename(dest) for n in DROP_NAMES):
        return False
    return True


a.datas = [d for d in a.datas if _keep(d)]
a.binaries = [d for d in a.binaries if _keep(d)]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="IO Label Maker",
    icon=os.path.join(ROOT, "assets", "io-label-maker.ico"),
    console=False,
    debug=False,
    strip=False,
    upx=False,          # UPX-packed exes trip antivirus scanners more often
    runtime_tmpdir=None,
    bootloader_ignore_signals=False,
    disable_windowed_traceback=False,
)
