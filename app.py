"""IO Label Maker v2: desktop window (Tkinter).

Fills in thermal labels with labelgen.py and shows them. Follows docs/standards/
(TK_INTERFACE_RULES.md, software-design-standards.md, identity-master.md, typography.md).
Colours, fonts and sizes come from branding.py; every ttk style from theme.py.
Run:  .venv\\Scripts\\pythonw app.py
"""
import ctypes
import datetime as dt
import json
import multiprocessing
import os
import queue
import sys
import tempfile
import threading
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, ttk

from PIL import Image, ImageTk

import branding as b
import label_config as cfg
import labelgen as lg
import theme
import updater
import zebra

APPEARANCES = ("System", "Light", "Dark")
TYPE_ORDER = ("ink", "peek", "cf")  # the LABEL TYPE list
TYPE_NAMES = {k: cfg.LABEL_TYPES[k].name for k in TYPE_ORDER}
# Ink and PEEK have three labels each (DECISIONS 19, 21): CBAM 25 (the original) and CBAM 2, internal
# or external, picked with buttons under LABEL TYPE. The list still says "Ink" / "PEEK" for all three.
# Each family: (CBAM 25, CBAM 2 internal, CBAM 2 external).
FAMILIES = {"ink": ("ink", "ink2_int", "ink2_ext"), "peek": ("peek", "peek2_int", "peek2_ext")}
ALL_TYPE_KEYS = TYPE_ORDER + tuple(k for keys in FAMILIES.values() for k in keys[1:])


def base_type(key):
    """The LABEL TYPE list entry for a label type key: every Ink label is "ink", every PEEK "peek"."""
    return next((fam for fam, keys in FAMILIES.items() if key in keys), key)


# Placeholder in the S/N box. Carbon Fiber shows FR- and -1600 fixed beside the box, so only the
# number is typed (DECISIONS 10); so do CBAM 2 ("BC", "IS-", "J-PE-SV-", "PM-").
SERIAL_EXAMPLE = {"ink": "IS-4095", "peek": "PM-5087", "cf": "5001", "ink2_int": "001", "ink2_ext": "0001",
                  "peek2_int": "001", "peek2_ext": "0001"}
SERIAL_HINT_EXAMPLE = {"ink": "IS-4095", "peek": "PM-5087", "cf": "5001 (it prints as FR-5001-1600)",
                       "ink2_int": "001 (it prints as BC001)", "ink2_ext": "0001 (it prints as IS-0001)",
                       "peek2_int": "001 (it prints as J-PE-SV-001)", "peek2_ext": "0001 (it prints as PM-0001)"}
# Batch and Roll ID show only errors; the 40-character cap is enforced in the widget and the
# width check explains itself ("Too long to fit ... Shorten by about N characters.").
FIELD_HINTS = {"batch": "", "roll_id": ""}


# ============================================================================ process setup
def declare_dpi_awareness():
    """Per-Monitor-v2 DPI awareness. ctypes.c_void_p(-4) with argtypes set: a plain -4 fails
    silently on 64-bit Python and Windows then bitmap-stretches the window (TK rules 1.2)."""
    if sys.platform != "win32":
        return False
    try:
        fn = ctypes.windll.user32.SetProcessDpiAwarenessContext
        fn.argtypes = [ctypes.c_void_p]
        fn.restype = ctypes.c_bool
        if fn(ctypes.c_void_p(-4)):
            return True
    except (AttributeError, OSError):
        pass
    try:
        return ctypes.windll.shcore.SetProcessDpiAwareness(2) == 0
    except (AttributeError, OSError):
        return False


def set_app_user_model_id():
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(b.APP_USER_MODEL_ID)
        except (AttributeError, OSError):
            pass


def system_dpi_scale():
    override = os.environ.get("LABELMAKER_UI_SCALE")
    if override:
        try:
            return float(override)
        except ValueError:
            pass
    try:
        return ctypes.windll.user32.GetDpiForSystem() / 96
    except (AttributeError, OSError):
        return 1.0


def windows_prefers_dark():
    """True when Windows apps are set to Dark (HKCU ... Personalize\\AppsUseLightTheme = 0)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False


def work_area():
    """(width, height) of the primary monitor's work area in physical pixels."""
    try:
        class RECT(ctypes.Structure):
            _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]
        rc = RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(rc), 0):  # SPI_GETWORKAREA
            return rc.r - rc.l, rc.b - rc.t
    except (AttributeError, OSError):
        pass
    return None


# ============================================================================ settings
class Settings:
    """%APPDATA%\\IO Label Maker\\settings.json. Best effort: a bad or missing file never stops
    the app (TK rules 11)."""
    # label_type: any key in ALL_TYPE_KEYS; ink_variant / peek_variant: the Ink / PEEK label last used
    # (DECISIONS 19, 21), so choosing Ink or PEEK in the list goes back to it.
    DEFAULTS = {"appearance": "System", "label_type": "ink", "ink_variant": "ink", "peek_variant": "peek",
                "output_dir": os.path.join(os.path.expanduser("~"), "Documents"),
                "printer_dpi": cfg.PRINTER_DPI,
                # Printer setup (Prompt 4, DECISIONS 7.4). printer_name "" = pick the Zebra or the Windows
                # default; print_mode "" = ZPL for a Zebra, driver otherwise.
                "template": "color",  # "color" (pre-printed roll) or "mono" (plain labels), DECISIONS 11
                # Last entries per label type (DECISIONS 12): {"ink": {"start": ..., "count": ..., "per": ...},
                # "cf": {..., "batch": "A4-07-01", "rolls": [one per S/N]}}. Empty on a new system; the
                # date is never stored.
                "fields": {},
                "update_folder": "",  # shared folder with latest.json and new builds (DECISIONS 20)
                "printer_name": "", "print_mode": "", "offset_x": 0, "offset_y": 0,
                "rotate_180": False, "zpl_compression": "z64"}

    def __init__(self):
        base = os.environ.get("LABELMAKER_SETTINGS_DIR") or os.path.join(
            os.environ.get("APPDATA", os.path.expanduser("~")), "IO Label Maker")
        self.path = os.path.join(base, "settings.json")
        self.data = dict(self.DEFAULTS)
        try:
            with open(self.path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict):
                self.data.update({k: v for k, v in loaded.items() if k in self.DEFAULTS})
        except (OSError, ValueError):
            pass
        if self.data["appearance"] not in APPEARANCES:
            self.data["appearance"] = "System"
        if self.data["label_type"] not in ALL_TYPE_KEYS:
            self.data["label_type"] = "ink"
        for fam, keys in FAMILIES.items():
            if self.data[f"{fam}_variant"] not in keys:
                self.data[f"{fam}_variant"] = fam
        if self.data["printer_dpi"] not in (300, 203):
            self.data["printer_dpi"] = cfg.PRINTER_DPI
        for k in ("offset_x", "offset_y"):
            v = self.data[k]
            if isinstance(v, bool) or not isinstance(v, int) or abs(v) > 100:
                self.data[k] = 0
        self.data["fields"] = self._clean_fields(self.data["fields"])
        if self.data["template"] not in cfg.TEMPLATE_VARIANTS:
            self.data["template"] = "color"
        if self.data["print_mode"] not in ("", "zpl", "driver"):
            self.data["print_mode"] = ""
        if self.data["zpl_compression"] not in ("z64", "hex"):
            self.data["zpl_compression"] = "z64"
        if not isinstance(self.data["printer_name"], str):
            self.data["printer_name"] = ""
        if not isinstance(self.data["update_folder"], str) or len(self.data["update_folder"]) > 400:
            self.data["update_folder"] = ""
        self.data["rotate_180"] = bool(self.data["rotate_180"])

    @staticmethod
    def _clean_fields(raw):
        """Keep only known label types and field names, as strings of sensible length; anything
        else from a hand-edited or old file is dropped (the field then starts blank / at 1)."""
        out = {}
        if not isinstance(raw, dict):
            return out
        limits = {"start": 20, "count": 3, "per": 2, "batch": cfg.FREE_TEXT_MAX_CHARS}
        for key, vals in raw.items():
            if key not in ALL_TYPE_KEYS or not isinstance(vals, dict):
                continue
            clean = {k: v for k, v in vals.items() if k in limits and isinstance(v, str) and len(v) <= limits[k]}
            # Roll IDs, one per S/N (DECISIONS 16). A file from before then has a single "roll": it
            # becomes the first row.
            rolls = vals.get("rolls", [vals["roll"]] if isinstance(vals.get("roll"), str) else [])
            if isinstance(rolls, list):
                rolls = [r for r in rolls[:cfg.MAX_SERIALS] if isinstance(r, str) and len(r) <= cfg.FREE_TEXT_MAX_CHARS]
                if rolls:
                    clean["rolls"] = rolls
            # counts must be whole numbers within today's limits (lowered on 2 Dec 2026, DECISIONS 18):
            # a remembered 50 S/Ns from before starts at 1 instead of an error
            for k, hi in (("count", cfg.MAX_SERIALS), ("per", cfg.MAX_LABELS_PER_SERIAL)):
                if k in clean and not (clean[k].isascii() and clean[k].isdigit() and 1 <= int(clean[k]) <= hi):
                    del clean[k]
            out[key] = clean
        return out

    def __getitem__(self, key):
        return self.data[key]

    def set(self, key, value):
        self.data[key] = value
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, indent=1)
            os.replace(tmp, self.path)
        except OSError:
            pass


# ============================================================================ small widgets
class Caption(ttk.Label):
    def __init__(self, master, text, **kw):
        super().__init__(master, text=text.upper(), style="Field.TLabel", **kw)


class MessageLine(ttk.Label):
    """Under a field: a hint (Hint.TLabel) or an error (FieldError.TLabel: Magenta strip with
    white text, so an error is words, never colour alone)."""

    def __init__(self, master, after, **kw):
        super().__init__(master, text="", style="Hint.TLabel", anchor="w", justify="left", **kw)
        self.kind = "hint"
        self._after = after  # the widget this line sits under
        # Wrap to the width actually given (narrower while the fields' scrollbar shows), not the
        # fixed column width, so a long message never runs under the scrollbar (DECISIONS 16.7).
        self.bind("<Configure>", self._rewrap)

    def _rewrap(self, event):
        pad = b.px(28)  # FieldError.TLabel's left and right padding, with a little slack
        want = max(b.px(80), event.width - pad)
        if abs(int(str(self.cget("wraplength")) or 0) - want) > 1:
            self.configure(wraplength=want)

    def show(self, text, kind="hint"):
        """Show a hint or an error; an empty line takes no space, so a short window keeps room."""
        self.kind = kind
        self.configure(text=text, style="FieldError.TLabel" if kind == "error" else "Hint.TLabel")
        if text and not self.winfo_manager():
            self.pack(fill="x", pady=(b.px(3), 0), after=self._after)
        elif not text and self.winfo_manager():
            self.pack_forget()


class ScrollArea(ttk.Frame):
    """A vertically scrolling area for the form fields. The scrollbar appears only when the
    fields do not fit (a 1366x768 screen at 125 %), so GENERATE, the summary and the status line,
    packed outside it, always stay visible. Tabbing to a field scrolls it into view."""

    def __init__(self, master, mode):
        super().__init__(master)
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0, takefocus=0, bg=theme.roles(mode)["window"])
        self.vsb = ttk.Scrollbar(self, orient="vertical", style="Arrowless.Vertical.TScrollbar",
                                 command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.vsb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner.bind("<Configure>", lambda e: self._update())
        self.canvas.bind("<Configure>", lambda e: self._update())
        self.bind_all("<MouseWheel>", self._wheel, add="+")
        self.inner.bind_all("<FocusIn>", self._focus_in, add="+")

    def set_mode(self, mode):
        self.canvas.configure(bg=theme.roles(mode)["window"])

    def _update(self):
        need = self.inner.winfo_reqheight()
        have = self.canvas.winfo_height()
        overflow = need > have > 1
        if overflow and not self.vsb.winfo_manager():
            self.vsb.pack(side="right", fill="y", padx=(b.px(4), 0), before=self.canvas)
        elif not overflow and self.vsb.winfo_manager():
            self.vsb.pack_forget()
            self.canvas.yview_moveto(0)
        width = self.canvas.winfo_width()
        self.canvas.itemconfigure(self._win, width=max(1, width))
        self.canvas.configure(scrollregion=(0, 0, width, need), width=0)

    def _wheel(self, event):
        if not self.vsb.winfo_manager():
            return
        w = self.winfo_containing(event.x_root, event.y_root)
        while w is not None and w is not self:
            w = w.master
        if w is self:
            self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

    def _focus_in(self, event):
        w = event.widget
        if not isinstance(w, tk.Misc) or not self.vsb.winfo_manager():
            return
        p = w
        while p is not None and p is not self.inner:
            p = getattr(p, "master", None)
        if p is None:
            return
        top = w.winfo_rooty() - self.inner.winfo_rooty()
        bottom = top + w.winfo_height()
        view_top = self.canvas.canvasy(0)
        view_bottom = view_top + self.canvas.winfo_height()
        total = max(1, self.inner.winfo_reqheight())
        if top < view_top:
            self.canvas.yview_moveto(max(0, top - b.px(24)) / total)
        elif bottom > view_bottom:
            self.canvas.yview_moveto(max(0, bottom + b.px(40) - self.canvas.winfo_height()) / total)


# ============================================================================ the window
class App(tk.Tk):
    POLL_MS = 50

    def __init__(self):
        super().__init__()
        self.withdraw()  # built hidden, shown once it can draw (TK rules 1.5)
        self.settings = Settings()
        self.ui_scale = system_dpi_scale()
        b.set_ui_scale(self.ui_scale)
        self.tk.call("tk", "scaling", b.UI_SCALE * 96 / 72)
        self.mode = self._resolve_mode()
        theme.apply(self, self.mode)
        self.title(f"{b.APP_NAME}: Impossible Objects")
        self._set_icon()
        self._size_window()

        # state
        self.q = queue.Queue()
        self.engine_lock = threading.Lock()  # PyMuPDF objects are used by one thread at a time
        self.sender = zebra.send_raw         # replaced by a fake in tests; nothing else sends
        self._fields_mem = {k: dict(v) for k, v in self.settings["fields"].items()}  # DECISIONS 12
        self._fields_after = None
        self._restoring = False
        self._confirm_dialog = None
        self.busy = False
        self.job = None
        self.job_index = 0
        self.saved_path = None
        self.valid = False
        self.date = dt.date.today()
        self._preview_cache = {}
        self._preview_photo = None
        self._redraw_after = None
        self._validate_after = None
        self.touched = set()
        self.font_check = {}

        self._build_header()
        self._build_body()
        self._apply_type(self.settings["label_type"], initial=True)
        self._bind_keys()
        self._apply_titlebar()
        self.after(0, self._present)
        self.after(3000, self._watch_system_theme)
        # Updates (DECISIONS 20): tidy up after the last one, then look for a newer build
        self.update_found = None
        self.after(5000, updater.remove_old)
        self.after(1500, self.check_for_update)

    def destroy(self):
        """Save the field entries, then cancel pending timers so nothing fires into a destroyed
        interpreter."""
        try:
            self._flush_fields()
        except Exception:  # noqa: BLE001 - saving is best effort, closing must not fail
            pass
        try:
            for after_id in self.tk.splitlist(self.tk.call("after", "info")):
                self.after_cancel(after_id)
        except tk.TclError:
            pass
        super().destroy()

    # ------------------------------------------------------------------ setup helpers
    def _resolve_mode(self):
        a = self.settings["appearance"]
        if a == "System":
            return "dark" if windows_prefers_dark() else "light"
        return a.lower()

    def _set_icon(self):
        """The app's .ico for this window and every dialog (default=), in a try so a missing or bad
        icon never stops the launch (TK rules 13). Falls back to the PNG mark."""
        try:
            self.iconbitmap(default=b.APP_ICON)
            return
        except tk.TclError:
            pass
        try:
            src = Image.open(b.CIRCLE_MARK["light"]).convert("RGBA")
            self._icons = [ImageTk.PhotoImage(src.resize((n, n), Image.LANCZOS), master=self) for n in (64, 32, 16)]
            self.iconphoto(True, *self._icons)
        except (OSError, tk.TclError):
            pass

    def _size_window(self):
        wa = work_area()
        min_w, min_h = b.px(b.MIN_W), b.px(b.MIN_H)
        first_w, first_h = b.px(b.FIRST_W), b.px(b.FIRST_H)
        if wa:
            # leave room for the title bar and frame
            min_w, min_h = min(min_w, wa[0] - 16), min(min_h, wa[1] - 48)
            first_w, first_h = min(first_w, wa[0] - 40), min(first_h, wa[1] - 60)
        self.minsize(min_w, min_h)
        x = max(0, ((wa[0] if wa else first_w) - first_w) // 2)
        y = max(0, ((wa[1] if wa else first_h) - first_h) // 3)
        self.geometry(f"{first_w}x{first_h}+{x}+{y}")

    def _present(self):
        self.update_idletasks()
        self.deiconify()
        self.lift()
        self._apply_titlebar()
        self.after(50, lambda: self.type_box.focus_set())
        self._check_fonts()

    def _apply_titlebar(self):
        """Dark Windows title bar in the dark appearance (DWMWA_USE_IMMERSIVE_DARK_MODE)."""
        try:
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            val = ctypes.c_int(1 if self.mode == "dark" else 0)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
        except (AttributeError, OSError):
            pass

    def _check_fonts(self):
        """Prove the field values really render in Montserrat (standards 8: a font named in a
        style does not prove the field draws it)."""
        self.font_check = {
            "TkTextFont": tkfont.nametofont("TkTextFont").actual("family"),
            "FONT_BODY": tkfont.Font(root=self, font=b.FONT_BODY).actual("family"),
            "FONT_LABEL": tkfont.Font(root=self, font=b.FONT_LABEL).actual("family"),
            "FONT_LABEL_weight": tkfont.Font(root=self, font=b.FONT_LABEL).actual("weight"),
            "FONT_BODY_MEDIUM": tkfont.Font(root=self, font=b.FONT_BODY_MEDIUM).actual("family"),
            "entry_widget": tkfont.Font(root=self, font=self.serial_entry.cget("font") or "TkTextFont").actual("family"),
        }
        if self.font_check["TkTextFont"] != b.FONT_UI:
            self._status("The Montserrat font could not be loaded, so a system font is shown.", "error")

    # ------------------------------------------------------------------ header
    def _build_header(self):
        self.header = ttk.Frame(self, style="Header.TFrame", padding=(b.px(b.PAD), b.px(10)))
        self.header.pack(side="top", fill="x")
        right = ttk.Frame(self.header, style="Header.TFrame")
        right.pack(side="right")  # packed first so nothing squeezes it
        Caption(right, "Appearance").pack(side="left", padx=(0, b.px(8)))
        self.appearance_var = tk.StringVar(value=self.settings["appearance"])
        self.appearance_box = ttk.Combobox(right, textvariable=self.appearance_var, values=APPEARANCES,
                                           state="readonly", width=8)
        self.appearance_box.pack(side="left")
        self.appearance_box.bind("<<ComboboxSelected>>", lambda e: self.set_appearance(self.appearance_var.get()))
        self.updates_btn = ttk.Button(right, text="UPDATES", style="Quiet.TButton", command=self.open_updates)
        self.updates_btn.pack(side="left", padx=(b.px(12), 0))

        left = ttk.Frame(self.header, style="Header.TFrame")
        left.pack(side="left")
        self.mark_label = ttk.Label(left, style="TLabel")
        self.mark_label.pack(side="left", padx=(0, b.px(10)))
        self._load_mark()
        ttk.Label(left, text=b.COMPANY_NAME, style="Company.TLabel").pack(side="left")
        ttk.Frame(left, style="Rule.TFrame", width=b.px(1), height=b.px(22)).pack(side="left", padx=b.px(12))
        ttk.Label(left, text=b.APP_NAME, style="AppName.TLabel").pack(side="left")
        self.header_rule = ttk.Frame(self, style="HeaderRule.TFrame", height=b.px(1))
        self.header_rule.pack(side="top", fill="x")
        # Engine warnings (e.g. the 9999 rollover): a full-width strip under the header, hidden until
        # there is one (TK rules 7: news bars sit under the header, above the body).
        self.warn_strip = ttk.Frame(self, style="WarnStrip.TFrame")
        ttk.Frame(self.warn_strip, style="WarnAccent.TFrame", width=b.px(3)).pack(side="left", fill="y")
        self.warn_label = ttk.Label(self.warn_strip, text="", style="Warn.TLabel", justify="left", anchor="w")
        self.warn_label.pack(side="left", fill="x", expand=True)

    def _load_mark(self):
        n = b.px(b.MARK_SIZE)
        try:
            img = Image.open(b.CIRCLE_MARK[self.mode]).convert("RGBA").resize((n, n), Image.LANCZOS)
            self._mark_photo = ImageTk.PhotoImage(img, master=self)
            self.mark_label.configure(image=self._mark_photo)
        except OSError:
            self.mark_label.configure(image="")

    # ------------------------------------------------------------------ body
    def _build_body(self):
        body = ttk.Frame(self, padding=(b.px(b.PAD), b.px(12), b.px(b.PAD), b.px(b.PAD)))
        body.pack(side="top", fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self.form = ttk.Frame(body, width=b.px(b.FORM_W))
        self.form.grid(row=0, column=0, sticky="nsw")
        self.form.grid_propagate(False)
        self.form.pack_propagate(False)
        self._build_form(self.form)
        self.preview = ttk.Frame(body, style="Panel.TFrame", padding=b.px(12))
        self.preview.grid(row=0, column=1, sticky="nsew", padx=(b.px(b.PAD), 0))
        self._build_preview(self.preview)
        self._set_actions_enabled(False)
        self._update_artwork_toggle()

    def _vcmd(self, fn):
        return (self.register(fn), "%P")

    def _build_form(self, f):
        gap = b.px(10)
        wrap = b.px(b.FORM_W) - b.px(4)
        self.msg_lines = []

        # Bottom block first, so a short window squeezes the form, never the actions (TK rules 7).
        actions = ttk.Frame(f)
        actions.pack(side="bottom", fill="x")
        self.status = ttk.Label(actions, text="", style="Status.TLabel", anchor="w", justify="left",
                                wraplength=wrap)
        self.status.pack(side="bottom", fill="x", pady=(b.px(8), 0))
        self.busy_bar = ttk.Progressbar(actions, style="Busy.Horizontal.TProgressbar", mode="indeterminate")
        self.generate_btn = ttk.Button(actions, text="GENERATE", style="Main.TButton", command=self.generate)
        self.generate_btn.pack(side="bottom", fill="x")
        self.summary = ttk.Label(actions, text="", style="Summary.TLabel", anchor="w")
        self.summary.pack(side="bottom", fill="x", pady=(0, b.px(10)))
        ttk.Frame(actions, style="Rule.TFrame", height=b.px(1)).pack(side="bottom", fill="x", pady=(0, b.px(10)))

        # Fields scroll when the window is too short; everything above is pinned.
        self.fields_area = ScrollArea(f, self.mode)
        self.fields_area.pack(side="top", fill="both", expand=True, pady=(0, b.px(10)))
        f = self.fields_area.inner

        # PRINT TEMPLATE: colour (pre-printed roll, black layer only) or monochrome (plain labels, the
        # whole label printed). Two radio buttons in the toggle look, with the logo as the icon.
        Caption(f, "Print template").pack(anchor="w")
        seg = ttk.Frame(f)
        seg.pack(fill="x", pady=(b.px(4), 0))
        seg.columnconfigure(0, weight=1, uniform="seg")
        seg.columnconfigure(1, weight=1, uniform="seg")
        self.template_var = tk.StringVar(value=self.settings["template"])
        self.template_btns = {}
        for col, (value, text) in enumerate((("color", "COLOR"), ("mono", "MONOCHROME"))):
            rb = ttk.Radiobutton(seg, text=text, value=value, variable=self.template_var, style="Segment.Toolbutton",
                                 compound="left", command=lambda: self._apply_template(self.template_var.get()))
            rb.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else b.px(8), 0))
            self.template_btns[value] = rb
        self._load_template_icons()
        self.template_hint = ttk.Label(f, text="", style="Hint.TLabel", wraplength=wrap, justify="left")
        self.template_hint.pack(fill="x", pady=(b.px(3), 0))
        self.template_hint.configure(text=self.TEMPLATE_HINTS[self.template_var.get()])

        # LABEL TYPE
        Caption(f, "Label type").pack(anchor="w", pady=(gap, 0))
        self.type_var = tk.StringVar()
        self.type_box = ttk.Combobox(f, textvariable=self.type_var, values=[TYPE_NAMES[k] for k in TYPE_ORDER],
                                     state="readonly")
        self.type_box.pack(fill="x", pady=(b.px(4), 0))
        self.type_box.bind("<<ComboboxSelected>>", lambda e: self._apply_type(self._type_key_from_name()))
        # Ink and PEEK: CBAM 25 | CBAM 2, and for CBAM 2, INTERNAL | EXTERNAL (DECISIONS 19, 21).
        self.variant_group = ttk.Frame(f)
        self.model_var = tk.StringVar(value="cbam25")
        self.side_var = tk.StringVar(value="int")
        self.variant_btns = {}
        rows = ((self.model_var, (("cbam25", "CBAM 25"), ("cbam2", "CBAM 2"))),
                (self.side_var, (("int", "INTERNAL"), ("ext", "EXTERNAL"))))
        self.variant_rows = []
        for var, choices in rows:
            seg = ttk.Frame(self.variant_group)
            seg.columnconfigure(0, weight=1, uniform="seg")
            seg.columnconfigure(1, weight=1, uniform="seg")
            for col, (value, text) in enumerate(choices):
                rb = ttk.Radiobutton(seg, text=text, value=value, variable=var, style="Segment.Toolbutton",
                                     command=self._variant_choice)
                rb.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else b.px(8), 0))
                self.variant_btns[value] = rb
            self.variant_rows.append(seg)
        self.variant_rows[0].pack(fill="x", pady=(b.px(8), 0))

        # STARTING S/N (Bag ID, Ink Mix ID for CBAM 2)
        self.serial_caption = Caption(f, "Starting S/N")
        self.serial_caption.pack(anchor="w", pady=(gap, 0))
        self.serial_var = tk.StringVar()
        self.serial_row = ttk.Frame(f)
        self.serial_row.pack(fill="x", pady=(b.px(4), 0))
        # Fixed parts of the S/N (Carbon Fiber: "FR-" and "-1600"), shown beside the box.
        self.serial_prefix_lbl = ttk.Label(self.serial_row, text="", style="Affix.TLabel")
        self.serial_suffix_lbl = ttk.Label(self.serial_row, text="", style="Affix.TLabel")
        self.serial_entry = ttk.Entry(self.serial_row, textvariable=self.serial_var, font=b.FONT_BODY)
        self.serial_entry.pack(side="left", fill="x", expand=True)
        self.serial_msg = MessageLine(f, self.serial_row, wraplength=wrap)
        self._placeholder_on = False
        self.serial_entry.bind("<FocusIn>", self._placeholder_clear)
        self.serial_entry.bind("<FocusOut>", lambda e: (self.touched.add("serial"), self._placeholder_show()))
        self.serial_var.trace_add("write", lambda *a: self._changed("serial"))

        # NUMBER OF S/Ns | LABELS PER S/N
        counts = ttk.Frame(f)
        counts.pack(fill="x", pady=(gap, 0))
        self._counts_frame = counts
        counts.columnconfigure(0, weight=1, uniform="cnt")
        counts.columnconfigure(1, weight=1, uniform="cnt")
        self.count_caption = Caption(counts, "Number of S/Ns")
        self.count_caption.grid(row=0, column=0, sticky="w")
        self.per_caption = Caption(counts, "Labels per S/N")
        self.per_caption.grid(row=0, column=1, sticky="w", padx=(b.px(12), 0))
        self.count_var = tk.StringVar(value="1")
        self.per_var = tk.StringVar(value="1")
        self.count_spin = ttk.Spinbox(counts, from_=1, to=cfg.MAX_SERIALS, textvariable=self.count_var, wrap=False,
                                      validate="key", validatecommand=self._vcmd(lambda p: self._ok_int(p, cfg.MAX_SERIALS)),
                                      font=b.FONT_BODY)
        self.per_spin = ttk.Spinbox(counts, from_=1, to=cfg.MAX_LABELS_PER_SERIAL, textvariable=self.per_var,
                                    wrap=False, validate="key", font=b.FONT_BODY,
                                    validatecommand=self._vcmd(lambda p: self._ok_int(p, cfg.MAX_LABELS_PER_SERIAL)))
        self.count_spin.grid(row=1, column=0, sticky="ew", pady=(b.px(4), 0))
        self.per_spin.grid(row=1, column=1, sticky="ew", pady=(b.px(4), 0), padx=(b.px(12), 0))
        for spin, var in ((self.count_spin, self.count_var), (self.per_spin, self.per_var)):
            spin.bind("<FocusOut>", lambda e, v=var: v.get() == "" and v.set("1"))
        self.count_var.trace_add("write", lambda *a: self._changed("serial_count"))
        self.per_var.trace_add("write", lambda *a: self._changed("labels_per_serial"))
        self.counts_msg = MessageLine(f, counts, wraplength=wrap)

        # MANUFACTURE DATE (Ink, PEEK)
        self.date_group = ttk.Frame(f)
        Caption(self.date_group, "Manufacture date").pack(anchor="w", pady=(gap, 0))
        drow = ttk.Frame(self.date_group)
        drow.pack(fill="x", pady=(b.px(4), 0))
        self.date_var = tk.StringVar(value=lg.format_date(self.date))
        self.date_entry = ttk.Entry(drow, textvariable=self.date_var, state="readonly", style="DateField.TEntry",
                                    font=b.FONT_BODY, cursor="hand2", width=12)
        # The date box and PICK DATE are the same size: equal-width columns, and the button
        # stretched to the field's height (Inline.Secondary.TButton has little vertical padding).
        drow.columnconfigure(0, weight=1, uniform="date")
        drow.columnconfigure(1, minsize=b.px(8))  # the gap, in its own column so both halves stay equal
        drow.columnconfigure(2, weight=1, uniform="date")
        self.date_entry.grid(row=0, column=0, sticky="nsew")
        self.pick_btn = ttk.Button(drow, text="PICK DATE", style="Inline.Secondary.TButton", command=self.open_calendar)
        self.pick_btn.grid(row=0, column=2, sticky="nsew")
        self.today_btn = ttk.Button(drow, text="TODAY", style="Quiet.TButton", command=self.set_today)
        self.today_btn.grid(row=0, column=3, sticky="ns", padx=(b.px(4), 0))
        self.date_entry.bind("<Button-1>", lambda e: self.open_calendar())
        self.date_entry.bind("<Return>", lambda e: (self.open_calendar(), "break")[1])
        self.date_entry.bind("<space>", lambda e: (self.open_calendar(), "break")[1])
        self.date_msg = MessageLine(self.date_group, drow, wraplength=wrap)

        # BATCH, ROLL ID (Carbon Fiber)
        self.cf_group = ttk.Frame(f)
        # Batch: three boxes of two characters, "A4" - "07" - "01" (DECISIONS 16). Letters and digits
        # only, always capitals; the cursor jumps to the next box after two characters, Backspace in an
        # empty box goes back, and pasting "A4-07-01" into any box fills the boxes from there.
        Caption(self.cf_group, "Batch").pack(anchor="w", pady=(gap, 0))
        brow = ttk.Frame(self.cf_group)
        brow.pack(fill="x", pady=(b.px(4), 0))
        self.batch_vars, self.batch_entries = [], []
        pair_ok = self._vcmd(lambda p: len(p) <= cfg.BATCH_PART_LEN and (p == "" or (p.isascii() and p.isalnum())))
        for i in range(cfg.BATCH_PARTS):
            if i:
                ttk.Label(brow, text="-", style="Affix.TLabel").grid(row=0, column=2 * i - 1, padx=b.px(6))
            brow.columnconfigure(2 * i, weight=1, uniform="batch")
            var = tk.StringVar()
            e = ttk.Entry(brow, textvariable=var, validate="key", validatecommand=pair_ok, font=b.FONT_BODY,
                          width=4, justify="center")
            e.grid(row=0, column=2 * i, sticky="ew")
            var.trace_add("write", lambda *a, i=i: self._batch_typed(i))
            e.bind("<FocusOut>", lambda ev: self.after_idle(self._batch_left))
            e.bind("<BackSpace>", lambda ev, i=i: self._batch_back(i))
            e.bind("<<Paste>>", lambda ev, i=i: self._batch_paste(i))
            self.batch_vars.append(var)
            self.batch_entries.append(e)
        self.batch_msg = MessageLine(self.cf_group, brow, wraplength=wrap)
        # Roll ID: one box per S/N, each labelled with its S/N, following NUMBER OF S/Ns (DECISIONS 16).
        Caption(self.cf_group, "Roll ID").pack(anchor="w", pady=(gap, 0))
        self.roll_frame = ttk.Frame(self.cf_group)
        self.roll_frame.pack(fill="x")
        self.roll_vars, self.roll_rows = [], []   # vars outlive their rows, so lowering the count loses nothing
        self.roll_msg = MessageLine(self.cf_group, self.roll_frame, wraplength=wrap)
        self._roll_maxlen = self._vcmd(lambda p: len(p) <= cfg.FREE_TEXT_MAX_CHARS)
        self._sync_roll_rows()

        self.field_msgs = {"serial": self.serial_msg, "serial_count": self.counts_msg,
                           "labels_per_serial": self.counts_msg, "date": self.date_msg,
                           "batch": self.batch_msg, "roll_id": self.roll_msg}

    # ------------------------------------------------------------------ batch boxes and roll ID rows
    def batch_text(self):
        """The three batch boxes as "A4-07-01"; "" when all are empty."""
        parts = [v.get() for v in self.batch_vars]
        return "-".join(parts) if any(parts) else ""

    def set_batch(self, text):
        """Fill the boxes from "A4-07-01" (or "a40701"); anything else is split into pairs as far as it goes."""
        s = "".join(c for c in (text or "").upper() if c.isascii() and c.isalnum())
        k = cfg.BATCH_PART_LEN
        for i, var in enumerate(self.batch_vars):
            var.set(s[i * k:(i + 1) * k])

    def _batch_typed(self, i):
        var, entry = self.batch_vars[i], self.batch_entries[i]
        text = var.get()
        if text != text.upper():
            var.set(text.upper())  # re-enters this trace once with the capitals
            return
        if not self._restoring and len(text) == cfg.BATCH_PART_LEN and i + 1 < len(self.batch_entries):
            self.after_idle(self._batch_advance, i)  # once the key has been fully handled
        self._changed("batch")

    def _batch_advance(self, i):
        """Two characters typed in box i with the cursor at its end: on to the next box."""
        entry = self.batch_entries[i]
        try:
            if self.focus_get() is not entry or entry.index("insert") != len(self.batch_vars[i].get()):
                return
        except (KeyError, tk.TclError):
            return
        nxt = self.batch_entries[i + 1]
        nxt.focus_set()
        nxt.select_range(0, "end")  # typing replaces what is there
        nxt.icursor("end")

    def _batch_left(self):
        """Focus left a batch box: complain about a missing or short batch only once it has left all
        three (moving from box to box mid-entry is not 'done')."""
        try:
            inside = self.focus_get() in self.batch_entries
        except (KeyError, tk.TclError):
            inside = False
        if not inside:
            self.touched.add("batch")
            self._schedule_validate()

    def _batch_back(self, i):
        e = self.batch_entries[i]
        if i and not self.batch_vars[i].get() and not e.selection_present():
            prev = self.batch_entries[i - 1]
            prev.focus_set()
            prev.icursor("end")
            return "break"
        return None

    def _batch_paste(self, i):
        try:
            clip = self.clipboard_get()
        except tk.TclError:
            return "break"
        s = "".join(c for c in clip.upper() if c.isascii() and c.isalnum())
        k = cfg.BATCH_PART_LEN
        if len(s) <= k and not self.batch_entries[i].selection_present():
            s = (self.batch_vars[i].get() + s)[:k]
        for j in range(i, len(self.batch_vars)):
            self.batch_vars[j].set(s[(j - i) * k:(j - i + 1) * k])
            if len(s) <= (j - i + 1) * k:
                break
        last = min(len(self.batch_entries) - 1, i + max(0, (len(s) - 1) // k))
        self.batch_entries[last].focus_set()
        self.batch_entries[last].icursor("end")
        return "break"

    def roll_ids(self):
        """One Roll ID per S/N, as typed (the engine strips and checks them)."""
        return [v.get() for v in self.roll_vars[:len(self.roll_rows)]]

    def set_roll_ids(self, values):
        for i, text in enumerate(values):
            while i >= len(self.roll_vars):
                self._new_roll_var()
            self.roll_vars[i].set(text)

    def _new_roll_var(self):
        var = tk.StringVar()
        # Typing in one row must not flag the rows not reached yet: "Enter the Roll ID" waits for a
        # Roll ID box to lose focus (touched), like the other fields.
        var.trace_add("write", lambda *a: self._changed("roll_id"))
        self.roll_vars.append(var)
        return var

    def _roll_serials(self, n):
        """S/N text for each roll row: the real S/Ns when the starting S/N is valid, else #1, #2..."""
        try:
            serials, _ = lg.serial_range(self.type_key, self.serial_text().strip(), n)
            return serials
        except (ValueError, AttributeError):
            return [f"#{i + 1}" for i in range(n)]

    def _sync_roll_rows(self):
        """One Roll ID row per S/N (NUMBER OF S/Ns), labelled with its S/N."""
        if not hasattr(self, "roll_frame"):
            return
        n = self._int_or_none(self.count_var) or 1
        n = max(1, min(n, cfg.MAX_SERIALS))
        while len(self.roll_rows) < n:
            i = len(self.roll_rows)
            var = self.roll_vars[i] if i < len(self.roll_vars) else self._new_roll_var()
            row = ttk.Frame(self.roll_frame)
            lbl = ttk.Label(row, text="", style="Affix.TLabel", width=13, anchor="w")
            lbl.pack(side="left", padx=(0, b.px(6)))
            e = ttk.Entry(row, textvariable=var, validate="key", validatecommand=self._roll_maxlen, font=b.FONT_BODY)
            e.pack(side="left", fill="x", expand=True)
            e.bind("<FocusOut>", lambda ev: (self.touched.add("roll_id"), self._schedule_validate()))
            if self.busy:
                e.configure(state="disabled")
            row.pack(fill="x", pady=(b.px(4), 0))
            self.roll_rows.append((row, lbl, e))
        while len(self.roll_rows) > n:
            row, _, _ = self.roll_rows.pop()
            row.destroy()
        for (row, lbl, e), sn in zip(self.roll_rows, self._roll_serials(n)):
            lbl.configure(text=sn)

    @property
    def roll_entries(self):
        return [e for _, _, e in self.roll_rows]

    def _build_preview(self, p):
        top = ttk.Frame(p, style="Panel.TFrame")
        top.pack(side="top", fill="x")
        ttk.Label(top, text="PREVIEW", style="PanelTitle.TLabel").pack(side="left")
        self.layer_var = tk.BooleanVar(value=False)
        self.layer_toggle = ttk.Checkbutton(top, text="SHOW PRINT LAYER ONLY", style="PanelToggle.Toolbutton",
                                            variable=self.layer_var, command=self._redraw_preview)
        self.layer_toggle.pack(side="right")

        # Actions on the generated labels sit under the preview of those labels (packed first so a
        # short window squeezes the picture, never the buttons).
        acts2 = ttk.Frame(p, style="Panel.TFrame")
        acts2.pack(side="bottom", fill="x", pady=(b.px(8), 0))
        acts = ttk.Frame(p, style="Panel.TFrame")
        acts.pack(side="bottom", fill="x", pady=(b.px(10), 0))
        self.save_btn = ttk.Button(acts, text="SAVE PDF", style="PanelSecondary.TButton", command=self.save_pdf)
        self.open_btn = ttk.Button(acts, text="OPEN PDF", style="PanelSecondary.TButton", command=self.open_pdf)
        self.print_btn = ttk.Button(acts, text="PRINT", style="PanelSecondary.TButton", command=self.print_labels)
        for i, w in enumerate((self.save_btn, self.open_btn, self.print_btn)):
            w.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else b.px(8), 0))
            acts.columnconfigure(i, weight=1, uniform="act")
        self.artwork_var = tk.BooleanVar(value=False)
        self.artwork_toggle = ttk.Checkbutton(acts2, text="PDF WITH ARTWORK", style="PanelToggle.Toolbutton",
                                              variable=self.artwork_var, command=self._artwork_changed)
        self.artwork_toggle.pack(side="left")
        self.setup_btn = ttk.Button(acts2, text="PRINTER SETUP", style="PanelSecondary.TButton",
                                    command=self.printer_setup)
        self.setup_btn.pack(side="right")

        bottom = ttk.Frame(p, style="Panel.TFrame")
        bottom.pack(side="bottom", fill="x", pady=(b.px(8), 0))
        self.prev_btn = ttk.Button(bottom, text="< PREVIOUS S/N", style="PanelQuiet.TButton",
                                   command=lambda: self._step(-1))
        self.prev_btn.pack(side="left")
        self.next_btn = ttk.Button(bottom, text="NEXT S/N >", style="PanelQuiet.TButton", command=lambda: self._step(1))
        self.next_btn.pack(side="right")
        self.preview_caption = ttk.Label(bottom, text="", style="PreviewValue.TLabel", anchor="center")
        self.preview_caption.pack(side="top", fill="x")
        self.preview_detail = ttk.Label(bottom, text="", style="Preview.TLabel", anchor="center")
        self.preview_detail.pack(side="top", fill="x")

        self.canvas = tk.Canvas(p, highlightthickness=0, bd=0, takefocus=0, bg=theme.roles(self.mode)["panel"])
        self.canvas.pack(side="top", fill="both", expand=True, pady=(b.px(8), 0))
        self.canvas.bind("<Configure>", lambda e: self._schedule_redraw())

    # ------------------------------------------------------------------ keys
    def _bind_keys(self):
        self.bind("<Return>", self._on_return)
        self.bind("<KP_Enter>", self._on_return)
        self.bind("<Prior>", lambda e: self._step(-1))
        self.bind("<Next>", lambda e: self._step(1))

    def _on_return(self, event):
        w = self.focus_get()
        if isinstance(w, ttk.Button) or isinstance(w, ttk.Checkbutton):
            w.invoke()  # Enter on a focused button presses that button
        elif str(self.generate_btn.cget("state")) != "disabled":
            self.generate()
        return "break"

    # ------------------------------------------------------------------ appearance
    def set_appearance(self, appearance):
        self.settings.set("appearance", appearance)
        self.appearance_var.set(appearance)
        self._apply_mode(self._resolve_mode())

    def _apply_mode(self, mode):
        if mode == self.mode:
            return
        self.mode = mode
        theme.apply(self, mode)
        self.canvas.configure(bg=theme.roles(mode)["panel"])
        self.fields_area.set_mode(mode)
        self._load_mark()
        self._load_template_icons()
        self._apply_titlebar()
        self._preview_cache.clear()
        self._redraw_preview()
        if getattr(self, "_cal_win", None) is not None and self._cal_win.winfo_exists():
            self._style_calendar()

    def _watch_system_theme(self):
        if self.settings["appearance"] == "System":
            self._apply_mode(self._resolve_mode())
        self.after(3000, self._watch_system_theme)

    # ------------------------------------------------------------------ label type and placeholder
    def _type_key_from_name(self):
        name = self.type_var.get()
        key = next(k for k, n in TYPE_NAMES.items() if n == name)
        return self.settings[f"{key}_variant"] if key in FAMILIES else key

    def _variant_choice(self):
        """CBAM 25 / CBAM 2 or INTERNAL / EXTERNAL clicked (Ink or PEEK)."""
        cbam25, internal, external = FAMILIES[base_type(self.type_key)]
        if self.model_var.get() == "cbam25":
            key = cbam25
        else:
            key = external if self.side_var.get() == "ext" else internal
        if key != self.type_key:
            self._apply_type(key)

    # ------------------------------------------------------------------ print template (DECISIONS 11)
    TEMPLATE_HINTS = {
        "color": "Pre-printed color roll: the Zebra prints only the black layer.",
        "mono": "Plain white labels: the Zebra prints the whole label in black.",
    }
    TEMPLATE_NAMES = {"color": "Color: pre-printed roll, black layer only",
                      "mono": "Monochrome: plain white labels, whole label printed"}

    def _tinted(self, path, color, n):
        """A logo PNG resized to n px; with color, recoloured from its alpha (a one-colour outline)."""
        img = Image.open(path).convert("RGBA").resize((n, n), Image.LANCZOS)
        if color:
            solid = Image.new("RGBA", img.size, color)
            solid.putalpha(img.getchannel("A"))
            img = solid
        return ImageTk.PhotoImage(img, master=self)

    def _load_template_icons(self):
        """Icons on the template buttons, per state: the colour mark on COLOR, the outline bug on
        MONOCHROME in the button's text colour (muted at rest, light on the Teal Quiet 'on' fill)."""
        r = theme.roles(self.mode)
        n = b.px(18)
        try:
            col_rest = self._tinted(b.CIRCLE_MARK[self.mode], None, n)
            col_on = self._tinted(b.CIRCLE_MARK["dark"], None, n)  # light artwork reads on Teal Quiet
            bug_rest = self._tinted(b.MONO_BUG, r["muted"], n)
            bug_on = self._tinted(b.MONO_BUG, r["toggle_on_text"], n)
            bug_off = self._tinted(b.MONO_BUG, r["disabled"], n)
        except (OSError, tk.TclError):
            return
        self._template_icons = (col_rest, col_on, bug_rest, bug_on, bug_off)
        self.template_btns["color"].configure(image=(col_rest, "selected", col_on))
        self.template_btns["mono"].configure(image=(bug_rest, "selected", bug_on, "disabled", bug_off))

    def _update_template_hint(self):
        lt = cfg.LABEL_TYPES[self.type_key] if hasattr(self, "type_key") else None
        if lt is not None and lt.mono_only:
            text = f"{lt.name} labels are monochrome only: plain white labels, whole label printed."
        else:
            text = self.TEMPLATE_HINTS[self.template_var.get()]
        self.template_hint.configure(text=text)
        self._update_artwork_toggle()

    def _sync_template_for_type(self):
        """CBAM 2 Ink has no colour roll (DECISIONS 19): MONOCHROME is selected and COLOR is off while
        it is chosen. The saved template is untouched, so other labels go back to it."""
        mono_only = cfg.LABEL_TYPES[self.type_key].mono_only
        want = "mono" if mono_only else self.settings["template"]
        if self.template_var.get() != want:
            self.template_var.set(want)
            self._preview_cache.clear()
        self.template_btns["color"].state(["disabled"] if mono_only or self.busy else ["!disabled"])
        self._update_template_hint()

    def _update_artwork_toggle(self):
        """PDF WITH ARTWORK only means something for the colour template; a monochrome label's print
        layer already is the whole label."""
        mono = self.template_var.get() == "mono"
        if mono:
            self.artwork_var.set(False)
        self.artwork_toggle.configure(state="disabled" if mono or self.busy else "normal")
        # SHOW PRINT LAYER ONLY means nothing for monochrome (the preview is always the print layer):
        # hide it; it comes back, with its previous setting, for the colour template (DECISIONS 14).
        if mono:
            self.layer_toggle.pack_forget()
        elif not self.layer_toggle.winfo_manager():
            self.layer_toggle.pack(side="right")

    def _apply_template(self, variant):
        if variant not in cfg.TEMPLATE_VARIANTS:
            return
        if cfg.LABEL_TYPES[self.type_key].mono_only:
            self._sync_template_for_type()  # stays monochrome; the saved choice is kept for the others
            return
        self.template_var.set(variant)
        if variant != self.settings["template"]:
            self.settings.set("template", variant)
            self._invalidate_job()
        self._update_template_hint()
        self._preview_cache.clear()
        self._schedule_redraw()

    def _apply_type(self, key, initial=False):
        if key not in ALL_TYPE_KEYS:
            key = "ink"
        self.type_key = key
        self.type_var.set(TYPE_NAMES[base_type(key)])
        if not initial:
            self.settings.set("label_type", key)
        lt = cfg.LABEL_TYPES[key]
        # Ink and PEEK buttons (DECISIONS 19, 21)
        fam = base_type(key)
        if fam in FAMILIES:
            cbam25, _, external = FAMILIES[fam]
            if self.settings[f"{fam}_variant"] != key:
                self.settings.set(f"{fam}_variant", key)
            self.model_var.set("cbam25" if key == cbam25 else "cbam2")
            if key != cbam25:
                self.side_var.set("ext" if key == external else "int")
            if not self.variant_group.winfo_manager():
                self.variant_group.pack(fill="x", before=self.serial_caption)
            if key == cbam25:
                self.variant_rows[1].pack_forget()
            elif not self.variant_rows[1].winfo_manager():
                self.variant_rows[1].pack(fill="x", pady=(b.px(8), 0))
        else:
            self.variant_group.pack_forget()
        # Captions name the ID: S/N, Bag ID, Ink Mix ID, Jug ID
        self.serial_caption.configure(text=f"Starting {lt.id_name}".upper())
        self.count_caption.configure(text=f"Number of {lt.id_plural}".upper())
        self.per_caption.configure(text=f"Labels per {lt.id_name}".upper())
        self.prev_btn.configure(text=f"< PREVIOUS {lt.id_name.upper()}")
        self.next_btn.configure(text=f"NEXT {lt.id_name.upper()} >")
        # One label per ink bag or jug: LABELS PER is not asked (the engine insists on it too)
        if lt.labels_per_id:
            self.per_caption.grid_remove()
            self.per_spin.grid_remove()
        else:
            self.per_caption.grid()
            self.per_spin.grid()
        has_date = "date" in lt.field_keys
        self.date_group.pack_forget()
        self.cf_group.pack_forget()
        (self.date_group if has_date else self.cf_group).pack(fill="x")  # last item above the actions
        self._sync_template_for_type()
        self._schedule_redraw()  # the resting preview shows this type's template
        self.serial_prefix_lbl.pack_forget()
        self.serial_suffix_lbl.pack_forget()
        if lt.serial_suffix or lt.serial_affix:
            self.serial_prefix_lbl.configure(text=f"{lt.serial_prefix}{lt.serial_sep}")
            self.serial_prefix_lbl.pack(side="left", padx=(0, b.px(6)), before=self.serial_entry)
        if lt.serial_suffix:
            self.serial_suffix_lbl.configure(text=f"-{lt.serial_suffix}")
            self.serial_suffix_lbl.pack(side="left", padx=(b.px(6), 0), after=self.serial_entry)
        self._restore_fields(key)
        self._invalidate_job()
        self._schedule_validate()

    # ------------------------------------------------------------------ field memory (DECISIONS 12)
    MEMORY_KEYS = {"ink": ("start", "count", "per"), "peek": ("start", "count", "per"),
                   "cf": ("start", "count", "per", "batch", "rolls"),
                   "ink2_int": ("start", "count"), "ink2_ext": ("start", "count", "per"),
                   "peek2_int": ("start", "count"), "peek2_ext": ("start", "count", "per")}

    def _current_fields(self):
        vals = {"start": self.serial_text(), "count": self.count_var.get(), "per": self.per_var.get(),
                "batch": self.batch_text(), "rolls": self.roll_ids()}
        return {k: vals[k] for k in self.MEMORY_KEYS[self.type_key]}

    def _remember_fields(self):
        """Keep this label type's entries; written to settings.json shortly after typing stops and
        when the window closes. The date is not stored: it starts at today on every launch."""
        if self._restoring or not hasattr(self, "type_key"):
            return
        self._fields_mem[self.type_key] = self._current_fields()
        if self._fields_after:
            self.after_cancel(self._fields_after)
        self._fields_after = self.after(600, self._flush_fields)

    def _flush_fields(self):
        self._fields_after = None
        if self._fields_mem != self.settings["fields"]:
            self.settings.set("fields", {k: dict(v) for k, v in self._fields_mem.items()})

    def _restore_fields(self, key):
        """Fill the form with what was last entered for this label type; blank (counts at 1) if nothing."""
        v = self._fields_mem.get(key, {})
        self._restoring = True
        try:
            start = v.get("start", "")
            if start:
                self._placeholder_on = False
                self.serial_entry.configure(style="TEntry")
                self.serial_var.set(start)
            else:
                self._placeholder_on = False
                self.serial_var.set("")
                self._placeholder_show(force=True)
            self.count_var.set(v.get("count") or "1")
            per_fixed = cfg.LABEL_TYPES[key].labels_per_id
            self.per_var.set(str(per_fixed) if per_fixed else (v.get("per") or "1"))
            if key == "cf":
                self.set_batch(v.get("batch", ""))
                rolls = v.get("rolls", [])
                self.set_roll_ids(list(rolls) + [""] * (len(self.roll_vars) - len(rolls)))
        finally:
            self._restoring = False
        self._sync_roll_rows()

    def _placeholder_show(self, force=False):
        if self.serial_var.get() and not self._placeholder_on:
            return
        if self.focus_get() is self.serial_entry and not force:
            return
        self._placeholder_on = True
        self.serial_var.set(f"e.g. {SERIAL_EXAMPLE[self.type_key]}")
        self.serial_entry.configure(style="Placeholder.TEntry")

    def _placeholder_clear(self, event=None):
        if self._placeholder_on:
            self._placeholder_on = False
            self.serial_var.set("")
            self.serial_entry.configure(style="TEntry")

    def serial_text(self):
        return "" if self._placeholder_on else self.serial_var.get()

    # ------------------------------------------------------------------ validation (engine checks)
    @staticmethod
    def _ok_int(p, hi):
        # ASCII digits only: "²".isdigit() is True but int("²") raises inside the validatecommand.
        return p == "" or (p.isascii() and p.isdigit() and 1 <= int(p) <= hi)

    def _changed(self, field):
        if field in ("serial", "serial_count"):
            self._sync_roll_rows()  # one Roll ID row per S/N, labelled with the S/Ns
        if field == "serial" and self._placeholder_on:
            return
        self._remember_fields()
        self._invalidate_job()
        self._schedule_validate()

    def _schedule_validate(self):
        if self._validate_after:
            self.after_cancel(self._validate_after)
        self._validate_after = self.after(60, self._validate)

    def _int_or_none(self, var):
        v = var.get()
        return int(v) if v.isdigit() else None

    def _validate(self):
        """Live checks with the engine's own functions; each message goes under its field."""
        self._validate_after = None
        if self.busy or not self.engine_lock.acquire(blocking=False):
            self._schedule_validate()
            return
        try:
            self._validate_locked()
        finally:
            self.engine_lock.release()

    def _validate_locked(self):
        key = self.type_key
        lt = cfg.LABEL_TYPES[key]
        msgs = {}
        hints = {"serial": "", "serial_count": "", "date": "", "batch": FIELD_HINTS["batch"],
                 "roll_id": FIELD_HINTS["roll_id"]}
        warnings = []
        count, per = self._int_or_none(self.count_var), self._int_or_none(self.per_var)
        start = self.serial_text().strip()
        ok = True

        if not start:
            ok = False
            hints["serial"] = f"Type the first {lt.id_name}, for example {SERIAL_HINT_EXAMPLE[key]}."
            if "serial" in self.touched:
                msgs["serial"] = f"Enter a starting {lt.id_name}."
        else:
            try:
                serials, warnings = lg.serial_range(key, start, count or 1)
                hints["serial"] = serials[0] if len(serials) == 1 else f"{serials[0]} to {serials[-1]}"
            except lg.FieldError as e:
                ok = False
                msgs[e.field] = str(e)
        if count is None:
            ok = False
            msgs.setdefault("serial_count", f"Enter the number of {lt.id_plural}, 1 to {cfg.MAX_SERIALS}.")
        if per is None:
            ok = False
            msgs.setdefault("labels_per_serial",
                            f"Enter labels per {lt.id_name}, 1 to {cfg.MAX_LABELS_PER_SERIAL}.")

        if "batch" in lt.field_keys:
            parts = [v.get() for v in self.batch_vars]
            if not all(len(p) == cfg.BATCH_PART_LEN for p in parts):
                ok = False
                if "batch" in self.touched:
                    msgs["batch"] = ("Enter the Batch." if not any(parts) else
                                     f"Batch is {cfg.BATCH_PARTS} pairs of letters or digits, for example A4-07-01.")
        if "roll_id" in lt.field_keys:
            serials_for_rows = self._roll_serials(len(self.roll_rows))
            for i, text in enumerate(self.roll_ids()):
                where = f" for {serials_for_rows[i]}" if len(self.roll_rows) > 1 else ""
                if not text.strip():
                    ok = False
                    if "roll_id" in self.touched:
                        msgs.setdefault("roll_id", f"Enter the Roll ID{where}.")
                    continue
                try:
                    clean = lg.clean_free_text("roll_id", "Roll ID", text)
                    fit = lg.fit_check(key, "roll_id", clean)
                    if not fit.fits:
                        ok = False
                        msgs.setdefault("roll_id", f"Roll ID{where}: {fit.message}")
                except lg.FieldError as e:
                    ok = False
                    msgs.setdefault("roll_id", f"Roll ID{where}: {e}")

        if ok:  # the engine's full check, the same one build() runs
            try:
                lg.validate(key, start, count, per, date=self.date, batch=self.batch_text(),
                            roll_id=self.roll_ids() if "roll_id" in lt.field_keys else None)
            except lg.FieldError as e:
                ok = False
                msgs[e.field] = self._field_error_text(e)

        shown = set()
        for fkey, line in self.field_msgs.items():
            if line in shown:
                continue
            group = [k for k, l in self.field_msgs.items() if l is line]
            err = next((msgs[k] for k in group if k in msgs), None)
            if err:
                line.show(err, "error")
            else:
                line.show(next((hints[k] for k in group if hints.get(k)), ""), "hint")
            shown.add(line)

        if count and per:
            s = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
            if lt.labels_per_id:  # one label per ink bag / jug: "3 jugs = 3 labels"
                self.summary.configure(text=f"{s(count, lt.id_plural.rstrip('s'))} = {s(count * per, 'label')}")
            else:
                self.summary.configure(
                    text=f"{s(count, lt.id_name)} x {s(per, 'label')} = {s(count * per, 'label')}")
        else:
            self.summary.configure(text="")
        self._show_warnings(warnings if not self.job else self.job.warnings)
        self.valid = ok
        self._update_generate_state()

    def _field_error_text(self, e):
        """An engine FieldError as shown under its field; a Roll ID error names the S/N's row."""
        idx = getattr(e, "index", None)
        if e.field == "roll_id" and idx is not None and len(self.roll_rows) > 1:
            return f"Roll ID for {self._roll_serials(len(self.roll_rows))[idx]}: {e}"
        return str(e)

    def _show_warnings(self, warnings):
        if warnings:
            self.warn_label.configure(text="WARNING   " + " ".join(warnings))
            if not self.warn_strip.winfo_manager():
                self.warn_strip.pack(side="top", fill="x", padx=b.px(b.PAD), pady=(b.px(10), 0),
                                     after=self.header_rule)
        else:
            self.warn_strip.pack_forget()

    def _update_generate_state(self):
        self.generate_btn.configure(state="normal" if self.valid and not self.busy else "disabled")

    # ------------------------------------------------------------------ date picker
    def set_today(self):
        self._set_date(dt.date.today())

    def _set_date(self, d):
        if d != self.date:
            self.date = d
            self.date_var.set(lg.format_date(d))
            self._invalidate_job()
            self._schedule_validate()

    def open_calendar(self):
        if self.busy or getattr(self, "_cal_win", None) is not None:
            return
        from tkcalendar import Calendar
        r = theme.roles(self.mode)
        win = tk.Toplevel(self)
        self._cal_win = win
        win.withdraw()
        win.title("Pick manufacture date")
        win.transient(self)
        win.resizable(False, False)
        win.configure(bg=r["window"], highlightthickness=b.px(1), highlightbackground=r["border"])
        win.overrideredirect(True)
        head = ttk.Frame(win, padding=(b.px(12), b.px(8), b.px(6), b.px(4)))
        head.pack(fill="x")
        ttk.Label(head, text="MANUFACTURE DATE", style="DialogTitle.TLabel").pack(side="left")
        ttk.Button(head, text="✕", style="Quiet.TButton", command=self._close_calendar, takefocus=0).pack(side="right")
        self._cal = Calendar(win, selectmode="day", year=self.date.year, month=self.date.month, day=self.date.day,
                             firstweekday="sunday", showweeknumbers=False, locale="en_US", cursor="hand2",
                             borderwidth=0, **theme.calendar_options(self.mode))
        # tkcalendar keeps a blank week-number corner cell in column 0 even with week numbers off;
        # its width showed as a thick bar down the grid's left edge. Remove it, and give the grid a
        # 1 px top/left inset so its thin border (the frame colour between cells) runs on all four
        # sides (DECISIONS 8.1). _cal_frame is tkcalendar 1.6.1's grid frame.
        for corner in self._cal._cal_frame.grid_slaves(row=0, column=0):
            corner.grid_remove()
        self._cal._cal_frame.configure(padding=(1, 1, 0, 0))
        self._cal.pack(padx=b.px(12), pady=(0, b.px(4)))
        self._cal.bind("<<CalendarSelected>>", lambda e: self._calendar_choose())
        foot = ttk.Frame(win, padding=(b.px(12), b.px(4), b.px(12), b.px(12)))
        foot.pack(fill="x")
        ttk.Label(foot, text="Arrows move, Enter picks, Esc cancels", style="Hint.TLabel").pack(side="left")
        ttk.Button(foot, text="TODAY", style="Quiet.TButton", takefocus=0,
                   command=lambda: self._calendar_move(None)).pack(side="right")
        for key, delta in (("<Left>", -1), ("<Right>", 1), ("<Up>", -7), ("<Down>", 7)):
            win.bind(key, lambda e, d=delta: self._calendar_move(d))
        win.bind("<Prior>", lambda e: self._calendar_month(-1))
        win.bind("<Next>", lambda e: self._calendar_month(1))
        win.bind("<Home>", lambda e: self._calendar_move(None))
        win.bind("<Return>", lambda e: (self._calendar_choose(), "break")[1])
        win.bind("<KP_Enter>", lambda e: (self._calendar_choose(), "break")[1])
        win.bind("<space>", lambda e: (self._calendar_choose(), "break")[1])
        win.bind("<Escape>", lambda e: self._close_calendar())
        win.protocol("WM_DELETE_WINDOW", self._close_calendar)
        win.update_idletasks()
        x = self.date_entry.winfo_rootx()
        y = self.date_entry.winfo_rooty() + self.date_entry.winfo_height() + b.px(4)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        x = min(x, sw - win.winfo_reqwidth() - 8)
        if y + win.winfo_reqheight() > sh - 40:
            y = self.date_entry.winfo_rooty() - win.winfo_reqheight() - b.px(4)
        win.geometry(f"+{x}+{y}")
        if self.attributes("-topmost"):
            win.attributes("-topmost", True)  # stay above a topmost main window
        win.deiconify()
        win.lift()
        win.grab_set()
        win.focus_force()
        self._cal.focus_set()

    def _style_calendar(self):
        self._cal.configure(**theme.calendar_options(self.mode))
        self._cal_win.configure(bg=theme.roles(self.mode)["window"],
                                highlightbackground=theme.roles(self.mode)["border"])

    def _calendar_move(self, delta):
        cur = self._cal.selection_get() or self.date
        new = dt.date.today() if delta is None else cur + dt.timedelta(days=delta)
        self._cal.selection_set(new)
        self._cal.see(new)
        return "break"

    def _calendar_month(self, delta):
        cur = self._cal.selection_get() or self.date
        y, m = divmod(cur.month - 1 + delta, 12)
        year, month = cur.year + y, m + 1
        import calendar as _c
        day = min(cur.day, _c.monthrange(year, month)[1])
        return self._calendar_move((dt.date(year, month, day) - cur).days)

    def _calendar_choose(self):
        d = self._cal.selection_get()
        if d:
            self._set_date(d)
        self._close_calendar()

    def _close_calendar(self):
        win, self._cal_win = getattr(self, "_cal_win", None), None
        if win is not None:
            try:
                win.grab_release()
                win.destroy()  # destroyed on close, never hidden (TK rules 9)
            except tk.TclError:
                pass
        # Hand the keyboard back. focus_force: the popup took OS focus, so a plain focus_set would
        # leave the main window without a focused widget.
        self.date_entry.focus_force()

    # ------------------------------------------------------------------ worker thread (build, export, print)
    def _params(self):
        return dict(type_key=self.type_key, start=self.serial_text().strip(),
                    serial_count=int(self.count_var.get()), labels_per_serial=int(self.per_var.get()),
                    date=self.date, batch=self.batch_text(),
                    roll_id=self.roll_ids() if self.type_key == "cf" else None,
                    dpi=int(self.settings["printer_dpi"]), template=self.template_var.get())

    def _run(self, busy_text, status_text, work, done, lock=True):
        """Run work() on a worker thread with the busy state; done(ok, result_or_error) runs on the
        Tk thread. work() holds the engine lock unless lock=False. Widgets are never touched from
        the worker (TK rules 11)."""
        self._set_busy(True, busy_text)
        self._status(status_text)

        def runner():
            try:
                if lock:
                    with self.engine_lock:
                        res = (True, work())
                else:
                    res = (True, work())
            except Exception as e:  # noqa: BLE001 - reported to the user, never swallowed
                res = (False, e)
            self.q.put((done, res))

        threading.Thread(target=runner, daemon=True).start()
        self.after(self.POLL_MS, self._poll)

    def _poll(self):
        try:
            done, (ok, payload) = self.q.get_nowait()
        except queue.Empty:
            self.after(self.POLL_MS, self._poll)
            return
        self._set_busy(False)
        self._set_actions_enabled(self.job is not None)
        done(ok, payload)

    def _ids(self, n):
        """"S/N" / "S/Ns", "Bag ID" / "ink bags", "Jug ID" / "jugs"... for this label type."""
        lt = cfg.LABEL_TYPES[self.type_key]
        return lt.id_name if n == 1 else lt.id_plural

    def generate(self):
        if self.busy or not self.valid:
            return
        params = self._params()
        self._run("GENERATING...", f"Generating {params['serial_count']} {self._ids(params['serial_count'])}...",
                  lambda: lg.build(params.pop("type_key"), **params), self._built)

    def _built(self, ok, payload):
        if ok:
            self.job, self.job_index, self.saved_path = payload, 0, None
            self._preview_cache.clear()
            self._set_actions_enabled(True)
            n, total = len(self.job.items), self.job.total_labels
            self._status(f"Ready: {total} label{'s' * (total != 1)} for {n} {self._ids(n)}. "
                         f"Save the PDF or print.")
            self._show_warnings(self.job.warnings)
            self._redraw_preview()
        else:
            field = getattr(payload, "field", None)
            if field in self.field_msgs:
                self.field_msgs[field].show(self._field_error_text(payload), "error")
            self._status(f"Could not generate the labels: {payload}", "error")

    def _set_busy(self, busy, text="GENERATING..."):
        self.busy = busy
        state = "disabled" if busy else "normal"
        for w in (self.serial_entry, self.count_spin, self.per_spin, *self.batch_entries, *self.roll_entries,
                  self.pick_btn, self.today_btn, self.setup_btn, self.artwork_toggle,
                  *self.template_btns.values(), *self.variant_btns.values()):
            w.configure(state=state)
        if not busy and cfg.LABEL_TYPES[self.type_key].mono_only:
            self.template_btns["color"].configure(state="disabled")  # CBAM 2: monochrome only
        self.type_box.configure(state="disabled" if busy else "readonly")
        self.date_entry.configure(state="disabled" if busy else "readonly")
        self._update_artwork_toggle()
        if busy:
            self.generate_btn.configure(text=text)
            self.busy_bar.pack(side="bottom", fill="x", pady=(b.px(8), 0), before=self.status)
            self.busy_bar.start(12)
            self._set_actions_enabled(False)
        else:
            self.generate_btn.configure(text="GENERATE")
            self.busy_bar.stop()
            self.busy_bar.pack_forget()
        self._update_generate_state()

    def _set_actions_enabled(self, on):
        for w in (self.save_btn, self.open_btn, self.print_btn):
            w.configure(state="normal" if on else "disabled")

    def _invalidate_job(self):
        if self.job is not None:
            self.job = None
            self.saved_path = None
            self._set_actions_enabled(False)
            self._status("Inputs changed: press GENERATE to update the labels.")
            self._preview_cache.clear()
            self._redraw_preview()

    # ------------------------------------------------------------------ save / open (off the Tk thread)
    def _artwork_changed(self):
        self.saved_path = None

    def save_pdf(self):
        if not self.job or self.busy:
            return
        art = self.artwork_var.get()
        path = filedialog.asksaveasfilename(
            parent=self, title="Save labels as PDF", defaultextension=".pdf",
            initialdir=self.settings["output_dir"], initialfile=lg.default_filename(self.job, art),
            filetypes=[("PDF", "*.pdf")])
        if not path:
            return
        job, n = self.job, self.job.total_labels

        def done(ok, payload):
            if ok:
                self.saved_path = path
                self.settings.set("output_dir", os.path.dirname(path))
                what = "with artwork (for viewing, not for the Zebra)" if art else "print layer"
                self._status(f"Saved {n} labels, {what}: {path}")
            else:
                self._status(f"Could not save the PDF: {payload}", "error")

        self._run("SAVING...", f"Saving {n} labels...", lambda: lg.export_pdf(job, path, with_artwork=art), done)

    def open_pdf(self):
        if not self.job or self.busy:
            return
        path = self.saved_path
        if path and os.path.isfile(path):
            self._open_file(path)
            return
        art = self.artwork_var.get()
        folder = os.path.join(tempfile.gettempdir(), "IO Label Maker")
        path = os.path.join(folder, lg.default_filename(self.job, art))
        job = self.job

        def work():
            os.makedirs(folder, exist_ok=True)
            return lg.export_pdf(job, path, with_artwork=art)

        def done(ok, payload):
            if ok:
                self._open_file(path)
            else:
                self._status(f"Could not write the PDF to open: {payload}", "error")

        self._run("PREPARING PDF...", "Writing the PDF to open...", work, done)

    def _open_file(self, path):
        try:
            os.startfile(path)  # noqa: S606 - opens the user's PDF viewer
            self._status(f"Opened {path}")
        except OSError as e:
            self._status(f"Could not open the PDF: {e}", "error")

    # ------------------------------------------------------------------ printing
    def printer_name(self):
        name = self.settings["printer_name"]
        if not name:
            try:
                name = zebra.default_printer()
            except Exception:  # noqa: BLE001
                name = ""
        return name

    def print_mode(self, printer=None):
        mode = self.settings["print_mode"]
        if mode in ("zpl", "driver"):
            return mode
        return "zpl" if zebra.is_zebra(printer or self.printer_name()) else "driver"

    def print_labels(self, alignment=False):
        """PRINT (or the alignment test): read the driver, confirm, then render/encode/send on a
        worker thread. Nothing is sent before the operator confirms."""
        if self.busy or (not alignment and not self.job):
            return
        printer = self.printer_name()
        if not printer:
            self._status("No printer is set up. Open PRINTER SETUP and choose the Zebra.", "error")
            return
        mode = self.print_mode(printer)

        def done(ok, info):
            if not ok:
                self._status(f"Could not read the printer {printer!r}: {info}", "error")
                return
            self._confirm_and_print(printer, mode, info, alignment)

        self._run("CHECKING PRINTER...", f"Checking {printer}...", lambda: zebra.device_info(printer), done,
                  lock=False)

    def _print_plan(self, printer, mode, info, alignment):
        """What the confirm dialog shows, and the dpi the job must be built at."""
        set_dpi = int(self.settings["printer_dpi"])
        dpi = set_dpi if mode == "zpl" else int(info.dpi_x)
        ox, oy = int(self.settings["offset_x"]), int(self.settings["offset_y"])
        mm = lambda d: f"{d * 25.4 / dpi:+.2f} mm"
        warnings = []
        if mode == "zpl" and info.dpi_x != set_dpi:
            warnings.append(f"The printer driver reports {info.dpi_x} dpi, but the label maker is set to "
                            f"{set_dpi} dpi. Check PRINTER SETUP before printing.")
        if mode == "driver" and not info.paper_is_4x6:
            w, h = info.paper_in
            warnings.append(f"The driver's paper is {w:.2f} x {h:.2f} in, not 4 x 6 in. The label prints "
                            f"at actual size in the top-left corner.")
        if alignment:
            labels_line = "1 alignment test label (sample values, frame and crosshairs)"
            serials_line = f"{cfg.LABEL_TYPES[self.type_key].name}, sample values"
        else:
            j = self.job
            n, total = len(j.items), j.total_labels
            labels_line = (f"{total} label{'s' * (total != 1)}: {n} {self._ids(n)} x "
                           f"{j.items[0].copies} each")
            first, last = j.items[0].serial, j.items[-1].serial
            serials_line = first if first == last else f"{first} to {last}"
            if j.dpi != dpi:
                warnings.append(f"The labels were generated at {j.dpi} dpi; they will be rebuilt at {dpi} dpi "
                                f"before printing.")
        variant = (self.template_var.get() if alignment else self.job.template)
        rows = [("Template", self.TEMPLATE_NAMES[variant]),
                ("Printer", printer),
                ("Mode", "ZPL (Zebra)" if mode == "zpl" else "Windows driver"),
                ("Resolution", f"{dpi} dpi" + ("" if mode == "zpl" else " (from the driver)")),
                ("Offset", f"X {ox:+d} dots ({mm(ox)}), Y {oy:+d} dots ({mm(oy)})"
                           + ("; turned 180°" if self.settings["rotate_180"] else "")),
                ("Labels", labels_line),
                (cfg.LABEL_TYPES[self.type_key].id_name, serials_line)]
        return rows, warnings, dpi

    def _confirm_and_print(self, printer, mode, info, alignment):
        rows, warnings, dpi = self._print_plan(printer, mode, info, alignment)
        self._confirm_dialog = ConfirmPrintDialog(
            self, rows, warnings, title="PRINT ALIGNMENT TEST" if alignment else "PRINT LABELS",
            on_result=lambda ok: self._confirmed(ok, printer, mode, dpi, alignment))

    def _confirmed(self, ok, printer, mode, dpi, alignment):
        self._confirm_dialog = None
        if not ok:
            self._status("Printing cancelled. Nothing was sent to the printer.")
            return
        if not alignment and self.job is None:
            self._status("The labels changed while the dialog was open. Press GENERATE, then PRINT.", "error")
            return
        job = None if alignment else self.job
        type_key = self.type_key
        variant = self.template_var.get()
        ox, oy = int(self.settings["offset_x"]), int(self.settings["offset_y"])
        rot = bool(self.settings["rotate_180"])
        compression = self.settings["zpl_compression"]

        def work():
            j = lg.alignment_job(type_key, dpi, variant) if alignment else job
            if j.dpi != dpi:
                j = lg.rebuild(j, dpi)
            if mode == "zpl":
                nbytes, labels = zebra.print_zpl(j, printer, ox, oy, rot, compression, sender=self.sender)
            else:
                labels, nbytes = zebra.print_driver(j, printer, ox, oy, rot), None
            return j, labels, nbytes

        def done(ok, payload):
            if not ok:
                why = str(payload) or type(payload).__name__
                self._status(f"Printing failed: {why}", "error")
                return
            j, labels, nbytes = payload
            if not alignment and j is not self.job and self.job is job:
                self.job = j  # rebuilt at the printer dpi
                self._preview_cache.clear()
                self._redraw_preview()
            what = "alignment test label" if alignment else f"label{'s' * (labels != 1)}"
            how = f"as ZPL ({nbytes / 1024:.0f} KB)" if mode == "zpl" else "through the Windows driver"
            self._status(f"Sent {labels} {what} to {printer} {how} at {dpi} dpi. "
                         f"The printer has the job; check the labels as they come out.")

        self._run("PRINTING...", f"Sending to {printer}...", work, done)

    def printer_setup(self):
        if not self.busy:
            PrinterSetupDialog(self)

    # ------------------------------------------------------------------ updates (DECISIONS 20)
    def check_for_update(self, on_done=None):
        """Read the update folder's latest.json off the Tk thread (a network share can be slow or
        gone). on_done(update_or_None, error_text_or_None) runs on the Tk thread."""
        folder = self.settings["update_folder"]
        if not folder:
            if on_done:
                on_done(None, None)
            return
        holder = {}

        def work():
            try:
                holder["update"] = updater.check(folder)
            except updater.UpdateError as e:
                holder["error"] = str(e)
            except Exception as e:  # noqa: BLE001 - shown, never fatal
                holder["error"] = f"Could not check for updates: {e}"

        t = threading.Thread(target=work, daemon=True)
        t.start()

        def wait():
            if t.is_alive():
                self.after(100, wait)
                return
            if folder != self.settings["update_folder"]:
                return  # the folder changed meanwhile; that check reports instead
            self._update_checked(holder.get("update"))
            if on_done:
                on_done(holder.get("update"), holder.get("error"))

        self.after(100, wait)

    def _update_checked(self, update):
        self.update_found = update
        if update:
            self.updates_btn.configure(text=f"UPDATE TO {update.version}", style="Secondary.TButton")
            if not self.busy:
                self._status(f"Version {update.version} of the label maker is available: "
                             f"click UPDATE TO {update.version} at the top right.")
        else:
            self.updates_btn.configure(text="UPDATES", style="Quiet.TButton")

    def open_updates(self):
        if not self.busy:
            UpdatesDialog(self)

    def apply_printer_settings(self, values):
        """Save the printer setup. A dpi change makes generated labels stale."""
        dpi_changed = int(values["printer_dpi"]) != int(self.settings["printer_dpi"])
        for k, v in values.items():
            self.settings.set(k, v)
        if dpi_changed:
            self._invalidate_job()
            self._redraw_preview()

    def set_printer_dpi(self, dpi):
        self.apply_printer_settings({"printer_dpi": dpi})

    def _status(self, text, kind="info"):
        self.status.configure(text=text, style="FieldError.TLabel" if kind == "error" else "Status.TLabel")

    # ------------------------------------------------------------------ preview
    def _step(self, delta):
        if self.job and 0 <= self.job_index + delta < len(self.job.items):
            self.job_index += delta
            self._redraw_preview()
        return "break"

    def _schedule_redraw(self):
        if self._redraw_after:
            self.after_cancel(self._redraw_after)
        self._redraw_after = self.after(120, self._redraw_preview)

    def _redraw_preview(self):
        self._redraw_after = None
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        if cw < 20 or ch < 20:
            return
        if self.busy or not self.engine_lock.acquire(blocking=False):
            self._schedule_redraw()
            return
        try:
            img, caption, detail = self._preview_image(cw, ch)
        finally:
            self.engine_lock.release()
        r = theme.roles(self.mode)
        self.canvas.delete("all")
        self._preview_photo = ImageTk.PhotoImage(img, master=self)
        x, y = (cw - img.width) // 2, (ch - img.height) // 2
        self.canvas.create_image(x, y, image=self._preview_photo, anchor="nw")
        self.canvas.create_rectangle(x - 1, y - 1, x + img.width, y + img.height, outline=r["label_edge"])
        self.preview_caption.configure(text=caption)
        self.preview_detail.configure(text=detail)
        has_job = self.job is not None and len(self.job.items) > 1
        self.prev_btn.configure(state="normal" if has_job and self.job_index > 0 else "disabled")
        self.next_btn.configure(state="normal" if has_job and self.job_index < len(self.job.items) - 1 else "disabled")

    def _preview_image(self, cw, ch):
        """Colour view: preview_image() of the COLOR page. Print-layer view: print_bitmap() of the
        print page at the job's dpi, the exact Zebra dots, downscaled smoothly for display."""
        # Monochrome: the print layer IS the whole label, so the preview always shows it (DECISIONS 14).
        mono = (self.job.template if self.job else self.template_var.get()) == "mono"
        layer = mono or self.layer_var.get()
        tag = "   print layer" if layer and not mono else ""
        w_pt, h_pt = cfg.PAGE_SIZE_PT
        scale = min((cw - 4) / w_pt, (ch - 4) / h_pt)
        size = (max(1, int(w_pt * scale)), max(1, int(h_pt * scale)))
        if self.job:
            item = self.job.items[self.job_index]
            dpi = self.job.dpi
            key = ("job", id(self.job), self.job_index, layer)
            pages = (item.print_page, item.color_page)
            n = len(self.job.items)
            caption = item.serial
            detail = (f"{cfg.LABEL_TYPES[self.job.label_type].id_name} {self.job_index + 1} of {n}   {item.copies} cop{'ies' if item.copies != 1 else 'y'}"
                      f"   {dpi} dpi" + tag)
        else:
            lt = cfg.LABEL_TYPES[self.type_key]
            dpi = int(self.settings["printer_dpi"])
            key = ("tpl", self.type_key, dpi, layer)
            variant = self.template_var.get()
            key = key + (variant,)
            tpl, print_idx, color_idx = lg.template_pages(self.type_key, variant)
            pages = (tpl[print_idx], tpl[color_idx])
            caption = f"{lt.name} template" + (" (monochrome)" if variant == "mono" else "")
            detail = f"Press GENERATE to fill in your values   {dpi} dpi" + tag
        if layer:
            full = self._preview_cache.get(key)
            if full is None:
                full = lg.print_bitmap(pages[0], dpi).convert("L")
                self._preview_cache = {k: v for k, v in self._preview_cache.items() if k[0] != key[0]} \
                    if len(self._preview_cache) > 8 else self._preview_cache
                self._preview_cache[key] = full
            img = full.resize(size, Image.LANCZOS)
        else:
            img = lg.preview_image(pages[1], dpi=72 * scale).resize(size, Image.LANCZOS)
        return img, caption, detail


class _Dialog(tk.Toplevel):
    """A modal dialog styled from branding/theme: title, ✕ close, Esc cancels, destroyed on close,
    keyboard handed back to where it rested (TK rules 9)."""

    def __init__(self, app, title):
        super().__init__(app)
        self.app = app
        self._return_focus = app.focus_get()
        r = theme.roles(app.mode)
        self.withdraw()
        self.title(title.title())
        self.transient(app)
        self.resizable(False, False)
        self.configure(bg=r["window"])
        if app.attributes("-topmost"):
            self.attributes("-topmost", True)
        self.body = ttk.Frame(self, padding=b.px(16))
        self.body.pack(fill="both", expand=True)
        head = ttk.Frame(self.body)
        head.pack(fill="x")
        ttk.Label(head, text=title, style="DialogTitle.TLabel").pack(side="left")
        ttk.Button(head, text="✕", style="Quiet.TButton", command=self.cancel, takefocus=0).pack(side="right")
        self.bind("<Escape>", lambda e: self.cancel())
        self.bind("<Return>", self._on_return)
        self.protocol("WM_DELETE_WINDOW", self.cancel)

    def _on_return(self, event):
        w = self.focus_get()
        if isinstance(w, (ttk.Button, ttk.Checkbutton, ttk.Radiobutton)):
            w.invoke()  # Enter presses the focused button, never a hidden default
        return "break"

    def present(self, focus):
        self.update_idletasks()
        app = self.app
        x = app.winfo_rootx() + max(0, (app.winfo_width() - self.winfo_reqwidth()) // 2)
        y = app.winfo_rooty() + max(0, (app.winfo_height() - self.winfo_reqheight()) // 3)
        self.geometry(f"+{x}+{y}")
        self.deiconify()
        self.lift()
        self.grab_set()
        self.focus_force()
        focus.focus_set()

    def cancel(self):
        self.close()

    def close(self):
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()
        target = self._return_focus
        try:
            if target is not None and target.winfo_exists():
                target.focus_force()
        except tk.TclError:
            pass


class ConfirmPrintDialog(_Dialog):
    """Shown before anything is sent. Focus starts on CANCEL, so Enter cannot print by accident."""

    def __init__(self, app, rows, warnings, title="PRINT LABELS", on_result=None):
        super().__init__(app, title)
        self.result = False
        self.on_result = on_result
        grid = ttk.Frame(self.body)
        grid.pack(fill="x", pady=(b.px(12), 0))
        for i, (k, v) in enumerate(rows):
            Caption(grid, k).grid(row=i, column=0, sticky="nw", padx=(0, b.px(16)), pady=(b.px(3), b.px(3)))
            ttk.Label(grid, text=v, wraplength=b.px(420), justify="left").grid(row=i, column=1, sticky="w",
                                                                              pady=(b.px(1), b.px(1)))
        for w in warnings:
            strip = ttk.Frame(self.body, style="WarnStrip.TFrame")
            strip.pack(fill="x", pady=(b.px(10), 0))
            ttk.Frame(strip, style="WarnAccent.TFrame", width=b.px(3)).pack(side="left", fill="y")
            ttk.Label(strip, text="WARNING   " + w, style="Warn.TLabel", wraplength=b.px(480),
                      justify="left").pack(side="left", fill="x", expand=True)
        btns = ttk.Frame(self.body)
        btns.pack(fill="x", pady=(b.px(16), 0))
        self.cancel_btn = ttk.Button(btns, text="CANCEL", style="Secondary.TButton", command=self.cancel)
        self.cancel_btn.pack(side="right")
        self.print_btn = ttk.Button(btns, text="PRINT", style="Main.TButton", command=self.confirm)
        self.print_btn.pack(side="right", padx=(0, b.px(8)))
        self.present(self.cancel_btn)

    def confirm(self):
        self._finish(True)

    def cancel(self):
        self._finish(False)

    def _finish(self, ok):
        cb, self.on_result = self.on_result, None  # answer once (Esc, ✕ and buttons all land here)
        self.result = ok
        self.close()
        if cb:
            cb(ok)


class UpdatesDialog(_Dialog):
    """This version, the shared update folder, and UPDATE when the folder has a newer build
    (DECISIONS 20)."""

    def __init__(self, app):
        super().__init__(app, "UPDATES")
        frm = self.body
        wrap = b.px(460)
        ttk.Label(frm, text=f"This is version {updater.APP_VERSION}.").pack(anchor="w", pady=(b.px(12), 0))

        Caption(frm, "Update folder").pack(anchor="w", pady=(b.px(12), b.px(4)))
        row = ttk.Frame(frm)
        row.pack(fill="x")
        self.folder = tk.StringVar(value=app.settings["update_folder"])
        self.folder_entry = ttk.Entry(row, textvariable=self.folder, state="readonly", width=48, font=b.FONT_BODY)
        self.folder_entry.pack(side="left", fill="x", expand=True)
        self.browse_btn = ttk.Button(row, text="CHOOSE...", style="Inline.Secondary.TButton", command=self.browse)
        self.browse_btn.pack(side="left", padx=(b.px(8), 0))
        ttk.Label(frm, text="The shared folder the new versions are put in (with latest.json), for example "
                            "\\\\server\\share\\IO Label Maker.", style="Hint.TLabel", wraplength=wrap,
                  justify="left").pack(anchor="w", pady=(b.px(3), 0))
        self.result_line = MessageLine(frm, row, wraplength=wrap)

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(b.px(18), 0))
        self.check_btn = ttk.Button(btns, text="CHECK NOW", style="Secondary.TButton", command=self.check)
        self.check_btn.pack(side="left")
        ttk.Button(btns, text="CLOSE", style="Secondary.TButton", command=self.cancel).pack(side="right")
        self.update_btn = ttk.Button(btns, text="UPDATE", style="Main.TButton", command=self.install)
        self.update_btn.pack(side="right", padx=(0, b.px(8)))
        self.update_btn.state(["disabled"])
        self.present(self.check_btn)
        self.check()

    def browse(self):
        folder = filedialog.askdirectory(parent=self, title="Update folder",
                                         initialdir=self.folder.get() or os.path.expanduser("~"))
        if folder:
            folder = os.path.normpath(folder)
            self.folder.set(folder)
            self.app.settings.set("update_folder", folder)
            self.check()

    def check(self):
        if not self.folder.get():
            self._show(None, "Choose the update folder to look for new versions.", "hint")
            return
        self._show(None, "Checking...", "hint")
        self.check_btn.state(["disabled"])
        self.app.check_for_update(on_done=self._checked)

    def _checked(self, update, error):
        if not self.winfo_exists():
            return
        self.check_btn.state(["!disabled"])
        if error:
            self._show(None, error, "error")
        elif update is None:
            self._show(None, f"Version {updater.APP_VERSION} is the latest.", "hint")
        elif not updater.can_install():
            self._show(update, f"Version {update.version} is available. This copy runs from source, so it is not "
                               f"replaced: rebuild or pull instead.", "hint")
        else:
            self._show(update, f"Version {update.version} is available. UPDATE replaces this copy "
                               f"({os.path.basename(sys.executable)}) and restarts it.", "hint")

    def _show(self, update, text, kind):
        self.update_info = update
        self.result_line.show(text, kind)
        ok = update is not None and updater.can_install()
        self.update_btn.state(["!disabled"] if ok else ["disabled"])

    def install(self):
        u = getattr(self, "update_info", None)
        if u is None or not updater.can_install() or self.app.busy:
            return
        self._show(None, f"Copying version {u.version}...", "hint")
        self.check_btn.state(["disabled"])
        self.browse_btn.state(["disabled"])
        holder = {}

        def work():
            try:
                holder["exe"] = updater.install(u)
            except updater.UpdateError as e:
                holder["error"] = str(e)
            except Exception as e:  # noqa: BLE001
                holder["error"] = f"The update failed: {e}"

        t = threading.Thread(target=work, daemon=True)
        t.start()

        def wait():
            if t.is_alive():
                self.after(100, wait)
                return
            if "error" in holder:
                self.check_btn.state(["!disabled"])
                self.browse_btn.state(["!disabled"])
                self._show(u, holder["error"], "error")
                return
            try:
                updater.restart(holder["exe"])
            except OSError as e:
                self._show(None, f"Updated to {u.version}, but it could not be started ({e}). "
                                 f"Close this window and open the label maker again.", "error")
                return
            self.app.destroy()  # the new version is starting

        self.after(100, wait)


class PrinterSetupDialog(_Dialog):
    """Printer, mode, resolution, X/Y offset, orientation, ZPL graphics, and the alignment test."""

    def __init__(self, app):
        super().__init__(app, "PRINTER SETUP")
        s = app.settings
        frm = self.body
        try:
            printers = zebra.list_printers()
        except Exception:  # noqa: BLE001
            printers = []
        current = app.printer_name()
        if current and current not in printers:
            printers.insert(0, current)

        Caption(frm, "Printer").pack(anchor="w", pady=(b.px(12), b.px(4)))
        self.printer = tk.StringVar(value=current)
        self.printer_box = ttk.Combobox(frm, textvariable=self.printer, values=printers, state="readonly",
                                        width=44)
        self.printer_box.pack(fill="x")
        self.printer_box.bind("<<ComboboxSelected>>", lambda e: self._printer_changed(auto_mode=True))
        self.driver_line = MessageLine(frm, self.printer_box, wraplength=b.px(460))

        Caption(frm, "Print mode").pack(anchor="w", pady=(b.px(12), b.px(4)))
        self.mode = tk.StringVar(value=app.print_mode(current) if current else "zpl")
        ttk.Radiobutton(frm, text="ZPL, sent straight to the Zebra (recommended)", value="zpl",
                        variable=self.mode, command=self._refresh).pack(anchor="w")
        ttk.Radiobutton(frm, text="Windows driver (other printers, testing)", value="driver",
                        variable=self.mode, command=self._refresh).pack(anchor="w", pady=(b.px(2), 0))

        Caption(frm, "Printer resolution").pack(anchor="w", pady=(b.px(12), b.px(4)))
        self.dpi = tk.IntVar(value=int(s["printer_dpi"]))
        self.dpi_rbs = [
            ttk.Radiobutton(frm, text="300 dpi (Zebra ZD421t ZD4A043, this site's printer)", value=300,
                            variable=self.dpi, command=self._refresh),
            ttk.Radiobutton(frm, text="203 dpi", value=203, variable=self.dpi, command=self._refresh)]
        self.dpi_rbs[0].pack(anchor="w")
        self.dpi_rbs[1].pack(anchor="w", pady=(b.px(2), 0))
        self.dpi_note = ttk.Label(frm, text="", style="Hint.TLabel", wraplength=b.px(460))  # shown in driver mode

        Caption(frm, "Position offset (printer dots)").pack(anchor="w", pady=(b.px(12), b.px(4)))
        off = ttk.Frame(frm)
        off.pack(fill="x")
        self.ox, self.oy = tk.StringVar(value=str(s["offset_x"])), tk.StringVar(value=str(s["offset_y"]))
        vcmd = (self.register(self._ok_offset), "%P")
        self.mm_labels = []
        for col, (label, var, hint) in enumerate((("X", self.ox, "+ moves right"), ("Y", self.oy, "+ moves down"))):
            cell = ttk.Frame(off)
            cell.grid(row=0, column=col, sticky="w", padx=(0 if col == 0 else b.px(24), 0))
            ttk.Label(cell, text=label, style="Field.TLabel").pack(side="left", padx=(0, b.px(6)))
            sp = ttk.Spinbox(cell, from_=-zebra.OFFSET_LIMIT, to=zebra.OFFSET_LIMIT, textvariable=var, width=5,
                             validate="key", validatecommand=vcmd, font=b.FONT_BODY, wrap=False)
            sp.pack(side="left")
            sp.bind("<FocusOut>", lambda e, v=var: v.get() in ("", "-") and v.set("0"))
            mm = ttk.Label(cell, text="", style="Hint.TLabel")
            mm.pack(side="left", padx=(b.px(8), 0))
            self.mm_labels.append((mm, var, hint))
            var.trace_add("write", lambda *a: self._refresh())
        self.rotate = tk.BooleanVar(value=bool(s["rotate_180"]))
        ttk.Checkbutton(frm, text="TURN PRINT 180°", style="Toggle.Toolbutton", variable=self.rotate) \
            .pack(anchor="w", pady=(b.px(10), 0))
        ttk.Label(frm, text="Only if the roll comes out with the pre-printed art upside down.",
                  style="Hint.TLabel").pack(anchor="w", pady=(b.px(3), 0))

        Caption(frm, "ZPL graphics").pack(anchor="w", pady=(b.px(12), b.px(4)))
        self.compression = tk.StringVar(value=s["zpl_compression"])
        self.comp_rbs = [
            ttk.Radiobutton(frm, text="Compressed (Z64, recommended)", value="z64", variable=self.compression),
            ttk.Radiobutton(frm, text="Uncompressed (only if the printer rejects compressed graphics)",
                            value="hex", variable=self.compression)]
        self.comp_rbs[0].pack(anchor="w")
        self.comp_rbs[1].pack(anchor="w", pady=(b.px(2), 0))

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(b.px(18), 0))
        ttk.Button(btns, text="ALIGNMENT TEST", style="Secondary.TButton", command=self.alignment_test) \
            .pack(side="left")
        ttk.Button(btns, text="CANCEL", style="Secondary.TButton", command=self.cancel).pack(side="right")
        self.save_btn = ttk.Button(btns, text="SAVE", style="Main.TButton", command=self.save)
        self.save_btn.pack(side="right", padx=(0, b.px(8)))

        self._info = {}
        self._printer_changed(auto_mode=False)
        self.present(self.printer_box)

    @staticmethod
    def _ok_offset(p):
        if p in ("", "-"):
            return True
        body = p[1:] if p.startswith("-") else p
        return body.isascii() and body.isdigit() and len(body) <= 3 and abs(int(p)) <= zebra.OFFSET_LIMIT

    def _printer_changed(self, auto_mode):
        name = self.printer.get()
        if auto_mode and name:
            self.mode.set("zpl" if zebra.is_zebra(name) else "driver")
        self.driver_line.show(f"Reading {name}..." if name else "Choose a printer.", "hint")
        self._info.pop(name, None)
        # GetDeviceCaps can be slow for a network printer: read it off the Tk thread.
        holder = {}

        def work():
            try:
                holder["info"] = zebra.device_info(name)
            except Exception as e:  # noqa: BLE001
                holder["error"] = e

        t = threading.Thread(target=work, daemon=True)
        t.start()

        def wait():
            if not self.winfo_exists():
                return
            if t.is_alive():
                self.after(80, wait)
                return
            if self.printer.get() != name:
                return
            self._info[name] = holder.get("info")
            if "error" in holder:
                self.driver_line.show(f"Could not read this printer: {zebra._win_msg(holder['error'])}", "error")
            self._refresh()

        if name:
            self.after(80, wait)
        self._refresh()

    def _target_dpi(self):
        info = self._info.get(self.printer.get())
        if self.mode.get() == "driver":
            return info.dpi_x if info else None
        return self.dpi.get()

    def _refresh(self):
        if not self.winfo_exists():
            return
        zpl = self.mode.get() == "zpl"
        for rb in self.dpi_rbs + self.comp_rbs:
            rb.configure(state="normal" if zpl else "disabled")
        info = self._info.get(self.printer.get())
        dpi = self._target_dpi()
        if info:
            paper = f"{info.paper_in[0]:.2f} x {info.paper_in[1]:.2f} in"
            text = f"Driver: {info.dpi_x} dpi, paper {paper}."
            if zpl and info.dpi_x != self.dpi.get():
                self.driver_line.show(f"The driver reports {info.dpi_x} dpi but {self.dpi.get()} dpi is chosen. "
                                      f"Labels would print at the wrong size.", "error")
            elif not zpl and not info.paper_is_4x6:
                self.driver_line.show(text + " Not 4 x 6 in: the label prints at actual size in the corner.",
                                      "error")
            else:
                self.driver_line.show(text, "hint")
        if zpl:
            self.dpi_note.pack_forget()
        else:
            self.dpi_note.configure(text="In driver mode the driver's own resolution is used.")
            if not self.dpi_note.winfo_manager():
                self.dpi_note.pack(anchor="w", pady=(b.px(3), 0), after=self.dpi_rbs[1])
        for mm, var, hint in self.mm_labels:
            v = var.get()
            if dpi and v not in ("", "-"):
                mm.configure(text=f"{int(v) * 25.4 / dpi:+.2f} mm   {hint}")
            else:
                mm.configure(text=hint)

    def _values(self):
        def num(v):
            return int(v.get()) if v.get() not in ("", "-") else 0
        return {"printer_name": self.printer.get(), "print_mode": self.mode.get(),
                "printer_dpi": int(self.dpi.get()), "offset_x": num(self.ox), "offset_y": num(self.oy),
                "rotate_180": bool(self.rotate.get()), "zpl_compression": self.compression.get()}

    def save(self):
        self.app.apply_printer_settings(self._values())
        self.app._status("Printer setup saved.")
        self.close()

    def alignment_test(self):
        self.app.apply_printer_settings(self._values())
        self.close()
        self.app.after(50, lambda: self.app.print_labels(alignment=True))


def prepare_process():
    """Startup order, TK_INTERFACE_RULES section 1 (before any Tk window)."""
    multiprocessing.freeze_support()
    declare_dpi_awareness()
    set_app_user_model_id()
    return b.load_bundled_fonts()


def main():
    prepare_process()
    if os.environ.get("LABELMAKER_SELFTEST"):  # end-to-end check of a built .exe (selftest.py, DECISIONS 9.5)
        import selftest
        selftest.run(sys.modules[__name__])
        return
    App().mainloop()


if __name__ == "__main__":
    main()
