"""End-to-end self-test of the BUILT .exe (DECISIONS 9.5). Runs only when the environment variable
LABELMAKER_SELFTEST is set to an output folder; a normal launch never imports this module.

    set LABELMAKER_SELFTEST=C:\\temp\\selftest
    set LABELMAKER_SELFTEST_PHASE=1      (2 = the restart check)
    "IO Label Maker.exe"

Phase 1 drives the real window: all three label types (generate, SAVE PDF with and without
artwork, OPEN PDF), PRINT through the Windows driver to "Microsoft Print to PDF" compared with the
saved PDF, PRINT in ZPL mode to the confirm dialog and CANCEL (nothing sent), fonts, icon, both
appearances, screenshots; then saves settings. Phase 2 restarts and checks the settings came back.
Results: report_phase<N>.json in the output folder. No real printer is used.
"""
import datetime as dt
import json
import os
import sys
import time
import traceback

import numpy as np
import pymupdf as fitz

import branding as b
import label_config as cfg
import labelgen as lg
import zebra

PDF_PRINTER = "Microsoft Print to PDF"
FAKE_ZEBRA = "ZDesigner ZD421-300dpi ZPL (self-test, not a real printer)"
VALUES = {
    "ink": dict(start="IS-4095", count="2", per="2"),
    "peek": dict(start="PM-9999", count="2", per="1"),
    "cf": dict(start="5001", count="2", per="3", batch="A4-07-01", rolls=["Engineering Trial Roll 07", "R-5002"]),
}
CBAM2_EXPECTED = {"ink2_int": ["BC001", "BC002"], "ink2_ext": ["IS-0001", "IS-0002"],
                  "peek2_int": ["J-PE-SV-001", "J-PE-SV-002"], "peek2_ext": ["PM-0001", "PM-0002"]}


def run(app_module):
    out = os.environ["LABELMAKER_SELFTEST"]
    phase = os.environ.get("LABELMAKER_SELFTEST_PHASE", "1")
    os.makedirs(out, exist_ok=True)
    os.environ["LABELMAKER_SETTINGS_DIR"] = os.path.join(out, "settings")
    report = {"phase": phase, "frozen": bool(getattr(sys, "frozen", False)),
              "meipass": getattr(sys, "_MEIPASS", None), "exe": sys.executable, "checks": {}}
    a = app_module.App()
    try:
        steps = _phase1 if phase == "1" else _phase2
        steps(a, out, report)
        report["ok"] = all(v.get("ok", False) for v in report["checks"].values())
    except Exception:  # noqa: BLE001
        report["ok"] = False
        report["error"] = traceback.format_exc()
    finally:
        with open(os.path.join(out, f"report_phase{phase}.json"), "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=1, default=str)
        try:
            a.destroy()
        except Exception:  # noqa: BLE001
            pass


# ---------------------------------------------------------------- helpers
def pump(a, secs):
    end = time.time() + secs
    while time.time() < end:
        a.update()
        time.sleep(0.01)


def wait(a, cond, timeout=60):
    end = time.time() + timeout
    while not cond() and time.time() < end:
        pump(a, 0.05)
    return cond()


def grab(win, path, frame=False):
    from PIL import ImageGrab
    win.update()
    if frame:  # the whole window including the title bar (icon)
        import ctypes
        from ctypes import wintypes
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        rc = wintypes.RECT()
        ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rc), ctypes.sizeof(rc))
        box = (rc.left, rc.top, rc.right, rc.bottom)
    else:
        x, y = win.winfo_rootx(), win.winfo_rooty()
        box = (x, y, x + win.winfo_width(), y + win.winfo_height())
    ImageGrab.grab(bbox=box, all_screens=True).save(path)


def fill(a, key):
    v = VALUES[key]
    a._apply_type(key)
    a._placeholder_clear()
    a.serial_var.set(v["start"])
    a.count_var.set(v["count"])
    a.per_var.set(v["per"])
    if key == "cf":
        a.set_batch(v["batch"])
        a.set_roll_ids(v["rolls"])
    else:
        a._set_date(dt.date(2026, 11, 18))
    pump(a, 0.3)


def raster(path_or_page, dpi, page_no=0, crop=None):
    page = fitz.open(path_or_page)[page_no] if isinstance(path_or_page, str) else path_or_page
    pix = page.get_pixmap(dpi=dpi, alpha=False, colorspace=fitz.csGRAY)
    arr = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w) < 128
    return arr[:crop[1], :crop[0]] if crop else arr


# ---------------------------------------------------------------- phase 1
def _phase1(a, out, report):
    c = report["checks"]
    a.attributes("-topmost", True)
    pump(a, 1.0)
    # resources come from the bundle
    files = [b.APP_ICON, b.CIRCLE_MARK["dark"], b.CIRCLE_MARK["light"], lg.resource_path("assets/Thermal Labels.pdf"),
             lg.resource_path("assets/kerning_kit_regular.json"), lg.resource_path("assets/qr_modules_29x29.txt"),
             lg.resource_path("assets/monochrome-labels.pdf")] + \
        [lg.resource_path(cfg.LABEL_TYPES[k].mono_pdf) for k in CBAM2_EXPECTED] + \
        list(b.MONTSERRAT_FILES.values())
    meipass = getattr(sys, "_MEIPASS", "")
    c["bundled_files"] = dict(ok=all(os.path.isfile(f) and f.startswith(meipass) for f in files), files=files)
    # CBAM 2 Ink and PEEK (DECISIONS 19, 21): monochrome only, each built from its own bundled template
    cbam2 = {}
    for k in CBAM2_EXPECTED:
        j = lg.build(k, "1", serial_count=2, date=dt.date(2026, 11, 18), template="mono")
        cbam2[k] = [i.serial for i in j.items]
    c["cbam2_build"] = dict(ok=cbam2 == CBAM2_EXPECTED, serials=cbam2)
    c["fonts_ui"] = dict(ok=a.font_check.get("TkTextFont") == "Montserrat"
                         and a.font_check.get("entry_widget") == "Montserrat", detail=a.font_check)
    import ctypes
    hwnd = ctypes.windll.user32.GetParent(a.winfo_id())
    big = ctypes.windll.user32.SendMessageW(hwnd, 0x7F, 1, 0)    # WM_GETICON ICON_BIG
    small = ctypes.windll.user32.SendMessageW(hwnd, 0x7F, 0, 0)  # ICON_SMALL
    get_class = ctypes.windll.user32.GetClassLongPtrW
    get_class.restype = ctypes.c_void_p
    cls_icon = get_class(hwnd, -14) or get_class(hwnd, -34)      # GCLP_HICON / GCLP_HICONSM
    exe_icons = ctypes.windll.shell32.ExtractIconExW(sys.executable, -1, None, None, 0)
    # Tk's "wm iconbitmap -default" sets the icon on the window class, so check that too.
    c["icon"] = dict(ok=bool(big or small or cls_icon) and exe_icons >= 1, window_big=big, window_small=small,
                     class_icon=bool(cls_icon), exe_icon_groups=exe_icons)

    saved = {}
    opened = []
    real_startfile = os.startfile
    for key in ("ink", "peek", "cf"):
        fill(a, key)
        a.generate()
        ok = wait(a, lambda: not a.busy and a.job is not None)
        job = a.job
        pdfs = {}
        for art in (False, True):
            a.artwork_var.set(art)
            a._artwork_changed()
            path = os.path.join(out, f"{key}_{'artwork' if art else 'print'}.pdf")
            app_fd = sys.modules[type(a).__module__].filedialog
            orig = app_fd.asksaveasfilename
            app_fd.asksaveasfilename = lambda **kw: path
            try:
                a.save_pdf()
                wait(a, lambda: not a.busy)
            finally:
                app_fd.asksaveasfilename = orig
            doc = fitz.open(path)
            pdfs[art] = dict(path=path, pages=doc.page_count, images=len(doc[0].get_images()),
                             text_has_serial=job.items[0].serial in doc[0].get_text())
        a.artwork_var.set(False)
        a._artwork_changed()
        # OPEN PDF: really opens the viewer for the first type; records the call for the others
        if key != "ink":
            os.startfile = lambda p: opened.append(p)
        try:
            a.open_pdf()
            wait(a, lambda: not a.busy)
        finally:
            os.startfile = real_startfile
        if key == "ink":
            opened.append("viewer launched: " + a.status.cget("text"))
        expect = job.total_labels
        saved[key] = pdfs[False]["path"]
        c[f"{key}_generate_save"] = dict(
            ok=ok and pdfs[False]["pages"] == expect and pdfs[True]["pages"] == expect
            and pdfs[False]["images"] == 0 and pdfs[True]["images"] == 3
            and pdfs[False]["text_has_serial"] and pdfs[True]["text_has_serial"],
            serials=[i.serial for i in job.items], labels=expect, pdfs=pdfs, warnings=job.warnings)
        for theme_name in ("Dark", "Light"):
            a.set_appearance(theme_name)
            pump(a, 0.5)
            grab(a, os.path.join(out, f"exe_{key}_{theme_name.lower()}.png"), frame=True)
    c["open_pdf"] = dict(ok=len(opened) == 3, calls=opened)

    # PRINT through the Windows driver to Microsoft Print to PDF; compare with the saved PDF.
    if PDF_PRINTER in zebra.list_printers():
        fill(a, "cf")
        a.generate()
        wait(a, lambda: not a.busy and a.job is not None)
        a.settings.set("printer_name", PDF_PRINTER)
        a.settings.set("print_mode", "driver")
        driver_pdf = os.path.join(out, "cf_driver_print.pdf")
        real_driver = zebra.print_driver
        zebra.print_driver = lambda job, printer, ox, oy, rot: real_driver(job, printer, ox, oy, rot,
                                                                          output_file=driver_pdf)
        try:
            a.print_labels()
            wait(a, lambda: a._confirm_dialog is not None, 30)
            dlg = a._confirm_dialog
            pump(a, 0.4)
            grab(dlg, os.path.join(out, "exe_confirm_driver.png"))
            dlg.print_btn.invoke()
            pump(a, 0.3)
            wait(a, lambda: not a.busy, 120)
        finally:
            zebra.print_driver = real_driver
        status = a.status.cget("text")
        got = raster(driver_pdf, 600, crop=(2400, 3600))
        want = raster(saved["cf"], 600)
        agree = float((got == want).mean()) if got.shape == want.shape else 0.0
        c["print_driver_pdf"] = dict(ok=agree > 0.995 and status.startswith("Sent"), agree=agree,
                                     status=status, pages=fitz.open(driver_pdf).page_count, job_dpi=a.job.dpi)
    else:
        c["print_driver_pdf"] = dict(ok=False, error="Microsoft Print to PDF not installed")

    # PRINT in ZPL mode: confirm dialog with the right details; CANCEL sends nothing.
    sent = []
    a.sender = lambda printer, data, name: sent.append(len(data))
    real_info = zebra.device_info
    zebra.device_info = lambda name: zebra.DeviceInfo(300, 300, (4.0, 6.0), (0, 0))
    try:
        a.settings.set("printer_name", FAKE_ZEBRA)
        a.settings.set("print_mode", "zpl")
        a.settings.set("printer_dpi", 300)
        fill(a, "ink")
        a.generate()
        wait(a, lambda: not a.busy and a.job is not None)
        a.print_labels()
        wait(a, lambda: a._confirm_dialog is not None, 30)
        dlg = a._confirm_dialog
        pump(a, 0.4)
        grab(dlg, os.path.join(out, "exe_confirm_zpl.png"))
        texts = [w.cget("text") for f in dlg.body.winfo_children() for w in f.winfo_children()
                 if w.winfo_class() == "TLabel"]
        focus_on_cancel = dlg.focus_get() is dlg.cancel_btn
        dlg.cancel()
        pump(a, 0.3)
        expected = [FAKE_ZEBRA, "ZPL (Zebra)", "300 dpi", "4 labels: 2 S/Ns x 2 each", "IS-4095 to IS-4096"]
        c["print_zpl_confirm_cancel"] = dict(
            ok=all(e in texts for e in expected) and focus_on_cancel and sent == []
            and "Nothing was sent" in a.status.cget("text"),
            dialog_texts=texts, focus_on_cancel=focus_on_cancel, sent=sent)
    finally:
        zebra.device_info = real_info

    # Monochrome template (DECISIONS 11): generate and save; the whole label is the print layer.
    a.template_btns["mono"].invoke()
    pump(a, 0.3)
    fill(a, "ink")
    a.generate()
    wait(a, lambda: not a.busy and a.job is not None)
    mono_path = os.path.join(out, "ink_mono.pdf")
    app_fd = sys.modules[type(a).__module__].filedialog
    orig = app_fd.asksaveasfilename
    app_fd.asksaveasfilename = lambda **kw: mono_path
    try:
        a.save_pdf()
        wait(a, lambda: not a.busy)
    finally:
        app_fd.asksaveasfilename = orig
    for theme_name in ("Dark", "Light"):
        a.set_appearance(theme_name)
        pump(a, 0.5)
        grab(a, os.path.join(out, f"exe_ink_mono_{theme_name.lower()}.png"), frame=True)
    md = fitz.open(mono_path)
    c["mono_generate_save"] = dict(
        ok=a.job.template == "mono" and md.page_count == a.job.total_labels and len(md[0].get_images()) == 2
        and "IS-4095" in md[0].get_text() and str(a.artwork_toggle.cget("state")) == "disabled",
        pages=md.page_count, images=len(md[0].get_images()), name=os.path.basename(mono_path))
    a.template_btns["color"].invoke()
    pump(a, 0.3)

    # label fonts: the saved PDFs embed the kit Montserrat for the field values
    fonts = {k: sorted({f[3] for f in fitz.open(p)[0].get_fonts()}) for k, p in saved.items()}
    c["fonts_labels"] = dict(ok=all(any("Montserrat" in n and "Regular" in n for n in v) for v in fonts.values()),
                             fonts=fonts)

    # settings to check after a restart
    a.set_appearance("Dark")
    a._apply_type("cf")
    a.settings.set("offset_x", 7)
    a.settings.set("offset_y", -3)
    a.settings.set("printer_dpi", 300)
    c["settings_written"] = dict(ok=os.path.isfile(a.settings.path), path=a.settings.path, data=a.settings.data)


# ---------------------------------------------------------------- phase 2 (restart)
def _phase2(a, out, report):
    c = report["checks"]
    pump(a, 1.0)
    s = a.settings
    c["settings_persist"] = dict(
        ok=s["appearance"] == "Dark" and a.mode == "dark" and a.type_key == "cf" and s["offset_x"] == 7
        and s["offset_y"] == -3 and s["printer_dpi"] == 300 and a.type_var.get() == "Carbon Fiber",
        data=s.data, mode=a.mode, type=a.type_key)
    # field memory (DECISIONS 12): Carbon Fiber's last entries come back; the date is today
    c["fields_persist"] = dict(
        ok=(a.serial_text(), a.count_var.get(), a.per_var.get(), a.batch_text(), a.roll_ids())
        == ("5001", "2", "3", "A4-07-01", ["Engineering Trial Roll 07", "R-5002"]) and a.date == dt.date.today(),
        fields=s["fields"], date=a.date_var.get())
    grab(a, os.path.join(out, "exe_restart_dark_cf.png"), frame=True)
