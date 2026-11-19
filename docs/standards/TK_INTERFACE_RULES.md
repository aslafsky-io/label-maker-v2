# Rules for a Tk interface in the CBAM Print Check style

How to build a new Tkinter window, panel or dialog so it is indistinguishable
from CBAM Print Check (`slicing/slicing/live_outfeed/`). Every rule below is
something the checker already does, with the file that does it, so a new app
copies code and conventions rather than re-deriving them. Written 2026-11-03
from the code on `main` (98fde71) and the identity review in
`IDENTITY_2026_UPDATE_PLAN.md`.

The short version: **take every colour, font and size from `branding.py`,
every ttk style from `dark_theme.apply`, scale every pixel through `px()`,
keep the keyboard where it rests, and let one policy decide what is good,
warn or bad.**

## 1. Start the process the way the checker does

1. `multiprocessing.freeze_support()` is the first line of the entry
   (`slicing/bin/live_outfeed.pyw`). cv2 and numpy import multiprocessing;
   without it a frozen build re-opens its own window per child process.
2. `hidpi.declare_awareness()` next, before any Tk window. It passes
   `ctypes.c_void_p(-4)` (Per-Monitor-v2) with argtypes set and checks the
   result. A plain `-4` fails silently on 64-bit Python and the window is
   bitmap-stretched on every scaled display.
3. Set the app's own AppUserModelID before the first window, so the taskbar
   groups the window with its installed shortcut (`live_outfeed.pyw`,
   `cbam_slicer_app.py`).
4. `branding.load_bundled_fonts()` before the first window. Tk resolves font
   families as widgets are built, and a printer PC has no reason to have
   Montserrat installed. The slicer forgets this step; a new app must not.
5. Build the window **withdrawn** (`self.withdraw()` first thing in
   `__init__`), do every slow thing (preload, share probes) before it exists
   or on workers, and show it once with `present()` when it can draw and
   answer. A window mapped while its thread is busy is drawn by Windows 11 as
   a see-through ghost, and that is what the operator sees first
   (`app.py:323-340`, README #45).
6. `hidpi.apply_ui_scale(root)` once the root exists and before any widget:
   it sets `branding.set_ui_scale(dpi/96)` and `tk scaling` from one factor,
   clamped 1.0..4.0. `CBAM_UI_SCALE=<float>` overrides it for captures.
7. Then `dark_theme.apply(root)`, then widgets. Title, icon
   (`branding.CHECKER_ICON` or the app's own `.ico`), `minsize`, and
   `configure(bg=branding.DARK_BG)` come before any child.

## 2. Colour: the palette and what each hue means

All from `branding.py`. Never type a hex in app code; a shade that is needed
and missing becomes a token there first.

| Token | Hex | Role on screen |
|---|---|---|
| `IO_BLACK` / `DARK_BG` | `#141413` | the window, the header, recessed fields |
| `CF_BLACK` / `DARK_SURFACE` / `DARK_FIELD` | `#343333` | cards, chips, toggles at rest, the update bar, "nothing to judge" |
| `CF_GREY` / `DARK_BORDER` | `#545759` | every hairline, scrollbar thumb, disabled text on a quiet button |
| `OFF_WHITE` / `DARK_TEXT` | `#f7f6f4` | primary text |
| `LIGHT_GREY` / `DARK_TEXT_MUTED` | `#c1bfbb` | labels, helper text, quiet buttons at rest |
| `IO_YELLOW` / `DARK_ACCENT` | `#ffc843` | the one call to action; hover and focus on every control; "needs a look" |
| `IO_YELLOW_HOVER` | `#e6b43c` | the CTA while pressed or hovered |
| `TEAL` | `#61b4b7` | fine, complete, selected; the progress bar; a selected toggle's frame |
| `TEAL_QUIET` | `#486d6e` | the recessive "good": a toggle that is on, a fine cartridge tile, the selected side of a switch. Off-White text on it |
| `MAGENTA` | `#9e3867` | wrong, blocked, cancel, pause. White text on it |
| `MAGENTA_QUIET` | `#64354a` | the recessive "bad", Magenta mixed 45 % into CF-Black like Teal Quiet: a past or blocked fault beside the live one. Off-White text on it (9.0:1). Added 2026-11-03; no caller yet |
| `WHITE` | `#ffffff` | text on Magenta only |

The surface ladder is three steps and only three: IO Black app, CF-Black card
or chip one step up, IO Black field recessed back into it. A new panel sits on
one of those; it does not invent a fourth grey.

**The four meanings are the status system** (`branding.KIND_COLOURS`, keyed
`info / good / warn / bad`):

| kind | fill | text | reads as |
|---|---|---|---|
| `info` | CF-Black | Off-White | nothing to judge; a fact |
| `good` | Teal | IO Black | fine, complete |
| `warn` | IO Yellow | IO Black | needs a look, a call to action |
| `bad` | Magenta | White | wrong; the printer should stop |

Rules that follow from it:

- **One meaning per hue.** Teal is never "information", Yellow is never
  decoration, Magenta is never a brand flourish. A chart or a chip that
  borrows them outside a verdict will be read as a verdict.
- **Text on Teal is IO Black** (7.7:1). White on Teal is 2.4:1 and fails.
  Text on Teal Quiet is Off-White (5.3:1).
- **Yellow is scarce.** One CTA per screen, plus hover and focus. The
  checker's header has one Yellow thing (Done, while the bar is unlocked);
  its picture bar has none at rest.
- **Many fine things beside a few bad ones use Teal Quiet, not Teal**, so
  the Yellow and Magenta items carry the eye (`review_frames.py`,
  `history_rail.py`, `widgets.py:172`). That is what the colour was made for.
- The guide's five pastel statuses (`STATUS_COLORS`) are the slicer's
  topbar pill only. A new window does not use them.
- Cell and chip fills a person can click through must still show the
  hairline: a filled toggle keeps its Teal frame (`dark_theme.py:280-302`).

## 3. Type: Montserrat, in named roles, in pixels

- Two faces, both from `branding`: `FONT_UI` (Montserrat) for everything an
  operator reads, `FONT_UI_MEDIUM` for hints. `FONT_DISPLAY` (Rockwell Nova)
  is not bundled and renders nowhere; do not use it for new text.
- **Always a role, never a tuple.** `branding.FONT_LABEL`, `FONT_BODY`,
  `FONT_BUTTON`, `FONT_PILL`, `FONT_PANEL_TITLE`, `FONT_STATUS`, `FONT_SMALL`,
  `FONT_TICK`, `FONT_BADGE`. Read them at widget-build time, after
  `apply_ui_scale`; never capture one at import. Sizes are negative (Tk
  pixels), scaled by `set_ui_scale`; edit a size in `_FONT_BASE` only.
- ALL CAPS, bold, for labels, buttons, pills, key caps, section headings
  (`FONT_LABEL`, `FONT_BUTTON`, `FONT_PILL`). The caller writes the capitals;
  the style does not transform text.
- Sentence case, regular, for status lines, body, hints, the zip name.
- Measure text with `tkfont.Font(root=self, font=branding.FONT_PILL)` when a
  widget's width must hold its longest value (`app.py:784-790`): a pill or a
  freshness label is sized to its longest text once, so its ticking never
  shuffles the row.
- A `tk.Text` or a Canvas that draws words takes its font and colours from
  `branding` and copies `TEntry`'s look (IO Black field, CF-Grey hairline,
  Yellow while focused), since ttk cannot style them
  (`feedback_dialog.py`, `view_switch.py`).
- Known gap, accepted for now: ttk `Entry`, `Combobox` and `Spinbox` draw
  their field text in `TkTextFont` (Segoe UI 9 pt on Windows), whatever the
  style says. Set `TkTextFont` through `tkfont.nametofont('TkTextFont')` to
  Montserrat at startup if the new app wants its fields in the brand face;
  neither shipped app does yet.

## 4. Scale: a DPI-aware window is in real pixels

- The window is Per-Monitor-v2 aware, so every fixed pixel size beside text
  must grow with the fonts. **Every layout constant goes through
  `branding.px(n)`** (the checker's `_px`): pane widths, bar heights, icon
  sizes, padding handed to `pack`/`grid`, canvas geometry
  (`branding.py:168-176`, `app.py:2925`). `n` is the value at 100 %, so a
  printer PC at 96 dpi is unchanged.
- ttk `padding` in `dark_theme.apply` is written at UI 1.0 and scaled by
  `_scale_paddings` when the factor is not 1.0. A style added there follows
  for free; a padding typed on a widget does not, so use `px()` there.
- The window's minimum (`MIN_W, MIN_H = 1024, 540`) and its first geometry
  are the smaller of the scaled size and the screen's work area
  (`app.py:714-737`): a 1366x768 laptop at 125 % must still fit.
- Design at 100 % on 1920x1009 (a printer PC maximised) and check at 150 %
  on 1920x1009 and at 1280x690 (a 1366x768 work area). `dpi_rig.py capture`
  and `checker-snapshots` do this without touching the desktop.

## 5. Styles: one theme, defined once

- `dark_theme.apply(root)` defines every ttk style, under the `clam` theme
  (the native Windows theme ignores button backgrounds, so the Yellow CTA
  cannot render without it). **A new window defines no style of its own**:
  it adds the style to `dark_theme.py` (its own `_apply_<app>` section, as
  `_apply_live_outfeed`) and asks for it by name. The two shipped windows
  drifted apart once because each had its own copies.
- Name a style for its role, in the app's section: `PauseStrip.TLabel`,
  `JobValue.TLabel`, `Keys.Quiet.TButton`. Derive from a shared parent where
  the look is the same (`Keys.Quiet.TButton` from `Quiet.TButton`,
  `Folded.Toggle.Toolbutton` from `Toggle.Toolbutton`).
- **Spell every state out in `style.map`**: `active`, `pressed`, `disabled`,
  `selected`, `focus`, `readonly`, and under clam `bordercolor`, `lightcolor`
  and `darkcolor` together, or the frame stays CF-Grey. An unmapped option
  inherits the parent's map, which is how a "white text on white" dialog
  happened.
- Hover and pressed are the same on every control: IO Yellow text and frame
  (a filled CTA goes to `IO_YELLOW_HOVER`). Focus on a field is an IO Yellow
  hairline. Disabled is dimmer than rest (`LIGHT_GREY` text, `CF_GREY` on a
  quiet button, frame sunk to CF-Black) and still readable from a step away.
- Selection colour everywhere is IO Yellow with IO Black text, including the
  combobox dropdown list, which is a plain Listbox styled only through
  `root.option_add` (`dark_theme.py:561-569`).
- Scrollbars are arrowless, a CF-Grey thumb on the IO Black trough, Teal
  under the pointer; the history rail's is 12 px at 1.0 so it can be grabbed.

## 6. Components, in the checker's own vocabulary

| Need | Use | Not |
|---|---|---|
| the one primary action | `Main.TButton` (Yellow fill, IO Black caps) | a second Yellow button |
| the action that stops something | `Cancel.TButton` (Magenta, white) | a red |
| "this finished" on the CTA's spot | `Complete.TButton` (Teal, IO Black) | a green |
| an ordinary button | `Secondary.TButton` (IO Black fill, muted caps, CF-Grey outline) | `TButton` |
| words that are a button but must not compete | `Quiet.TButton` (no box, Yellow on hover) | a link colour |
| on/off | `ttk.Checkbutton(style='Toggle.Toolbutton')`; on = Teal Quiet fill in a Teal frame | a tick box |
| one of two views | a `SlideToggle` / `ViewSwitch` (canvas) with Teal Quiet on the chosen side | two toggles that can both read "off" |
| a value that judges itself | `Info/Good/Warn/Bad.Pill.TLabel` with `KIND_COLOURS` | coloured plain text |
| a stated fact, read-only | `Context.TLabel` or `JobValue/JobKey/JobZip.TLabel` | a disabled Entry |
| a field | `TEntry`, `TCombobox` (readonly for a pick), `TSpinbox` | `tk.Entry` |
| the field's caption | `Field.TLabel`, ALL CAPS, left-aligned, above the field | a colon label to its right |
| helper text | `Hint.TLabel`; `HintWarn.TLabel` when it needs a look | italic |
| a group divider on a bar | `BarRule.TFrame`, 1 px, CF-Grey, `px(12)` beside it | a `ttk.Separator` |
| a card | `Card.TFrame` on CF-Black; `KeysCard.TFrame` in a 1 px CF-Grey hairline | a border colour of its own |
| progress | `TProgressbar` (Teal on IO Black, 8 px) or a canvas band in the four kinds | a Yellow bar |
| a key the operator can press | `KeysCap.TLabel`: IO Black cap, light hairline, bold caps | `<kbd>`-style boxes drawn ad hoc |
| something is wrong and here is the way out | a Magenta strip above the content (`PauseStrip.*`) with the clearing button inside it, IO Black with a white outline | a message box |
| news that is not a verdict | a CF-Black row with a 3 px Yellow (or Magenta, failed) accent at its left (`UpdateBar.*`) | a verdict colour |

- A control that does something at rest **looks like a button at rest**: the
  page number opens the keypad, so it wears a box and a hairline
  (`PageNum.TLabel`), not only a hover.
- A box is sized to what it holds (`width=5` for `s158`, `width=6` for a
  five-digit build), never to a guess, and a label that changes width is
  fixed at its longest text.
- Toggles say what they do, not what they set: "Pause printer on bad swath",
  not "Guard enabled". Arming stops a printer.
- Square corners (clam), no shadows, 1 px hairlines. The only radius in the
  product family is the slicer's status pill, and that is a known
  divergence, not a pattern.

## 7. Layout anatomy

- **Header, one row**: the job as text on the left (printer, `BUILD` key,
  number, source pill only when the source is not live, freshness, the zip
  name which gives way first and is cut at its front); on the right, packed
  first so nothing squeezes them, the quiet buttons (Feedback, `?`), the job's
  own button (Change Job / Done), a hairline, then the guard group (pill and
  toggle) at the far right (`app.py:756-800`). Fields appear only while
  unlocked, in place where they fit, else on a second row under the header.
- **Under the header**, in order: the update bar (hidden until there is
  news), the pause strip (hidden until a latched pause), then the body: the
  history rail down the left (52 px strip folded, a column open), the two
  picture panels, the bar under the picture (groups left to right with
  hairlines, wrapping to a second line when narrow), the status message at
  its end, and the page progress band across the foot.
- Things that must stay reachable are packed **before** the content that can
  give up height (the progress band and the picture bar are packed before the
  canvas), so a short window squeezes the picture, never the controls.
- Pop-ups (the keypad, the keys card) are placed inside the window, under
  the header's right end, and told what to keep clear of: the pause strip,
  the update bar, the alert window (`_keys_card_keep_clear`). They never
  cover the way out of a pause.
- Panel widths come from plain arithmetic in a module with no Tk
  (`layout.py`), so a test can check the numbers and the drawing cannot drift
  from the split.
- Pack a widget `in_=` its container when it must move between rows; make the
  containers first (a widget stacks under siblings made after it).

## 8. Status, verdicts and the one policy

- **One place turns a result into good/warn/bad** (`analysis.assess`), and
  both the display and any automatic action read it (`pause_reason`). A new
  app with a judgement does the same: the verdict block, the pill, the rail
  chip and the alert all read one assessment, so the screen and the machine
  cannot disagree.
- Two channels, kept apart: the **verdict** (what the thing being watched is)
  in the verdict block and pills, and the **status message** (what the tool
  itself is doing) at the end of the bar, set with `_status(text, kind)`
  (`app.py:5941`) in the same four kinds. A warning that would be overwritten
  within a second by "Indexing build..." goes in a pill that stays, not in
  the status line.
- Unscored is not bad: a camera fault colours itself bad on screen but never
  triggers an action. Say so in words ("CAMERA FAULT", "NOT REGISTERED",
  "BLANK PAGE") rather than letting a colour imply a print fault.
- A thing that latches (a pause) shows its way out beside it, and that way
  out is a button, not a hint.

## 9. Windows and dialogs

- A dialog is a `tk.Toplevel` styled from `branding` and `dark_theme`, with
  the app's icon, `bg=DARK_BG`, left-aligned `DialogTitle` / `Field` / `Hint`
  labels, and it is **destroyed on close, never hidden**
  (`feedback_dialog.py`, `update_banner._Dialog`).
- A modal dialog states that it takes the keyboard (a scan lands in it as
  plain text, Enter in a text box is a newline, Ctrl+Enter sends) and hands
  the keyboard back to where it rested when it closes (`restore_focus`).
- A window that must reach an operator looking elsewhere is always-on-top,
  shown **without activating** (`WS_EX_NOACTIVATE`, `pause_alert.py`), in the
  pause colours, with Show and Clear, placed at the screen's top right and
  told what to keep clear of. It never stacks: a second alert joins the first.
- The Windows-drawn surfaces that remain (file pickers, the title bar, the
  taskbar, the tray balloon, UAC, the installer) are accepted as native. A
  native `messagebox` for a question an operator sees daily is not: the
  slicer's QUIT box is the example of what to replace with a styled
  `ConfirmDialog` (`update_banner.ConfirmDialog` is the model).
- A Toplevel taken off screen for a capture reads as blank; capture rigs
  cloak or use a private desktop instead (`checker-snapshots`,
  `slicing/tests/conftest.py`).

## 10. Keyboard, focus and the barcode scanner

- **The keyboard rests in one place** (the picture, or the unlocked zip
  field) and that is where a barcode scan must land. Every button, pill,
  canvas and rail is `takefocus=0`; no handler calls `focus_set` except the
  lock itself and the dialogs that hand it back.
- The top bar is **locked at launch and after every job load**; one button
  unlocks it, and while unlocked it is Yellow ("the one thing left to do").
- A pop-up that types (the keypad) owns the keyboard while open and gives it
  back on close; one that does not (the keys card) never takes it, closes on
  any key, and lets that key do its job.
- Esc has a precedence: the keypad, then the keys card, then the alert
  window. A new pop-up slots into that order rather than binding Esc on its
  own.
- Hold-to-compare keys (Tab, right mouse) are bound through bind tags in a
  fixed order (scan listener, keys card, hold), so a scan's first character
  is seen by the scan listener first (`keys_card.py`, `scan_burst.py`).
- Two-finger touchpad scrolling is bound explicitly on every scrollable
  area (`wheel.py`); Tk does not do it for a canvas.
- A click on something that is locked does nothing but say, in the status
  line, how to change it.

## 11. Threads

- Tk on the main thread only. Workers (polling, alignment, the update check,
  feedback, notifications) post results to one `queue.Queue` and the window
  drains it with `after`; a worker never touches a widget or a Tk variable
  (plain mirrors of the variables are kept for them, written only by the main
  thread).
- Nothing reads the network or the share on the Tk thread: not a probe, not a
  copy, not a font load from UNC. A frozen app launched from the share must
  not "stop responding" while it opens.
- One newest-wins lane per source for display reads (`LatestLane`), never a
  thread per request.
- Every call that can fail (a notification, a setting, a tray icon) is best
  effort: it costs a log line, never the window.

## 12. Words

- Plain operator words: no k1, ECC, IoU without its name, raw decimals or
  module names on screen. Say what a control does ("Pause printer on bad
  swath", "Change Job", "Clear pause"), not what it sets.
- State words in CAPS, inside pills and bands: `NOT ARMED`, `CAMERA FAULT`,
  `NOT REGISTERED`, `BLANK PAGE`, `PRINTER PAUSED`, `NO ZIP`, `REPRINT`.
- A sentence for a status line, with the way forward in it: "Open a build
  first: there are no pages to jump to." Disabled with a reason, never
  silent.
- No em dashes; a colon or a sentence instead. No "peek": say "hold to
  compare" or "flip".
- The printer is s153/s154/s155/s158; the press is the hydraulic press.
  Never call the printer a press.
- Product names: "CBAM Print Check", "CBAM Slicer", "CBAM Suite". Code names
  (`live_outfeed`, LiveOutfeed) stay in code.

## 13. Assets and dependencies

- Icon: one `.ico`, multi-size (256 to 16), one treatment per app (filled
  ring = Slicer, yellow outline = Print Check); a third app gets its own
  variant of the same mark, documented, not an ad-hoc copy
  (`branding.SLICER_ICON`, `CHECKER_ICON`). Set it with `iconbitmap`, in a
  `try` (a TclError must not stop the launch), and reuse it for the tray.
- Logo: `branding.LOGO_WHITE` on the IO Black header, when the window has a
  topbar; the checker shows none, and that is a gap, not a rule.
- Fonts: the three Montserrat TTFs in `data/branding/fonts`, OFL-licensed,
  registered per process with `FR_PRIVATE`. Nothing else is shipped; nothing
  commercial is referenced.
- Imports at the window level: `tkinter`, `branding`, `dark_theme`, `hidpi`,
  the app's own modules. `tkioutils` is optional everywhere (the checker's
  bundle has none: `dark_theme.py:17-24`), and `ioutils` is never imported by
  a checker-style app (it pulls pandas, matplotlib and the Google client).
- No credentials, no services, no drive letters: UNC paths only, read with
  the operator's own logon, never elevated.

## 14. Before a window ships

1. Capture it at UI 1.0 on 1920x1009 and at 1.5; at 1280x690 nothing is cut
   and nothing overflows its container (`dpi_rig.py capture` measures this).
2. Every colour and font in the diff resolves to a `branding` name; every
   `style=` resolves to a name in `dark_theme.py`; grep the diff for `#` hex
   values and `('Segoe`, `('Arial`.
3. Hover, pressed, disabled and selected states all drawn on every new
   control; a disabled on-toggle still shows it is on.
4. A scan typed with the window in any state lands where it should, and
   Esc/Tab/arrows do what the keys card says. Add the new keys to the card.
5. The window opens from the share without "not responding", on a private
   desktop test (`slicing/tests/conftest.py`), and takes no foreground.
6. Operator wording checked against section 12; the release note sentence
   written for `installer/CHANGELOG.md`.
