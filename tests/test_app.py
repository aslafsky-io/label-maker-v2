"""Behaviour tests for the desktop window (needs a Windows desktop session).

Run: .venv\\Scripts\\python -m pytest -q tests/test_app.py
Uses a throw-away settings folder; the window is shown briefly.
"""
import datetime as dt
import json
import os
import tempfile
import time

import pytest

os.environ["LABELMAKER_SETTINGS_DIR"] = tempfile.mkdtemp(prefix="labelmaker-test-")
os.environ["LABELMAKER_UI_SCALE"] = "1.0"

import app as appmod  # noqa: E402
import branding as b  # noqa: E402

appmod.prepare_process()


@pytest.fixture
def a(monkeypatch):
    # a fresh settings folder per test: remembered entries (DECISIONS 12) must not leak between tests
    monkeypatch.setenv("LABELMAKER_SETTINGS_DIR", tempfile.mkdtemp(prefix="labelmaker-test-"))
    w = appmod.App()
    w.update()
    w.deiconify()
    w.update()
    yield w
    try:
        w.destroy()
    except Exception:  # noqa: BLE001
        pass


def pump(w, secs=0.3):
    end = time.time() + secs
    while time.time() < end:
        w.update()
        time.sleep(0.01)


def type_into(w, entry, text):
    entry.focus_force()
    pump(w, 0.05)
    for ch in text:
        entry.event_generate("<KeyPress>", keysym=ch if ch.isalnum() else {"-": "minus", " ": "space"}.get(ch, ch))
    pump(w, 0.2)


def wait_job(w, timeout=30):
    end = time.time() + timeout
    while (w.busy or w.job is None) and time.time() < end:
        pump(w, 0.05)
    assert w.job is not None, "build did not finish"


def test_fonts_are_montserrat(a):
    pump(a, 0.3)
    assert a.font_check["TkTextFont"] == "Montserrat"
    assert a.font_check["entry_widget"] == "Montserrat"
    assert a.font_check["FONT_LABEL_weight"] == "bold"


def test_generate_disabled_until_valid_and_enter_generates(a):
    a._apply_type("ink")
    pump(a)
    assert str(a.generate_btn.cget("state")) == "disabled"  # no S/N yet
    a._placeholder_clear()
    a.serial_var.set("IS-4095")
    a.count_var.set("3")
    a.per_var.set("2")
    pump(a)
    assert a.serial_msg.cget("text") == "IS-4095 to IS-4097"
    assert a.summary.cget("text") == "3 S/Ns x 2 labels = 6 labels"
    assert str(a.generate_btn.cget("state")) == "normal"
    a.serial_entry.focus_force()
    pump(a, 0.05)
    a.serial_entry.event_generate("<Return>")
    wait_job(a)
    assert [i.serial for i in a.job.items] == ["IS-4095", "IS-4096", "IS-4097"]
    assert a.job.dpi == 300
    assert str(a.save_btn.cget("state")) == "normal"
    # changing an input makes the labels stale: actions disabled again
    a.per_var.set("1")
    pump(a)
    assert a.job is None and str(a.save_btn.cget("state")) == "disabled"


def test_labels_per_serial_validation(a):
    vc = lambda p: a._ok_int(p, 10)  # same function the Spinbox validatecommand calls
    assert vc("") and vc("1") and vc("10")
    assert not vc("0") and not vc("11") and not vc("a") and not vc("2.5") and not vc("-1")
    a.per_var.set("")
    a.per_spin.focus_force()
    pump(a, 0.05)
    a.type_box.focus_force()
    pump(a, 0.1)
    assert a.per_var.get() == "1"  # empty on focus-out reverts to 1


def test_inline_errors_under_fields(a):
    a._apply_type("ink")
    a._placeholder_clear()
    a.serial_var.set("PM-4095")
    pump(a)
    assert a.serial_msg.kind == "error" and "start with IS" in a.serial_msg.cget("text")
    assert str(a.serial_msg.cget("style")) == "FieldError.TLabel"
    a._apply_type("cf")
    a._placeholder_clear()
    a.serial_var.set("FR-5001-1600")
    a.set_batch("A4-07-01")
    a.set_roll_ids(["Engineering trial roll for customer XYZ"])
    pump(a)
    assert a.roll_msg.cget("text") == "Roll ID: Too long to fit on the label. Shorten by about 14 characters."
    assert str(a.generate_btn.cget("state")) == "disabled"
    a.set_roll_ids(["Roll ✓"])
    pump(a)
    assert "can't print" in a.roll_msg.cget("text")
    # with several S/Ns the message names the S/N whose Roll ID is wrong
    a.count_var.set("3")
    a.set_roll_ids(["R-1", "Roll ✓", "R-3"])
    pump(a)
    assert a.roll_msg.cget("text").startswith("Roll ID for FR-5002-1600: The label font can't print")


def test_free_text_cap_in_widget(a):
    a._apply_type("cf")
    pump(a)
    e = a.roll_entries[0]
    e.insert(0, "x" * 40)
    e.insert("end", "y")  # 41st character is refused by the validatecommand
    pump(a)
    assert len(a.roll_ids()[0]) == 40


# ---------------------------------------------------------------- batch boxes, roll ID rows (DECISIONS 16)
def test_batch_boxes_capitals_and_auto_advance(a):
    a._apply_type("cf")
    pump(a)
    assert len(a.batch_entries) == 3
    type_into(a, a.batch_entries[0], "a4")
    assert a.batch_vars[0].get() == "A4"  # always capitals
    assert a.focus_get() is a.batch_entries[1]  # on to the next box after two characters
    for ch in "07x1":  # "x" lands in the third box as "X"
        a.focus_get().event_generate("<KeyPress>", keysym=ch)
        pump(a, 0.05)
    pump(a, 0.1)
    assert a.batch_text() == "A4-07-X1"
    assert a.focus_get() is a.batch_entries[2]  # the last box keeps focus
    a.batch_entries[2].event_generate("<KeyPress>", keysym="2")  # a third character is refused
    pump(a, 0.1)
    assert a.batch_vars[2].get() == "X1"
    # only letters and digits
    a.batch_vars[2].set("")
    type_into(a, a.batch_entries[2], "-")
    assert a.batch_vars[2].get() == ""
    # Backspace in an empty box goes back to the previous one
    a.batch_entries[2].event_generate("<BackSpace>")
    pump(a, 0.1)
    assert a.focus_get() is a.batch_entries[1]
    # pasting a whole batch fills the boxes
    a.set_batch("")
    a.clipboard_clear()
    a.clipboard_append("b1-02-03")
    a.batch_entries[0].focus_force()
    pump(a, 0.05)
    a.batch_entries[0].event_generate("<<Paste>>")
    pump(a, 0.1)
    assert a.batch_text() == "B1-02-03"


def test_batch_errors_wait_until_focus_leaves_the_boxes(a):
    a._apply_type("cf")
    pump(a)
    type_into(a, a.batch_entries[0], "A4")
    assert a.focus_get() is a.batch_entries[1]
    assert a.batch_msg.kind != "error"  # moving box to box is not leaving the field
    a.type_box.focus_force()
    pump(a, 0.2)
    assert a.batch_msg.kind == "error" and "3 pairs" in a.batch_msg.cget("text")


def test_roll_id_row_per_serial(a):
    a._apply_type("cf")
    pump(a)
    assert len(a.roll_entries) == 1
    a._placeholder_clear()
    a.serial_var.set("5001")
    a.count_var.set("4")
    pump(a)
    assert len(a.roll_entries) == 4
    assert [lbl.cget("text") for _, lbl, _ in a.roll_rows] == [f"FR-{n}-1600" for n in range(5001, 5005)]
    a.set_batch("A4-07-01")
    a.set_roll_ids(["R-1", "R-2", "R-3"])
    pump(a)
    assert str(a.generate_btn.cget("state")) == "disabled"  # the fourth Roll ID is missing
    a.set_roll_ids(["R-1", "R-2", "R-3", "R-4"])
    pump(a)
    assert str(a.generate_btn.cget("state")) == "normal"
    a.generate()
    wait_job(a)
    assert [i.values["roll_id"] for i in a.job.items] == ["R-1", "R-2", "R-3", "R-4"]
    # fewer S/Ns drops rows; more brings back what was typed
    a.count_var.set("2")
    pump(a)
    assert len(a.roll_entries) == 2 and a.roll_ids() == ["R-1", "R-2"]
    a.count_var.set("3")
    pump(a)
    assert a.roll_ids() == ["R-1", "R-2", "R-3"]
    a.serial_var.set("7000")
    pump(a)
    assert a.roll_rows[2][1].cget("text") == "FR-7002-1600"  # the labels follow the S/Ns


def test_warning_strip_for_rollover(a):
    a._apply_type("peek")
    a._placeholder_clear()
    a.serial_var.set("PM-9998")
    a.count_var.set("3")
    pump(a)
    assert a.warn_strip.winfo_manager() == "pack"
    assert "PM-10000" in a.warn_label.cget("text")


def test_calendar_keyboard(a):
    a._apply_type("ink")
    a._set_date(dt.date(2026, 11, 18))
    pump(a)
    a.date_entry.focus_force()
    pump(a, 0.05)
    a.date_entry.event_generate("<Return>")  # Enter on the field opens the picker
    pump(a, 0.4)
    win = a._cal_win
    assert win is not None and win.winfo_ismapped()
    for key in ("Right", "Right", "Down"):
        win.focus_get().event_generate(f"<{key}>")
    pump(a, 0.1)
    win.focus_get().event_generate("<Return>")
    pump(a, 0.3)
    assert a._cal_win is None
    assert a.date == dt.date(2026, 11, 27) and a.date_var.get() == "11/27/2026"
    assert a.focus_get() is a.date_entry  # focus handed back
    # Escape cancels without changing the date
    a.date_entry.event_generate("<space>")
    pump(a, 0.4)
    a._cal_win.focus_get().event_generate("<Left>")
    a._cal_win.focus_get().event_generate("<Escape>")
    pump(a, 0.3)
    assert a._cal_win is None and a.date == dt.date(2026, 11, 27)
    a.set_today()
    assert a.date == dt.date.today()


def test_date_hidden_for_carbon_fiber(a):
    a._apply_type("cf")
    pump(a)
    assert not a.date_group.winfo_manager() and a.cf_group.winfo_manager() == "pack"
    a._apply_type("ink")
    pump(a)
    assert a.date_group.winfo_manager() == "pack" and not a.cf_group.winfo_manager()


def test_build_runs_off_the_tk_thread(a):
    a._apply_type("ink")
    a._placeholder_clear()
    a.serial_var.set("IS-1000")
    a.count_var.set(str(appmod.cfg.MAX_SERIALS))  # the most one GENERATE makes (10)
    a.per_var.set("1")
    pump(a)
    a.generate()
    assert a.busy and str(a.generate_btn.cget("text")) == "GENERATING..."
    ticks = 0
    end = time.time() + 60
    while a.busy and time.time() < end:  # the window keeps answering while it builds
        a.update()
        ticks += 1
        time.sleep(0.01)
    wait_job(a)
    assert len(a.job.items) == 10 and ticks > 5


def test_print_layer_preview_uses_print_bitmap(a, monkeypatch):
    calls = []
    real = appmod.lg.print_bitmap
    monkeypatch.setattr(appmod.lg, "print_bitmap", lambda page, dpi=300: calls.append(dpi) or real(page, dpi))
    a._apply_type("ink")
    a._placeholder_clear()
    a.serial_var.set("IS-4095")
    pump(a)
    a.generate()
    wait_job(a)
    a.layer_var.set(True)
    a._redraw_preview()
    assert calls and calls[-1] == 300
    assert "300 dpi" in a.preview_detail.cget("text")


def test_settings_remembered(a):
    a.set_appearance("Light")
    a._apply_type("cf")
    a.set_printer_dpi(203)
    with open(a.settings.path, encoding="utf-8") as fh:
        saved = json.load(fh)
    assert saved["appearance"] == "Light" and saved["label_type"] == "cf" and saved["printer_dpi"] == 203
    a.set_printer_dpi(300)
    a.set_appearance("System")


def test_theme_switch_swaps_logo(a):
    a.set_appearance("Dark")
    pump(a)
    assert a.mode == "dark"
    dark_img = str(a.mark_label.cget("image"))
    a.set_appearance("Light")
    pump(a)
    assert a.mode == "light" and str(a.mark_label.cget("image")) != dark_img
    a.set_appearance("System")


def test_min_size_fits_1366x768_at_125(a):
    # 1366 x 768 at 125 %: work area about 1366 x 728 physical px, minus the title bar
    assert b.px(b.MIN_W) * 1.25 <= 1366 - 16 and b.px(b.MIN_H) * 1.25 <= 728 - 40


# ---------------------------------------------------------------- Prompt 4: printing and threaded export
import zebra  # noqa: E402

FAKE_ZEBRA = "Fake ZDesigner ZD421-300dpi ZPL"


def ready_job(w, type_key="ink", start="IS-4095", count="2", per="2"):
    w._apply_type(type_key)
    w._placeholder_clear()
    w.serial_var.set(start)
    w.count_var.set(count)
    w.per_var.set(per)
    pump(w)
    w.generate()
    wait_job(w)


def fake_printer(w, monkeypatch, mode="zpl", dpi=300, paper=(4.0, 6.0)):
    sent = []
    w.settings.set("printer_name", FAKE_ZEBRA)
    w.settings.set("print_mode", mode)
    w.settings.set("printer_dpi", 300)
    w.settings.set("offset_x", 0)
    w.settings.set("offset_y", 0)
    monkeypatch.setattr(zebra, "device_info", lambda name: zebra.DeviceInfo(dpi, dpi, paper, (0, 0)))
    w.sender = lambda printer, data, name: sent.append((printer, data))
    return sent


def wait_dialog(w, timeout=10):
    end = time.time() + timeout
    while w._confirm_dialog is None and time.time() < end:
        pump(w, 0.05)
    assert w._confirm_dialog is not None, "confirm dialog did not appear"
    pump(w, 0.2)
    return w._confirm_dialog


def wait_idle(w, timeout=30):
    end = time.time() + timeout
    while w.busy and time.time() < end:
        pump(w, 0.05)
    assert not w.busy


def test_spinbox_rejects_non_ascii_digits(a):
    assert not a._ok_int("²", 10) and not a._ok_int("٣", 10) and not a._ok_int("1²", 100)
    assert a._ok_int("10", 10)


def test_confirm_comes_first_and_cancel_sends_nothing(a, monkeypatch):
    sent = fake_printer(a, monkeypatch)
    ready_job(a)
    a.after(10, a.print_labels)  # print_labels waits in the dialog; drive it from the event loop
    dlg = wait_dialog(a)
    assert sent == []  # nothing before the operator confirms
    assert dlg.focus_get() is dlg.cancel_btn  # focus starts on CANCEL
    dlg.event_generate("<Return>")  # Enter on CANCEL cancels
    pump(a, 0.3)
    assert a._confirm_dialog is None and sent == []
    assert "Nothing was sent" in a.status.cget("text")


def test_confirm_then_zpl_is_sent_once(a, monkeypatch):
    sent = fake_printer(a, monkeypatch)
    ready_job(a)
    a.after(10, a.print_labels)
    dlg = wait_dialog(a)
    dlg.print_btn.invoke()
    pump(a, 0.2)
    wait_idle(a)
    assert len(sent) == 1
    printer, data = sent[0]
    assert printer == FAKE_ZEBRA and data.startswith(b"^XA") and data.count(b"^XA") == 2
    decoded = zebra.decode_zpl(data.decode("ascii"))
    assert [c for _, c in decoded] == [2, 2] and decoded[0][0].shape == (1800, 1200)
    assert a.status.cget("text").startswith("Sent 4 labels to " + FAKE_ZEBRA)


def test_print_failure_is_reported(a, monkeypatch):
    fake_printer(a, monkeypatch)

    def boom(printer, data, name):
        raise zebra.PrintError("The printer is offline.")

    a.sender = boom
    ready_job(a, count="1", per="1")
    a.after(10, a.print_labels)
    wait_dialog(a).print_btn.invoke()
    pump(a, 0.2)
    wait_idle(a)
    assert a.status.cget("text") == "Printing failed: The printer is offline."
    assert str(a.status.cget("style")) == "FieldError.TLabel"


def test_driver_mode_rebuilds_at_device_dpi(a, monkeypatch):
    fake_printer(a, monkeypatch, mode="driver", dpi=600, paper=(8.5, 11.0))
    printed = []
    monkeypatch.setattr(zebra, "print_driver",
                        lambda job, printer, ox, oy, rot: printed.append(job.dpi) or job.total_labels)
    ready_job(a, count="1", per="1")
    assert a.job.dpi == 300
    a.after(10, a.print_labels)
    dlg = wait_dialog(a)
    texts = [w.cget("text") for w in dlg.body.winfo_children() for w in w.winfo_children()
             if isinstance(w, appmod.ttk.Label)]
    assert any("not 4 x 6 in" in t for t in texts)
    assert any("rebuilt at 600 dpi" in t for t in texts)
    dlg.print_btn.invoke()
    pump(a, 0.2)
    wait_idle(a)
    assert printed == [600] and a.job.dpi == 600


def test_alignment_test_prints_through_confirm(a, monkeypatch):
    sent = fake_printer(a, monkeypatch)
    a._apply_type("cf")
    pump(a)
    a.after(10, lambda: a.print_labels(alignment=True))
    dlg = wait_dialog(a)
    assert sent == []
    dlg.print_btn.invoke()
    pump(a, 0.2)
    wait_idle(a)
    (img, copies), = zebra.decode_zpl(sent[0][1].decode("ascii"))
    assert copies == 1 and img[9:15, 600].any()  # frame line 1 mm (about 12 dots) inside the top edge


def test_save_pdf_runs_off_the_tk_thread(a, monkeypatch, tmp_path):
    ready_job(a, count="10", per="6")  # the largest job since DECISIONS 18
    path = str(tmp_path / "labels.pdf")
    monkeypatch.setattr(appmod.filedialog, "asksaveasfilename", lambda **kw: path)
    a.save_pdf()
    assert a.busy  # export runs on the worker, the window keeps answering
    wait_idle(a)
    assert os.path.isfile(path) and a.saved_path == path
    import pymupdf as fitz
    assert fitz.open(path).page_count == 60


def test_printer_setup_saves_and_validates_offsets(a, monkeypatch):
    monkeypatch.setattr(zebra, "list_printers", lambda: [FAKE_ZEBRA, "Microsoft Print to PDF"])
    monkeypatch.setattr(zebra, "device_info", lambda name: zebra.DeviceInfo(203, 203, (4.0, 6.0), (0, 0)))
    a.settings.set("printer_name", FAKE_ZEBRA)
    a.settings.set("print_mode", "")
    d = appmod.PrinterSetupDialog(a)
    pump(a, 0.4)
    ok = d._ok_offset
    assert ok("") and ok("-") and ok("-100") and ok("100") and ok("7")
    assert not ok("101") and not ok("-101") and not ok("1.5") and not ok("²") and not ok("--1")
    assert d.mode.get() == "zpl"
    assert d.driver_line.kind == "error" and "203 dpi" in d.driver_line.cget("text")  # driver != 300
    d.ox.set("12")
    d.oy.set("-8")
    pump(a, 0.1)
    assert d.mm_labels[0][0].cget("text").startswith("+1.02 mm")
    d.printer.set("Microsoft Print to PDF")
    d._printer_changed(auto_mode=True)
    assert d.mode.get() == "driver"  # non-Zebra printers fall back to the driver
    d.save()
    pump(a, 0.1)
    s = a.settings
    assert (s["printer_name"], s["print_mode"], s["offset_x"], s["offset_y"]) == ("Microsoft Print to PDF", "driver", 12, -8)


def test_cf_serial_box_takes_only_the_digits(a):
    a._apply_type("cf")
    pump(a)
    assert a.serial_prefix_lbl.winfo_manager() == "pack" and a.serial_prefix_lbl.cget("text") == "FR-"
    assert a.serial_suffix_lbl.winfo_manager() == "pack" and a.serial_suffix_lbl.cget("text") == "-1600"
    assert a.serial_var.get() == "e.g. 5001"  # placeholder
    a._placeholder_clear()
    a.serial_var.set("5001")
    a.count_var.set("2")
    a.set_batch("A4-07-01")
    a.set_roll_ids(["Engineering", "R-2"])
    pump(a)
    assert a.serial_msg.cget("text") == "FR-5001-1600 to FR-5002-1600"
    assert str(a.generate_btn.cget("state")) == "normal"
    a.serial_var.set("5001-1700")
    pump(a)
    assert a.serial_msg.kind == "error" and "always end in -1600" in a.serial_msg.cget("text")
    a._apply_type("ink")
    pump(a)
    assert not a.serial_prefix_lbl.winfo_manager() and not a.serial_suffix_lbl.winfo_manager()


def test_template_buttons(a, monkeypatch):
    assert a.template_var.get() == "color"
    assert str(a.artwork_toggle.cget("state")) != "disabled"
    ready_job(a, count="1", per="1")
    a.template_btns["mono"].invoke()
    pump(a)
    assert a.settings["template"] == "mono" and a.job is None  # labels made stale
    assert "Plain white labels" in a.template_hint.cget("text")
    assert str(a.artwork_toggle.cget("state")) == "disabled" and not a.artwork_var.get()
    assert "monochrome" in a.preview_caption.cget("text")
    # DECISIONS 14: no SHOW PRINT LAYER ONLY for monochrome; the preview is always the print layer
    assert not a.layer_toggle.winfo_manager()
    calls = []
    real = appmod.lg.print_bitmap
    monkeypatch.setattr(appmod.lg, "print_bitmap", lambda page, dpi=300: calls.append(dpi) or real(page, dpi))
    a._preview_cache.clear()
    a._redraw_preview()
    assert calls, "monochrome preview must come from print_bitmap"
    assert "print layer" not in a.preview_detail.cget("text")
    a.generate()
    wait_job(a)
    assert a.job.template == "mono" and str(a.artwork_toggle.cget("state")) == "disabled"
    sent = fake_printer(a, monkeypatch)
    a.after(10, a.print_labels)
    dlg = wait_dialog(a)
    texts = [w.cget("text") for f in dlg.body.winfo_children() for w in f.winfo_children()
             if w.winfo_class() == "TLabel"]
    assert any(t.startswith("Monochrome: plain white labels") for t in texts)
    dlg.cancel()
    pump(a, 0.2)
    assert sent == []
    a.template_btns["color"].invoke()
    pump(a)
    assert a.settings["template"] == "color" and str(a.artwork_toggle.cget("state")) != "disabled"
    assert a.layer_toggle.winfo_manager() == "pack"  # back for the colour template


# ---------------------------------------------------------------- CBAM 2 Ink (DECISIONS 19)
def test_ink_buttons_cbam25_and_cbam2(a):
    a._apply_type("ink")
    pump(a)
    assert a.variant_group.winfo_manager() == "pack"
    assert a.model_var.get() == "cbam25" and not a.variant_rows[1].winfo_manager()  # no INTERNAL/EXTERNAL
    assert a.serial_caption.cget("text") == "STARTING S/N"
    a.variant_btns["cbam2"].invoke()
    pump(a)
    assert a.type_key == "ink2_int" and a.type_var.get() == "Ink"  # the list still says Ink
    assert a.variant_rows[1].winfo_manager() == "pack" and a.side_var.get() == "int"
    assert a.serial_caption.cget("text") == "STARTING BAG ID"
    assert a.count_caption.cget("text") == "NUMBER OF INK BAGS"
    assert not a.per_spin.winfo_manager() and not a.per_caption.winfo_manager()  # one label per bag
    assert a.serial_prefix_lbl.winfo_manager() == "pack" and a.serial_prefix_lbl.cget("text") == "BC"
    assert not a.serial_suffix_lbl.winfo_manager()
    assert a.serial_var.get() == "e.g. 001"
    a._placeholder_clear()
    a.serial_var.set("7")
    a.count_var.set("3")
    pump(a)
    assert a.serial_msg.cget("text") == "BC007 to BC009"
    assert a.summary.cget("text") == "3 ink bags = 3 labels"
    assert str(a.generate_btn.cget("state")) == "normal"
    a.generate()
    wait_job(a)
    assert [i.serial for i in a.job.items] == ["BC007", "BC008", "BC009"]
    assert a.job.template == "mono" and all(i.copies == 1 for i in a.job.items)
    assert "Bag ID 1 of 3" in a.preview_detail.cget("text")

    a.variant_btns["ext"].invoke()
    pump(a)
    assert a.type_key == "ink2_ext"
    assert a.serial_caption.cget("text") == "STARTING INK MIX ID"
    assert a.per_caption.cget("text") == "LABELS PER INK MIX ID" and a.per_spin.winfo_manager() == "grid"
    assert a.serial_prefix_lbl.cget("text") == "IS-"
    a._placeholder_clear()
    a.serial_var.set("12")
    a.count_var.set("2")
    a.per_var.set("3")
    pump(a)
    assert a.serial_msg.cget("text") == "IS-0012 to IS-0013"
    assert a.summary.cget("text") == "2 Ink Mix IDs x 3 labels = 6 labels"

    a.variant_btns["cbam25"].invoke()
    pump(a)
    assert a.type_key == "ink" and not a.variant_rows[1].winfo_manager()
    assert a.per_spin.winfo_manager() == "grid" and not a.serial_prefix_lbl.winfo_manager()
    a._apply_type("cf")
    pump(a)
    assert not a.variant_group.winfo_manager()  # Carbon Fiber has one label only
    # Ink in the list goes back to the Ink label last used, with its own remembered entries
    a.type_var.set("Ink")
    a._apply_type(a._type_key_from_name())
    pump(a)
    assert a.type_key == "ink"
    a.variant_btns["cbam2"].invoke()
    pump(a)
    assert a.type_key == "ink2_ext" and (a.serial_text(), a.count_var.get(), a.per_var.get()) == ("12", "2", "3")
    a._apply_type("cf")
    a.type_var.set("Ink")
    a._apply_type(a._type_key_from_name())
    assert a.type_key == "ink2_ext"


def test_peek_buttons_cbam25_and_cbam2(a):
    # DECISIONS 21: the same buttons under PEEK; Jug IDs J-PE-SV-001.. and S/Ns PM-0001..
    a.type_var.set("PEEK")
    a._apply_type(a._type_key_from_name())
    pump(a)
    assert a.type_key == "peek" and a.variant_group.winfo_manager() == "pack"
    assert a.model_var.get() == "cbam25" and not a.variant_rows[1].winfo_manager()
    a.variant_btns["cbam2"].invoke()
    pump(a)
    assert a.type_key == "peek2_int" and a.type_var.get() == "PEEK"
    assert a.serial_caption.cget("text") == "STARTING JUG ID"
    assert a.count_caption.cget("text") == "NUMBER OF JUGS"
    assert not a.per_spin.winfo_manager()  # one label per jug
    assert a.serial_prefix_lbl.cget("text") == "J-PE-SV-" and a.serial_var.get() == "e.g. 001"
    assert a.template_var.get() == "mono" and a.template_btns["color"].instate(["disabled"])
    a._placeholder_clear()
    a.serial_var.set("7")
    a.count_var.set("3")
    pump(a)
    assert a.serial_msg.cget("text") == "J-PE-SV-007 to J-PE-SV-009"
    assert a.summary.cget("text") == "3 jugs = 3 labels"
    a.generate()
    wait_job(a)
    assert [i.serial for i in a.job.items] == ["J-PE-SV-007", "J-PE-SV-008", "J-PE-SV-009"]
    assert "Jug ID 1 of 3" in a.preview_detail.cget("text")
    a.variant_btns["ext"].invoke()
    pump(a)
    assert a.type_key == "peek2_ext" and a.serial_caption.cget("text") == "STARTING S/N"
    assert a.per_caption.cget("text") == "LABELS PER S/N" and a.per_spin.winfo_manager() == "grid"
    assert a.serial_prefix_lbl.cget("text") == "PM-" and a.serial_var.get() == "e.g. 0001"
    a._placeholder_clear()
    a.serial_var.set("12")
    a.count_var.set("2")
    a.per_var.set("3")
    pump(a)
    assert a.serial_msg.cget("text") == "PM-0012 to PM-0013"
    assert a.summary.cget("text") == "2 S/Ns x 3 labels = 6 labels"
    # Ink keeps its own choice; PEEK in the list goes back to the PEEK label last used
    a.type_var.set("Ink")
    a._apply_type(a._type_key_from_name())
    pump(a)
    assert a.type_key == "ink" and a.template_var.get() == "color"
    a.type_var.set("PEEK")
    a._apply_type(a._type_key_from_name())
    pump(a)
    assert a.type_key == "peek2_ext" and (a.serial_text(), a.per_var.get()) == ("12", "3")
    a.variant_btns["cbam25"].invoke()
    pump(a)
    assert a.type_key == "peek" and a.serial_prefix_lbl.winfo_manager() == ""


def test_cbam2_is_monochrome_only(a):
    assert a.template_var.get() == "color"
    a._apply_type("ink2_int")
    pump(a)
    assert a.template_var.get() == "mono" and a.template_btns["color"].instate(["disabled"])
    assert "monochrome only" in a.template_hint.cget("text")
    assert a.settings["template"] == "color"  # the saved choice is kept for the other labels
    a.template_btns["mono"].invoke()
    pump(a)
    assert a.settings["template"] == "color"
    a._set_busy(True)
    a._set_busy(False)
    assert a.template_btns["color"].instate(["disabled"])
    a._apply_type("peek")
    pump(a)
    assert a.template_var.get() == "color" and not a.template_btns["color"].instate(["disabled"])


def test_cbam2_remembered_across_restart(a):
    a._apply_type("ink2_ext")
    a._placeholder_clear()
    a.serial_var.set("0001")
    pump(a, 0.1)
    a.destroy()
    b = appmod.App()
    try:
        pump(b, 0.4)
        assert b.type_key == "ink2_ext" and b.serial_text() == "0001" and b.type_var.get() == "Ink"
        assert b.model_var.get() == "cbam2" and b.side_var.get() == "ext"
        assert b.template_var.get() == "mono"
    finally:
        b.destroy()
    clean = appmod.Settings._clean_fields({"ink2_int": {"start": "001", "count": "5"}})
    assert clean == {"ink2_int": {"start": "001", "count": "5"}}


# ---------------------------------------------------------------- field memory (DECISIONS 12)
def test_new_count_limits():
    # Adam, 2 Dec 2026: at most 10 S/Ns and 6 labels per S/N (DECISIONS 18)
    assert appmod.cfg.MAX_SERIALS == 10 and appmod.cfg.MAX_LABELS_PER_SERIAL == 6
    assert appmod.App._ok_int("10", 10) and not appmod.App._ok_int("11", 10)
    # remembered counts above the new limits (saved before the change) are dropped: they start at 1
    clean = appmod.Settings._clean_fields({"ink": {"start": "IS-1", "count": "50", "per": "8"},
                                           "peek": {"count": "10", "per": "6"}})
    assert clean["ink"] == {"start": "IS-1"} and clean["peek"] == {"count": "10", "per": "6"}


def test_old_settings_single_roll_id_loads():
    # settings.json from before DECISIONS 16 had one "roll" string; it becomes the first Roll ID row
    clean = appmod.Settings._clean_fields({"cf": {"start": "5001", "batch": "A4-07-01", "roll": "Engineering"}})
    assert clean["cf"]["rolls"] == ["Engineering"] and "roll" not in clean["cf"]
    bad = appmod.Settings._clean_fields({"cf": {"rolls": ["ok", 5, "x" * 41], "batch": 7}})
    assert bad["cf"] == {"rolls": ["ok"]}


def test_first_run_fields_blank(a):
    assert a.settings["fields"] == {}
    for key in ("ink", "peek", "cf"):
        a._apply_type(key)
        pump(a, 0.05)
        assert a.serial_text() == "" and a._placeholder_on
        assert a.count_var.get() == "1" and a.per_var.get() == "1"
    assert a.batch_text() == "" and a.roll_ids() == [""]
    assert a.roll_msg.kind != "error" and a.batch_msg.kind != "error"  # blank is not shouted at
    assert a.date == dt.date.today()


def test_fields_remembered_per_type_and_across_restart(a, monkeypatch):
    a._apply_type("ink")
    a._placeholder_clear()
    a.serial_var.set("IS-4095")
    a.count_var.set("3")
    a.per_var.set("2")
    a._set_date(dt.date(2026, 1, 1))
    a._apply_type("cf")
    assert a.serial_text() == "" and a.count_var.get() == "1"  # each type has its own entries
    a._placeholder_clear()
    a.serial_var.set("5001")
    a.count_var.set("4")
    a.per_var.set("5")
    a.set_batch("A4-07-01")
    a.set_roll_ids(["Engineering", "R-2", "R-3", "R-4"])
    a._apply_type("ink")
    assert (a.serial_text(), a.count_var.get(), a.per_var.get()) == ("IS-4095", "3", "2")
    a._apply_type("cf")
    a.destroy()  # closing saves
    with open(a.settings.path, encoding="utf-8") as fh:
        saved = json.load(fh)
    assert saved["fields"]["cf"] == {"start": "5001", "count": "4", "per": "5", "batch": "A4-07-01",
                                     "rolls": ["Engineering", "R-2", "R-3", "R-4"]}
    assert "date" not in json.dumps(saved["fields"])
    b = appmod.App()  # same settings folder: a restart
    try:
        pump(b, 0.4)
        assert b.type_key == "cf"
        assert (b.serial_text(), b.count_var.get(), b.per_var.get(), b.batch_text(), b.roll_ids()) == \
            ("5001", "4", "5", "A4-07-01", ["Engineering", "R-2", "R-3", "R-4"])
        assert b.date == dt.date.today()  # never remembered
        assert b.serial_msg.cget("text") == "FR-5001-1600 to FR-5004-1600"
        assert str(b.generate_btn.cget("state")) == "normal"
        b._apply_type("ink")
        assert (b.serial_text(), b.count_var.get(), b.per_var.get()) == ("IS-4095", "3", "2")
        b._apply_type("peek")
        assert b.serial_text() == "" and b.count_var.get() == "1"
    finally:
        b.destroy()


def test_bad_remembered_fields_are_dropped(monkeypatch, tmp_path):
    monkeypatch.setenv("LABELMAKER_SETTINGS_DIR", str(tmp_path))
    (tmp_path / "settings.json").write_text(json.dumps({"label_type": "ink", "fields": {
        "ink": {"start": "IS-4095", "count": "²", "per": 7, "date": "1/1/2020"},
        "nope": {"start": "x"}, "cf": "junk"}}), encoding="utf-8")
    w = appmod.App()
    try:
        pump(w, 0.3)
        assert w.settings["fields"] == {"ink": {"start": "IS-4095"}}
        assert (w.serial_text(), w.count_var.get(), w.per_var.get()) == ("IS-4095", "1", "1")
    finally:
        w.destroy()
