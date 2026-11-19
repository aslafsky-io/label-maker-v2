"""ttk theme for the IO Label Maker: every style the app uses, in dark and light.

Written per TK_INTERFACE_RULES section 5 (the reference dark_theme.py was not supplied):
- one theme, defined once, under "clam" (the native Windows theme ignores button colours);
- every colour, font and size comes from branding.py (no hex here);
- every state spelled out in style.map (active, pressed, disabled, focus, readonly, selected),
  with clam's bordercolor, lightcolor and darkcolor mapped together;
- paddings written at UI scale 1.0 and passed through branding.px() when applied.

apply(root, mode) can be called again to switch appearance; widgets that ttk cannot style
(Canvas, Toplevel, tkcalendar) read the same roles through roles(mode).
"""
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

import branding as b

_current = {"mode": "dark"}


def roles(mode=None):
    return b.ROLES[mode or _current["mode"]]


def current_mode():
    return _current["mode"]


def _p(*vals):
    return tuple(b.px(v) for v in vals)


def configure_named_fonts(root):
    """Field values in ttk Entry/Combobox/Spinbox draw in TkTextFont whatever the style says
    (TK_INTERFACE_RULES 3), so point the named fonts at Montserrat."""
    fam, size = b.FONT_BODY[0], b.FONT_BODY[1]
    for name in ("TkTextFont", "TkDefaultFont", "TkMenuFont", "TkFixedFont"):
        try:
            tkfont.nametofont(name, root=root).configure(family=fam, size=size, weight="normal")
        except tk.TclError:
            pass


def apply(root, mode):
    """Define every ttk style for mode ("dark" or "light")."""
    _current["mode"] = mode
    r = roles(mode)
    s = ttk.Style(root)
    s.theme_use("clam")
    configure_named_fonts(root)
    root.configure(bg=r["window"])

    # ---- base
    s.configure(".", background=r["window"], foreground=r["text"], font=b.FONT_BODY,
                bordercolor=r["border"], lightcolor=r["window"], darkcolor=r["window"],
                troughcolor=r["field"], focuscolor=r["focus"], selectbackground=r["select"],
                selectforeground=r["select_text"], insertcolor=r["text"], fieldbackground=r["field"])
    s.map(".", foreground=[("disabled", r["disabled"])])

    # ---- frames
    s.configure("TFrame", background=r["window"])
    s.configure("Header.TFrame", background=r["window"])
    s.configure("Panel.TFrame", background=r["panel"])
    s.configure("Rule.TFrame", background=r["rule"])
    s.configure("HeaderRule.TFrame", background=r["border"])
    s.configure("WarnStrip.TFrame", background=r["panel"])
    s.configure("WarnAccent.TFrame", background=r["warn_accent"])

    # ---- labels
    s.configure("TLabel", background=r["window"], foreground=r["text"], font=b.FONT_BODY)
    s.configure("Company.TLabel", background=r["window"], foreground=r["text"], font=b.FONT_COMPANY)
    s.configure("AppName.TLabel", background=r["window"], foreground=r["muted"], font=b.FONT_APP_NAME)
    s.configure("Field.TLabel", background=r["window"], foreground=r["muted"], font=b.FONT_LABEL)
    s.configure("Hint.TLabel", background=r["window"], foreground=r["muted"], font=b.FONT_BODY_MEDIUM)
    s.configure("FieldError.TLabel", background=r["error"], foreground=r["error_text"],
                font=b.FONT_STATUS, padding=_p(8, 3))
    s.configure("Affix.TLabel", background=r["window"], foreground=r["text"], font=b.FONT_BODY)
    s.configure("Summary.TLabel", background=r["window"], foreground=r["text"], font=b.FONT_BODY)
    s.configure("Status.TLabel", background=r["window"], foreground=r["muted"], font=b.FONT_STATUS)
    s.configure("Warn.TLabel", background=r["panel"], foreground=r["text"], font=b.FONT_STATUS,
                padding=_p(10, 6))
    s.configure("PanelTitle.TLabel", background=r["panel"], foreground=r["text"], font=b.FONT_PANEL_TITLE)
    s.configure("Preview.TLabel", background=r["panel"], foreground=r["muted"], font=b.FONT_SMALL)
    s.configure("PreviewValue.TLabel", background=r["panel"], foreground=r["text"], font=b.FONT_BODY)
    s.configure("DialogTitle.TLabel", background=r["window"], foreground=r["text"], font=b.FONT_PANEL_TITLE)

    # ---- fields (Entry, Combobox, Spinbox): field fill, border hairline, focus ring
    field_map = dict(
        bordercolor=[("disabled", r["rule"]), ("focus", r["focus"]), ("hover", r["focus"])],
        lightcolor=[("focus", r["focus"]), ("!focus", r["field"])],
        darkcolor=[("focus", r["focus"]), ("!focus", r["field"])],
        fieldbackground=[("disabled", r["window"]), ("readonly", r["field"])],
        foreground=[("disabled", r["disabled"])],
        selectbackground=[("!focus", r["field"]), ("focus", r["select"])],
        selectforeground=[("!focus", r["text"]), ("focus", r["select_text"])],
    )
    for name in ("TEntry", "TCombobox", "TSpinbox"):
        s.configure(name, fieldbackground=r["field"], foreground=r["text"], background=r["window"],
                    bordercolor=r["border"], lightcolor=r["field"], darkcolor=r["field"],
                    insertcolor=r["text"], arrowcolor=r["muted"], padding=_p(6, 4), font=b.FONT_BODY,
                    arrowsize=b.px(12))
        s.map(name, **field_map, arrowcolor=[("disabled", r["disabled"]), ("hover", r["focus"]),
                                             ("focus", r["focus"])],
              background=[("hover", r["window"]), ("pressed", r["window"]), ("active", r["window"])])
    # Combobox: clam draws the arrow as a separate bevelled button whose light/dark colours follow
    # the focus map, so a focused combobox showed a thick focus-coloured bar. Use a plain arrow
    # (from the "default" theme) INSIDE the field instead: same fill as the field, an arrow in the
    # text colour, no separator, and the focus ring goes round the whole control (DECISIONS 8.1).
    try:
        s.element_create("Plain.Combobox.downarrow", "from", "default", "Combobox.downarrow")
    except tk.TclError:
        pass  # already created in this interpreter (apply() runs again on an appearance change)
    # The frame is clam's "Entry.field", not "Combobox.field": clam's combobox field leaves out its
    # right border (the stock arrow button normally supplies it), so with the arrow inside the field
    # the right edge was missing whenever the combobox was not focused (DECISIONS 15).
    s.layout("TCombobox", [("Entry.field", {"sticky": "nswe", "children": [
        ("Combobox.padding", {"expand": "1", "sticky": "nswe", "children": [
            ("Plain.Combobox.downarrow", {"side": "right", "sticky": ""}),
            ("Combobox.textarea", {"sticky": "nswe"})]})]})])
    s.configure("TCombobox", background=r["field"], arrowcolor=r["text"], relief="flat", borderwidth=0)
    s.map("TCombobox", **field_map,
          background=[("disabled", r["window"]), ("!disabled", r["field"])],
          arrowcolor=[("disabled", r["disabled"]), ("!disabled", r["text"])])

    # Placeholder text in an empty S/N entry: muted until the user types.
    s.configure("Placeholder.TEntry", foreground=r["muted"])
    s.map("Placeholder.TEntry", **field_map)
    # The date field is read-only but must look like a field that opens something.
    s.configure("DateField.TEntry", fieldbackground=r["field"], foreground=r["text"])
    s.map("DateField.TEntry", **field_map)

    # Combobox drop-down list is a plain Listbox: styled only through the option database.
    root.option_add("*TCombobox*Listbox.background", r["field"])
    root.option_add("*TCombobox*Listbox.foreground", r["text"])
    root.option_add("*TCombobox*Listbox.selectBackground", r["select"])
    root.option_add("*TCombobox*Listbox.selectForeground", r["select_text"])
    root.option_add("*TCombobox*Listbox.font", b.FONT_BODY)
    root.option_add("*TCombobox*Listbox.borderWidth", 0)
    root.option_add("*TCombobox*Listbox.highlightThickness", 0)

    # ---- buttons
    s.configure("TButton", font=b.FONT_BUTTON, padding=_p(14, 8), focusthickness=b.px(1),
                focuscolor=r["focus"], anchor="center")
    s.configure("Main.TButton", background=r["cta"], foreground=r["cta_text"], bordercolor=r["cta"],
                lightcolor=r["cta"], darkcolor=r["cta"], focuscolor=r["cta_text"])
    s.map("Main.TButton",
          background=[("disabled", r["cta_disabled"]), ("pressed", r["cta_hover"]), ("active", r["cta_hover"])],
          foreground=[("disabled", r["cta_disabled_text"])],
          bordercolor=[("disabled", r["cta_disabled"]), ("focus", r["cta_text"]), ("pressed", r["cta_hover"]),
                       ("active", r["cta_hover"])],
          lightcolor=[("disabled", r["cta_disabled"]), ("pressed", r["cta_hover"]), ("active", r["cta_hover"])],
          darkcolor=[("disabled", r["cta_disabled"]), ("pressed", r["cta_hover"]), ("active", r["cta_hover"])])
    s.configure("Secondary.TButton", background=r["window"], foreground=r["muted"], bordercolor=r["border"],
                lightcolor=r["window"], darkcolor=r["window"])
    s.map("Secondary.TButton",
          background=[("disabled", r["window"]), ("pressed", r["window"]), ("active", r["window"])],
          foreground=[("disabled", r["disabled"]), ("pressed", r["focus"]), ("active", r["focus"]),
                      ("focus", r["text"])],
          bordercolor=[("disabled", r["rule"]), ("pressed", r["focus"]), ("active", r["focus"]),
                       ("focus", r["focus"])],
          lightcolor=[("pressed", r["window"]), ("active", r["window"])],
          darkcolor=[("pressed", r["window"]), ("active", r["window"])])
    # Same secondary button on the preview panel (Save PDF, Open PDF, Print, Printer setup).
    # Inline.Secondary.TButton: a secondary button that sits beside a field and matches its height
    # (PICK DATE); low vertical padding, then stretched to the field's height by the layout.
    s.configure("Inline.Secondary.TButton", padding=_p(10, 1))
    s.configure("PanelSecondary.TButton", background=r["panel"], foreground=r["muted"], bordercolor=r["border"],
                lightcolor=r["panel"], darkcolor=r["panel"])
    s.map("PanelSecondary.TButton",
          background=[("disabled", r["panel"]), ("pressed", r["panel"]), ("active", r["panel"])],
          foreground=[("disabled", r["disabled"]), ("pressed", r["focus"]), ("active", r["focus"]),
                      ("focus", r["text"])],
          bordercolor=[("disabled", r["rule"]), ("pressed", r["focus"]), ("active", r["focus"]),
                       ("focus", r["focus"])],
          lightcolor=[("pressed", r["panel"]), ("active", r["panel"])],
          darkcolor=[("pressed", r["panel"]), ("active", r["panel"])])
    s.configure("Quiet.TButton", background=r["window"], foreground=r["muted"], bordercolor=r["window"],
                lightcolor=r["window"], darkcolor=r["window"], padding=_p(8, 4), font=b.FONT_LABEL)
    s.map("Quiet.TButton",
          background=[("pressed", r["window"]), ("active", r["window"]), ("disabled", r["window"])],
          foreground=[("disabled", r["disabled"]), ("pressed", r["focus"]), ("active", r["focus"]),
                      ("focus", r["text"])],
          bordercolor=[("focus", r["focus"]), ("!focus", r["window"])],
          lightcolor=[("!focus", r["window"])], darkcolor=[("!focus", r["window"])])
    # Same quiet button on the panel (preview navigation).
    s.configure("PanelQuiet.TButton", background=r["panel"], foreground=r["muted"], bordercolor=r["panel"],
                lightcolor=r["panel"], darkcolor=r["panel"], padding=_p(8, 4), font=b.FONT_LABEL)
    s.map("PanelQuiet.TButton",
          background=[("pressed", r["panel"]), ("active", r["panel"]), ("disabled", r["panel"])],
          foreground=[("disabled", r["disabled"]), ("pressed", r["focus"]), ("active", r["focus"]),
                      ("focus", r["text"])],
          bordercolor=[("focus", r["focus"]), ("!focus", r["panel"])],
          lightcolor=[("!focus", r["panel"])], darkcolor=[("!focus", r["panel"])])

    # ---- toggle (Checkbutton as a Toolbutton): on = Teal Quiet fill in a Teal frame
    # Segment.Toolbutton: the two PRINT TEMPLATE radio buttons (DECISIONS 11.4), same look as a toggle.
    for name, bg in (("Toggle.Toolbutton", r["window"]), ("PanelToggle.Toolbutton", r["panel"]),
                     ("Segment.Toolbutton", r["window"])):
        # A toggle does something at rest, so it wears a box at rest (TK rules 6): solid relief always.
        s.configure(name, background=bg, foreground=r["muted"], bordercolor=r["border"], lightcolor=bg,
                    darkcolor=bg, padding=_p(12, 6), font=b.FONT_LABEL, focuscolor=r["focus"],
                    focusthickness=b.px(1), relief="solid", borderwidth=1)
        s.map(name,
              relief=[("selected", "solid"), ("pressed", "solid"), ("active", "solid"), ("!selected", "solid")],
              background=[("selected", r["toggle_on"]), ("active", bg)],
              foreground=[("disabled", r["disabled"]), ("selected", r["toggle_on_text"]), ("active", r["focus"])],
              bordercolor=[("focus", r["focus"]), ("selected", r["toggle_on_border"]), ("active", r["focus"])],
              lightcolor=[("selected", r["toggle_on"]), ("!selected", bg)],
              darkcolor=[("selected", r["toggle_on"]), ("!selected", bg)])

    # ---- radio buttons (printer setup)
    s.configure("TRadiobutton", background=r["window"], foreground=r["text"], font=b.FONT_BODY,
                indicatorbackground=r["field"], indicatorforeground=r["text"], indicatormargin=_p(0, 0, 8, 0),
                focuscolor=r["focus"], upperbordercolor=r["border"], lowerbordercolor=r["border"],
                indicatorsize=b.px(13))
    s.map("TRadiobutton",
          background=[("active", r["window"])],
          foreground=[("disabled", r["disabled"]), ("active", r["text"])],
          indicatorbackground=[("selected", r["select"]), ("active", r["field"])],
          indicatorforeground=[("selected", r["select_text"])],
          upperbordercolor=[("focus", r["focus"]), ("active", r["focus"])],
          lowerbordercolor=[("focus", r["focus"]), ("active", r["focus"])])

    # ---- scrollbar: arrowless, border-grey thumb on the window trough, Teal under the pointer (TK rules 5)
    s.layout("Arrowless.Vertical.TScrollbar", [
        ("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
    s.configure("Arrowless.Vertical.TScrollbar", troughcolor=r["window"], background=r["border"],
                bordercolor=r["window"], lightcolor=r["border"], darkcolor=r["border"], arrowsize=b.px(10),
                width=b.px(10), gripcount=0)
    s.map("Arrowless.Vertical.TScrollbar",
          background=[("pressed", r["progress"]), ("active", r["progress"])],
          lightcolor=[("pressed", r["progress"]), ("active", r["progress"])],
          darkcolor=[("pressed", r["progress"]), ("active", r["progress"])])

    # ---- busy bar
    s.configure("Busy.Horizontal.TProgressbar", background=r["progress"], troughcolor=r["field"],
                bordercolor=r["window"], lightcolor=r["progress"], darkcolor=r["progress"],
                thickness=b.px(6))
    return s


def calendar_options(mode=None):
    """Colours and font for tkcalendar.Calendar, from the same roles."""
    r = roles(mode)
    return dict(
        font=b.FONT_CALENDAR, headersfont=b.FONT_LABEL,
        background=r["panel"], foreground=r["text"], bordercolor=r["border"],
        headersbackground=r["panel"], headersforeground=r["muted"],
        normalbackground=r["field"], normalforeground=r["text"],
        weekendbackground=r["field"], weekendforeground=r["text"],
        othermonthbackground=r["field"], othermonthforeground=r["calendar_other_month"],
        othermonthwebackground=r["field"], othermonthweforeground=r["calendar_other_month"],
        selectbackground=r["select"], selectforeground=r["select_text"],
        disabledbackground=r["window"], disabledforeground=r["disabled"],
        tooltipbackground=r["panel"], tooltipforeground=r["text"],
    )
