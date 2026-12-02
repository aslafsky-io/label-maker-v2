"""Screenshot the Label Maker window in both appearances, at UI scale 1.0 and 1.5, for every label
type, plus the date picker open and an inline error. Uses a throw-away settings folder so the
user's own settings are not touched.

Run from the project root:  .venv\\Scripts\\python tools\\capture_ui.py [out_dir]
The window appears on screen briefly (topmost) while each shot is taken.
"""
import datetime as dt
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "screenshots"))
os.makedirs(OUT, exist_ok=True)
os.environ["LABELMAKER_SETTINGS_DIR"] = tempfile.mkdtemp(prefix="labelmaker-capture-")

from PIL import ImageGrab  # noqa: E402

import app as appmod  # noqa: E402
import branding as b  # noqa: E402

appmod.prepare_process()
REPORT = {}

# A fake Zebra for the dialog captures: nothing is sent anywhere (PRINT is cancelled), and the
# driver query is answered locally.
import zebra  # noqa: E402

FAKE_ZEBRA = "ZDesigner ZD421-300dpi ZPL"
_real_list = zebra.list_printers
zebra.list_printers = lambda: [FAKE_ZEBRA] + _real_list()
zebra.device_info = lambda name: zebra.DeviceInfo(300, 300, (4.0, 6.0), (0, 0))


def grab(win, name, extra=None):
    win.update_idletasks()
    win.update()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    x2, y2 = x + win.winfo_width(), y + win.winfo_height()
    if extra is not None:
        ex, ey = extra.winfo_rootx(), extra.winfo_rooty()
        x, y = min(x, ex), min(y, ey)
        x2, y2 = max(x2, ex + extra.winfo_width()), max(y2, ey + extra.winfo_height())
    img = ImageGrab.grab(bbox=(x, y, x2, y2), all_screens=True)
    path = os.path.join(OUT, name + ".png")
    img.save(path)
    REPORT.setdefault("shots", []).append(dict(name=name, size=img.size))
    print("saved", path, img.size)


def run(scale, appearance):
    os.environ["LABELMAKER_UI_SCALE"] = str(scale)
    a = appmod.App()
    a.attributes("-topmost", True)
    a.set_appearance(appearance)
    tag = f"{appearance.lower()}_{int(scale * 100)}"
    steps = []

    def fill(type_key, start, count, per, batch="", roll=""):
        def f():
            a._apply_type(type_key)
            a._placeholder_clear()
            a.serial_var.set(start)
            a.count_var.set(str(count))
            a.per_var.set(str(per))
            if type_key == "cf":
                a.set_batch(batch)
                a.set_roll_ids(roll if isinstance(roll, list) else [roll] * count)
            else:
                a._set_date(dt.date(2026, 11, 18))
            a.type_box.focus_set()
        return f

    def generate():
        a._validate()
        a.generate()

    def wait_job(then):
        def w():
            if a.busy or a.job is None:
                a.after(100, w)
            else:
                a.after(400, then)
        return w

    def shot(name, extra=None):
        return lambda: grab(a, f"{tag}_{name}", extra() if extra else None)

    seq = [
        (fill("ink", "IS-4095", 3, 2), 300), (generate, 0),
    ]

    def chain(items, i=0):
        if i >= len(items):
            REPORT.setdefault("fonts", {})[tag] = a.font_check
            REPORT.setdefault("window", {})[tag] = dict(size=(a.winfo_width(), a.winfo_height()),
                                                        minsize=a.minsize(), scale=b.UI_SCALE)
            a.destroy()
            return
        fn, delay = items[i]
        if fn == "WAIT":
            a.after(100, wait_job(lambda: chain(items, i + 1)))
            return
        fn()
        a.after(delay or 50, lambda: chain(items, i + 1))

    items = [
        (fill("ink", "IS-4095", 3, 2), 300), (generate, 50), ("WAIT", 0), (shot("1_ink"), 50),
        (lambda: a.open_calendar(), 500), (shot("2_ink_calendar", lambda: a._cal_win), 50),
        (lambda: a._calendar_move(1), 200), (lambda: a._close_calendar(), 200),
        (fill("peek", "PM-9998", 3, 1), 300), (generate, 50), ("WAIT", 0), (shot("3_peek_rollover"), 50),
        (fill("cf", "5001", 2, 3, "A4-07-01", ["Engineering Trial Roll 07", "R-5002"]), 300), (generate, 50),
        ("WAIT", 0), (shot("4_cf"), 50),
        (lambda: (a.layer_var.set(True), a._redraw_preview()), 600), (shot("5_cf_print_layer"), 50),
        (lambda: (a.layer_var.set(False), a.set_roll_ids(["Engineering trial roll for customer XYZ"]),
                  a.roll_entries[0].focus_set()), 600),
        (shot("6_cf_inline_error"), 50),
        # Monochrome template (DECISIONS 11)
        (lambda: (a.set_roll_ids(["Engineering", "R-5002"]), a.template_btns["mono"].invoke()), 300),
        (generate, 50), ("WAIT", 0), (shot("9_cf_monochrome"), 50),
        (lambda: (a.layer_var.set(True), a._redraw_preview()), 600), (shot("10_cf_monochrome_print_layer"), 50),
        (lambda: (a.layer_var.set(False), a.template_btns["color"].invoke()), 300),
        # Printer setup and the print confirm dialog. A fake Zebra stands in (no printer is
        # touched): device_info and list_printers are patched at the top of this script.
        (lambda: (a.set_roll_ids(["Engineering", "R-5002"]), a.settings.set("printer_name", FAKE_ZEBRA),
                  a.settings.set("print_mode", "zpl"), a.settings.set("offset_x", 6),
                  a.settings.set("offset_y", -4)), 300),
        (generate, 50), ("WAIT", 0),
        (lambda: setattr(a, "_setup", appmod.PrinterSetupDialog(a)), 700),
        (lambda: grab(a._setup, f"{tag}_7_printer_setup"), 50),
        (lambda: a._setup.cancel(), 300),
        (lambda: a.print_labels(), 900),
        (lambda: grab(a._confirm_dialog, f"{tag}_8_confirm_print"), 50),
        (lambda: a._confirm_dialog.cancel(), 300),
    ]
    a.after(800, lambda: chain(items))
    a.mainloop()


def run_min_125():
    """Carbon Fiber with a rollover warning and an inline error, at 125 % and the minimum window
    size (the smallest working area: a 1366x768 screen at 125 %)."""
    import time
    os.environ["LABELMAKER_UI_SCALE"] = "1.25"
    a = appmod.App()
    a.attributes("-topmost", True)
    a.set_appearance("Dark")

    def pump(s):
        end = time.time() + s
        while time.time() < end:
            a.update()
            time.sleep(0.01)

    pump(0.8)
    mw, mh = a.minsize()
    a.geometry(f"{mw}x{mh}")
    pump(0.4)
    a._apply_type("cf")
    a._placeholder_clear()
    a.serial_var.set("FR-9999-1600")
    a.count_var.set("3")
    a.per_var.set("2")
    a.set_batch("A4-07-01")
    a.set_roll_ids(["Engineering trial roll for customer XYZ", "R-10000", "R-10001"])
    pump(0.6)
    a.roll_entries[0].focus_force()
    pump(0.6)
    grab(a, "min_125_cf_error_rollover")
    ca, m = a.fields_area.canvas, a.roll_msg
    REPORT["min_125"] = dict(
        window=(a.winfo_width(), a.winfo_height()), minsize=a.minsize(),
        fields_scroll=bool(a.fields_area.vsb.winfo_manager()),
        roll_error_visible=bool(m.winfo_ismapped() and ca.winfo_rooty() <= m.winfo_rooty()
                                and m.winfo_rooty() + m.winfo_height() <= ca.winfo_rooty() + ca.winfo_height() + 1),
        generate_visible=bool(a.generate_btn.winfo_ismapped()))
    a.destroy()


for scale in (1.0, 1.5):
    for appearance in ("Dark", "Light"):
        run(scale, appearance)
run_min_125()
with open(os.path.join(OUT, "capture_report.json"), "w") as fh:
    json.dump(REPORT, fh, indent=1, default=str)
print(json.dumps({k: v for k, v in REPORT.items() if k != "shots"}, indent=1, default=str))
