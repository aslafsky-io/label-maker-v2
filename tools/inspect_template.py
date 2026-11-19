"""Prompt 1 inspection of assets/Thermal Labels.pdf (read-only).

Run from the project root:  .venv\\Scripts\\python tools\\inspect_template.py
Writes docs/inspection/report.json, renders and comparison images.
Every number quoted in DECISIONS.md section "Template measurements" comes from here.
"""
import io
import json
import re
from pathlib import Path

import numpy as np
import pymupdf as fitz
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "assets" / "Thermal Labels.pdf"
OUT = ROOT / "docs" / "inspection"
REND = OUT / "renders"
OUT.mkdir(parents=True, exist_ok=True)
REND.mkdir(parents=True, exist_ok=True)

PT_PER_MM = 72 / 25.4
DPI = 203
R = {}  # report

doc = fitz.open(PDF)


def hexrgb(c):
    if c is None:
        return None
    if isinstance(c, int):
        return f"#{c:06x}"
    return "#" + "".join(f"{round(x * 255):02x}" for x in c)


def near_black(h):
    v = int(h[1:], 16)
    return all(((v >> s) & 0xFF) <= 0x30 for s in (16, 8, 0))


def rnd(t, n=2):
    return [round(float(v), n) for v in t]


# ---------------------------------------------------------------- page identification
def page_info(i):
    p = doc[i]
    spans = []
    for b in p.get_text("dict")["blocks"]:
        if b["type"] == 0:
            for l in b["lines"]:
                for s in l["spans"]:
                    spans.append(s)
    title = max(spans, key=lambda s: s["size"])["text"].strip()
    dr = p.get_drawings()
    yellow = any(hexrgb(d.get("color")) == "#ffc846" for d in dr)
    imgs = p.get_images(full=True)
    return p, spans, dr, imgs, title, yellow


pages = {}
for i in range(doc.page_count):
    p, spans, dr, imgs, title, yellow = page_info(i)
    kind = {"CBAM INK": "Ink", "CBAM PEEK": "PEEK", "CBAM Carbon Fiber": "CarbonFiber"}[title]
    version = "COLOR" if (imgs or yellow) else "PRINT"
    pages[i] = dict(index=i, label=kind, version=version, title=title,
                    size_pt=rnd(p.rect)[2:], rotation=p.rotation,
                    n_spans=len(spans), n_drawings=len(dr), n_images=len(imgs))
R["pages"] = list(pages.values())
pair = {}
for i, v in pages.items():
    pair.setdefault(v["label"], {})[v["version"]] = i
R["pairs"] = pair


# ---------------------------------------------------------------- content-stream text parse
# InDesign writes one BT..ET per text run: /TTn 1 Tf, Tc, Tw, a Tm, then a TJ array.
# We need the font xref, tracking (Tc) and kerning (TJ numbers) per run.
def parse_text_runs(p):
    fontmap = {}
    res = doc.xref_get_key(p.xref, "Resources/Font")
    for name, ref in re.findall(r"/(\w+)\s+(\d+)\s+0\s+R", res[1]):
        fontmap[name] = int(ref)
    s = p.read_contents().decode("latin-1")
    runs = []
    font = None
    tc = 0.0
    tw = 0.0
    tok = re.compile(r"/(\w+)\s+([\d.]+)\s+Tf|(-?[\d.]+)\s+Tc|(-?[\d.]+)\s+Tw|"
                     r"([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+Tm|"
                     r"\[((?:\\.|[^\]])*)\]\s*TJ|\(((?:\\.|[^)])*)\)\s*Tj|(-?[\d.]+)\s+(-?[\d.]+)\s+Td|\bET\b")
    cur = None
    for m in tok.finditer(s):
        g = m.groups()
        if g[0]:
            font = fontmap.get(g[0])
        elif g[2] is not None:
            tc = float(g[2])
        elif g[3] is not None:
            tw = float(g[3])
        elif g[4] is not None:
            a, b, c, d, e, f = map(float, g[4:10])
            cur = dict(font_xref=font, Tc=tc, Tw=tw, size=a, x=e, y_pdf=f, items=[])
            runs.append(cur)
        elif g[10] is not None and cur is not None:
            for sm in re.finditer(r"\(((?:\\.|[^)])*)\)|(-?[\d.]+)", g[10]):
                if sm.group(1) is not None:
                    txt = re.sub(r"\\(.)", r"\1", sm.group(1))
                    cur["items"].append(txt)
                else:
                    cur["items"].append(float(sm.group(2)))
            cur["font_xref"] = font
            cur["Tc"] = tc
            cur["Tw"] = tw
        elif g[11] is not None and cur is not None:
            cur["items"].append(re.sub(r"\\(.)", r"\1", g[11]))
    for r_ in runs:
        r_["text"] = "".join(x for x in r_["items"] if isinstance(x, str))
    return runs


# ---------------------------------------------------------------- fonts
emb = {}
for x in range(1, doc.xref_length()):
    o = doc.xref_object(x)
    if "/Type /Font" in o and "/TrueType" in o:
        name, ext, typ, buf = doc.extract_font(x)
        emb[x] = TTFont(io.BytesIO(buf))
kit = {w: TTFont(ROOT / "fonts" / f"Montserrat-{w}.ttf") for w in ("Regular", "Medium", "Bold")}


def adv(tt, ch):
    g = tt.getBestCmap().get(ord(ch))
    return tt["hmtx"][g][0] if g else None


def identify_weight(tt):
    """Return the kit weight whose advance widths match this embedded subset exactly."""
    cmap = tt.getBestCmap()
    scores = {}
    for w, k in kit.items():
        diffs = [abs(tt["hmtx"][g][0] - adv(k, chr(u))) for u, g in cmap.items()
                 if 33 <= u < 127 and adv(k, chr(u)) is not None]
        scores[w] = dict(max_adv_diff=max(diffs), mean_adv_diff=round(sum(diffs) / len(diffs), 2),
                         glyphs_compared=len(diffs))
    best = min(scores, key=lambda w: (scores[w]["max_adv_diff"], scores[w]["mean_adv_diff"]))
    return best, scores


R["embedded_fonts"] = {}
emb_weight = {}
for x, tt in emb.items():
    best, scores = identify_weight(tt)
    emb_weight[x] = best
    nm = {r.nameID: r.toUnicode() for r in tt["name"].names}
    R["embedded_fonts"][x] = dict(postscript=nm.get(6), version=nm.get(5),
                                  usWeightClass=tt["OS/2"].usWeightClass,
                                  matches_kit=best, per_kit=scores)


def run_width(items, size, tc, tw, tt):
    """PDF text-space width of a TJ run, using font tt advances (no trailing Tc)."""
    w = 0.0
    n = 0
    for it in items:
        if isinstance(it, str):
            for ch in it:
                a = adv(tt, ch)
                if a is None:
                    return None
                w += a / 1000 * size + tc * size + (tw * size if ch == " " else 0)
                n += 1
        else:
            w -= it / 1000 * size
    return w - tc * size  # last glyph's tracking is not ink


# ---------------------------------------------------------------- InDesign frames
def indesign_frames(p):
    pi = doc.xref_get_key(p.xref, "PieceInfo")
    obj = doc.xref_object(p.xref)
    m = re.search(r"/PageItemUIDToLocationDataMap <<(.*?)>>", obj, re.S)
    frames = []
    if not m:
        return frames
    for key, body in re.findall(r"/(\d+) \[([^\]]*)\]", m.group(1)):
        v = [float(t) for t in body.split()]
        uid, z, typ, x0, y0, x1, y1 = v[:7]
        frames.append(dict(uid=int(uid), type=int(typ),
                           rect=[round(x0 + 144, 2), round(y0 + 216, 2), round(x1 + 144, 2), round(y1 + 216, 2)]))
    return frames


# ---------------------------------------------------------------- fields
FIELD_SPEC = {
    "Ink": {"S/N": "IS-4095", "Manufacture Date": "6/18/2026"},
    "PEEK": {"S/N": "PM-5087", "Manufacture Date": "6/18/2026"},
    "CarbonFiber": {"S/N": "FR-5001-1600", "Batch": "A4-07-01", "Roll ID": "Engineering"},
}


def spans_of(i):
    out = []
    for b in doc[i].get_text("dict")["blocks"]:
        if b["type"] == 0:
            for l in b["lines"]:
                for s in l["spans"]:
                    out.append(s)
    return out


R["fields"] = {}
for label, spec in FIELD_SPEC.items():
    pi, ci = pair[label]["PRINT"], pair[label]["COLOR"]
    p = doc[pi]
    runs = parse_text_runs(p)
    frames = indesign_frames(p)
    rules = [d for d in p.get_drawings() if d["type"] == "s"]
    R["fields"][label] = {}
    for fname, placeholder in spec.items():
        s = next(s for s in spans_of(pi) if s["text"].strip() == placeholder)
        sc = next(s for s in spans_of(ci) if s["text"].strip() == placeholder)
        run = next(r_ for r_ in runs if r_["text"].strip() == placeholder)
        tt = emb[run["font_xref"]]
        size = run["size"]
        measured = run_width(run["items"], size, run["Tc"], run["Tw"], tt)
        kern_items = [x for x in run["items"] if not isinstance(x, str)]
        kit_widths = {}
        for w, k in kit.items():
            with_k = run_width(run["items"], size, run["Tc"], run["Tw"], k)
            plain = run_width([run["text"]], size, run["Tc"], run["Tw"], k)
            kit_widths[w] = dict(width_same_kerning_pt=round(with_k, 3),
                                 diff_pt=round(with_k - measured, 3),
                                 width_no_kerning_pt=round(plain, 3))
        ox, oy = s["origin"]
        # frame holding this text
        fr = [f for f in frames if f["type"] == 2 and f["rect"][0] - 1 <= ox <= f["rect"][2]
              and f["rect"][1] - 1 <= oy <= f["rect"][3] + 3]
        fr = min(fr, key=lambda f: (f["rect"][2] - f["rect"][0])) if fr else None
        # rule under the field heading of the same column
        col_rules = [d for d in rules if abs(d["rect"][0] - ox) < 1.5 and d["rect"][1] < oy]
        rule = max(col_rules, key=lambda d: d["rect"][1]) if col_rules else None
        next_col = 148.5 if ox < 100 else None
        right_margin = 270.0
        limit = next_col if next_col else right_margin
        R["fields"][label][fname] = dict(
            placeholder=placeholder, page_print=pi, page_color=ci,
            font_pdf_name=s["font"], font_xref=run["font_xref"],
            font_actual_weight=emb_weight[run["font_xref"]],
            size_pt=round(size, 3), color=hexrgb(s["color"]),
            tracking_Tc_em=run["Tc"], word_space_Tw=run["Tw"],
            kerning_TJ=kern_items,
            origin_pt=rnd(s["origin"], 3), bbox_pt=rnd(s["bbox"], 3),
            baseline_y_pt=round(s["origin"][1], 3),
            same_on_color_page=(rnd(sc["origin"], 3) == rnd(s["origin"], 3) and rnd(sc["bbox"], 3) == rnd(s["bbox"], 3)),
            measured_ink_advance_pt=round(measured, 3),
            span_bbox_width_pt=round(s["bbox"][2] - s["bbox"][0], 3),
            kit=kit_widths,
            indesign_frame=fr["rect"] if fr else None,
            rule_above_x_end=round(rule["rect"][2], 2) if rule else None,
            next_column_or_margin_x=limit,
            usable_width_to_frame_edge_pt=round(fr["rect"][2] - ox, 2) if fr else None,
            usable_width_to_rule_end_pt=round(rule["rect"][2] - ox, 2) if rule else None,
            usable_width_to_next_column_pt=round(limit - ox, 2),
        )


# ---------------------------------------------------------------- pair alignment
def elements(i, drop_preprinted=True):
    p = doc[i]
    el = []
    for s in spans_of(i):
        el.append(("text", s["text"], round(s["size"], 3), hexrgb(s["color"]), tuple(rnd(s["bbox"], 3))))
    for d in p.get_drawings():
        el.append(("draw", d["type"], hexrgb(d.get("fill")), hexrgb(d.get("color")), d.get("width"),
                   tuple(rnd(d["rect"], 3))))
    for im in p.get_images(full=True):
        for r_ in p.get_image_rects(im[0]):
            el.append(("image", im[1], im[2], im[3], tuple(rnd(r_, 3))))
    return el


R["pair_alignment"] = {}
R["preprinted_diff"] = {}
for label, pv in pair.items():
    c = elements(pv["COLOR"])
    pr = elements(pv["PRINT"])
    cs, ps = set(c), set(pr)
    only_color = sorted(cs - ps, key=str)
    only_print = sorted(ps - cs, key=str)
    # match by identity w/o coordinates to find offsets
    def key(e):
        return e[:-1]
    offsets = []
    for e in only_print:
        cand = [x for x in only_color if key(x) == key(e)]
        if cand:
            offsets.append(dict(element=str(e[:2]), print_bbox=e[-1], color_bbox=cand[0][-1]))
    R["pair_alignment"][label] = dict(common_elements=len(cs & ps), offsets=offsets,
                                      max_offset_pt=0.0 if not offsets else None)
    R["preprinted_diff"][label] = dict(
        only_on_color=[list(map(str, e)) for e in only_color],
        only_on_print=[list(map(str, e)) for e in only_print])


# ---------------------------------------------------------------- PRINT LAYER purity
R["print_layer_colors"] = {}
for label, pv in pair.items():
    i = pv["PRINT"]
    p = doc[i]
    nonblack = []
    seen = {}
    for s in spans_of(i):
        h = hexrgb(s["color"])
        seen[h] = seen.get(h, 0) + 1
        if not near_black(h):
            nonblack.append(dict(kind="text", text=s["text"], color=h, bbox=rnd(s["bbox"])))
    for d in p.get_drawings():
        for which in ("fill", "color"):
            h = hexrgb(d.get(which))
            if h is None:
                continue
            seen[h] = seen.get(h, 0) + 1
            if not near_black(h):
                nonblack.append(dict(kind=f"vector {'stroke' if which == 'color' else 'fill'}",
                                     color=h, width=d.get("width"), bbox=rnd(d["rect"])))
        if d.get("fill_opacity") not in (None, 1.0) or d.get("stroke_opacity") not in (None, 1.0):
            nonblack.append(dict(kind="transparency", bbox=rnd(d["rect"])))
    imgs = p.get_images(full=True)
    raw = doc.xref_object(p.xref) + "".join(doc.xref_object(int(r_)) for r_ in
                                            re.findall(r"(\d+) 0 R", doc.xref_get_key(p.xref, "Resources")[1]))
    shading = bool(re.search(r"/Shading|/Pattern", raw))
    # raster check, antialiasing off, so only true paint colours appear
    fitz.TOOLS.set_aa_level(0)
    pix = p.get_pixmap(dpi=DPI, alpha=False)
    fitz.TOOLS.set_aa_level(8)
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, 3)
    cols, counts = np.unique(a.reshape(-1, 3), axis=0, return_counts=True)
    raster = {hexrgb(tuple(c / 255)): int(n) for c, n in zip(cols, counts)}
    # content-stream colour operators (the file is CMYK)
    s = p.read_contents().decode("latin-1")
    cmyk = sorted(set(re.findall(r"([\d.]+ [\d.]+ [\d.]+ [\d.]+) [kK]\b", s)))
    R["print_layer_colors"][label] = dict(
        page=i, colour_counts=seen, non_near_black=nonblack, images=len(imgs),
        shadings_or_patterns=shading, raster_colours_aa_off=raster, cmyk_operators=cmyk)


# ---------------------------------------------------------------- black box vs red art
ink_color = doc[pair["Ink"]["COLOR"]]
hi = 600
pix = ink_color.get_pixmap(dpi=hi, alpha=False)
a = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, 3).astype(int)
sc = hi / 72
# region around the diamonds only
x0, y0, x1, y1 = [int(v * sc) for v in (8, 330, 95, 380)]
sub = a[y0:y1, x0:x1]
r_, g_, b_ = sub[..., 0], sub[..., 1], sub[..., 2]
red = (r_ >= 120) & (g_ < 110) & (b_ < 110)  # GHS red, not the yellow logo
anyink = (sub.min(axis=2) < 250)


def extent(mask):
    ys, xs = np.nonzero(mask)
    return [(xs.min() + x0) / sc, (ys.min() + y0) / sc, (xs.max() + 1 + x0) / sc, (ys.max() + 1 + y0) / sc]


red_ext = extent(red)
ink_ext = extent(anyink)
diamond_imgs = [rnd(r2) for im in ink_color.get_images(full=True) if im[2] == 114
                for r2 in ink_color.get_image_rects(im[0])]
R["black_box"] = {"red_extent_pt_600dpi": rnd(red_ext, 3), "any_nonwhite_extent_pt_600dpi": rnd(ink_ext, 3),
                  "diamond_image_rects": diamond_imgs, "labels": {}}
for label, pv in pair.items():
    entry = {}
    for ver in ("COLOR", "PRINT"):
        boxes = [d for d in doc[pv[ver]].get_drawings() if d["type"] == "f" and d.get("fill")
                 and near_black(hexrgb(d["fill"])) and d["rect"].width > 40 and d["rect"].height > 20]
        entry[ver] = [dict(rect=rnd(b["rect"], 3), fill=hexrgb(b["fill"]), opacity=b.get("fill_opacity"))
                      for b in boxes]
    if entry["PRINT"]:
        bx = entry["PRINT"][0]["rect"]
        for name, ext in (("red", red_ext), ("any_nonwhite", ink_ext)):
            m = dict(left=ext[0] - bx[0], top=ext[1] - bx[1], right=bx[2] - ext[2], bottom=bx[3] - ext[3])
            entry[f"margin_vs_{name}"] = {k: dict(pt=round(v, 3), mm=round(v / PT_PER_MM, 3),
                                                  dots=round(v / 72 * DPI, 2),
                                                  under_1mm=v / PT_PER_MM < 1.0) for k, v in m.items()}
    R["black_box"]["labels"][label] = entry


# ---------------------------------------------------------------- QR code
qr = {}
for label, pv in pair.items():
    p = doc[pv["PRINT"]]
    mods = [d for d in p.get_drawings() if d["type"] == "f" and hexrgb(d.get("fill")) == "#231f20"]
    if mods:
        u = fitz.Rect(mods[0]["rect"])
        for d in mods[1:]:
            u |= d["rect"]
        hs = sorted({round(d["rect"].height, 3) for d in mods})
        ws = sorted({round(d["rect"].width, 3) for d in mods})
        qr[label] = dict(bbox_pt=rnd(u, 3), size_pt=[round(u.width, 3), round(u.height, 3)],
                         paths=len(mods), path_items=sum(len(d["items"]) for d in mods),
                         item_kinds=sorted({it[0] for d in mods for it in d["items"]}),
                         fill="#231f20", distinct_heights=hs[:8], distinct_widths=ws[:8])
R["qr"] = qr
# module pitch: render QR at high res and find smallest run
qb = fitz.Rect(qr["Ink"]["bbox_pt"])
qp = doc[pair["Ink"]["PRINT"]].get_pixmap(dpi=1200, clip=qb, alpha=False)
qa = np.frombuffer(qp.samples, np.uint8).reshape(qp.h, qp.w, 3)[..., 0] < 128
Image.fromarray((~qa * 255).astype(np.uint8)).save(OUT / "qr_1200dpi.png")
row = qa[int(qp.h * 0.03)]  # through the top finder pattern
runs_ = np.diff(np.flatnonzero(np.diff(np.r_[False, row, False].astype(int))))
R["qr"]["finder_row_runs_px_1200dpi"] = runs_.tolist()[:12]
R["qr"]["render_1200dpi"] = str((OUT / "qr_1200dpi.png").relative_to(ROOT))

# ---------------------------------------------------------------- logo image
im0 = [im for im in ink_color.get_images(full=True) if im[2] == 307][0]
# The JPEG is RGB on black; its alpha lives in a separate /SMask image (xref im0[1]).
base = fitz.Pixmap(doc, im0[0])
alpha = fitz.Pixmap(doc, im0[1])
logo = fitz.Pixmap(base, alpha)
logo_img = Image.frombytes("RGBA", (logo.w, logo.h), logo.samples)
logo_img.save(OUT / "label_pdf_logo_307x112.png")
nonwhite = np.asarray(logo_img)[..., 3] > 20  # "inked" = alpha above 20/255
colprof = nonwhite.any(axis=0)
# first gap of >= 4 blank columns after the first inked column = end of circle mark
xs = np.flatnonzero(colprof)
gaps = np.flatnonzero(np.diff(xs) > 4)
mark_x1 = xs[gaps[0]] + 1 if len(gaps) else xs.max() + 1
mark = nonwhite[:, xs.min():mark_x1]
ys = np.flatnonzero(mark.any(axis=1))
mark_box = [int(xs.min()), int(ys.min()), int(mark_x1), int(ys.max() + 1)]
logo_img.crop(mark_box).save(OUT / "label_pdf_circle_mark_crop.png")
R["logo"] = dict(xref=im0[0], smask_xref=im0[1], pixels=[im0[2], im0[3]], filter=im0[-2], colorspace=im0[5],
                 placed_rect_pt=rnd(ink_color.get_image_rects(im0[0])[0]),
                 effective_ppi=round(im0[2] / (ink_color.get_image_rects(im0[0])[0].width / 72), 1),
                 circle_mark_box_px=mark_box,
                 circle_mark_size_px=[mark_box[2] - mark_box[0], mark_box[3] - mark_box[1]])


# ---------------------------------------------------------------- font weight visual comparison
def layout_positions(items, size, tc, tw, tt):
    x = 0.0
    pos = []
    for it in items:
        if isinstance(it, str):
            for ch in it:
                pos.append((ch, x))
                x += adv(tt, ch) / 1000 * size + tc * size + (tw * size if ch == " " else 0)
        else:
            x -= it / 1000 * size
    return pos


ZDPI = 1200
zs = ZDPI / 72
cmp_rows = []
R["stroke_weight"] = {}
for label, fields in R["fields"].items():
    for fname, f in fields.items():
        p = doc[f["page_print"]]
        run = next(r_ for r_ in parse_text_runs(p) if r_["text"].strip() == f["placeholder"])
        ox, oy = f["origin_pt"]
        size = f["size_pt"]
        clip = fitz.Rect(ox - 2, oy - size * 1.0, ox + f["measured_ink_advance_pt"] + 4, oy + size * 0.35)
        cp = p.get_pixmap(dpi=ZDPI, clip=clip, alpha=False, colorspace=fitz.csGRAY)
        src = Image.frombytes("L", (cp.w, cp.h), cp.samples)
        tiles = [("PDF (" + f["font_actual_weight"] + " instance)", src)]
        ink = int(np.asarray(src).min())  # PDF text grey (#231f20 renders ~0x20), match it so coverage compares shape only
        cov = {"PDF": float((255 - np.asarray(src)).sum() / 255)}
        for w in kit:
            img = Image.new("L", src.size, 255)
            dr = ImageDraw.Draw(img)
            pf = ImageFont.truetype(str(ROOT / "fonts" / f"Montserrat-{w}.ttf"), size=round(size * zs))
            asc = pf.getmetrics()[0]
            for ch, x in layout_positions(run["items"], size, run["Tc"], run["Tw"], kit[w]):
                dr.text(((ox - clip.x0 + x) * zs, (oy - clip.y0) * zs - asc), ch, font=pf, fill=ink)
            tiles.append((f"kit {w}", img))
            cov[w] = float((255 - np.asarray(img)).sum() / 255)
        R["stroke_weight"][f"{label}/{fname}"] = {k: round(v / cov["PDF"], 4) for k, v in cov.items()}
        cmp_rows.append((f"{label} / {fname}", tiles))

head = ImageFont.truetype(str(ROOT / "fonts" / "Montserrat-Bold.ttf"), 34)
lab = ImageFont.truetype(str(ROOT / "fonts" / "Montserrat-Medium.ttf"), 26)
tw_ = max(t.size[0] for _, ts in cmp_rows for _, t in ts)
th_ = max(t.size[1] for _, ts in cmp_rows for _, t in ts)
W = 300 + 4 * (tw_ + 20)
H = 70 + len(cmp_rows) * (th_ + 50)
sheet = Image.new("L", (W, H), 255)
d = ImageDraw.Draw(sheet)
d.text((10, 10), "Placeholder vs kit weights, 1200 dpi (same tracking + kerning)", font=head, fill=0)
for r_i, (name, tiles) in enumerate(cmp_rows):
    y = 70 + r_i * (th_ + 50)
    d.text((10, y + th_ // 2), name, font=lab, fill=0)
    for c_i, (tl, t) in enumerate(tiles):
        x = 300 + c_i * (tw_ + 20)
        d.text((x, y), tl, font=lab, fill=90)
        sheet.paste(t, (x, y + 34))
sheet.save(OUT / "font_weight_comparison_1200dpi.png")


# ---------------------------------------------------------------- renders + composites
names = {}
for i, v in pages.items():
    fn = f"p{i}_{v['label']}_{v['version']}_203dpi.png"
    doc[i].get_pixmap(dpi=DPI, alpha=False).save(REND / fn)
    names[i] = fn


def arr(i):
    pm = doc[i].get_pixmap(dpi=DPI, alpha=False)
    return np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w, 3).astype(float)


ic, ip = arr(pair["Ink"]["COLOR"]), arr(pair["Ink"]["PRINT"])
# pre-printed layer = pixels where Ink COLOR differs from Ink PRINT; elsewhere white stock
diffmask = np.abs(ic - ip).max(axis=2) > 8
pre = np.full_like(ic, 255.0)
pre[diffmask] = ic[diffmask]
Image.fromarray(pre.astype(np.uint8)).save(REND / "preprinted_stock_from_Ink_COLOR_203dpi.png")
R["renders"] = {i: str((REND / n).relative_to(ROOT)) for i, n in names.items()}
for label in ("PEEK", "CarbonFiber"):
    pl = arr(pair[label]["PRINT"])
    comp = pre * pl / 255.0  # multiply: black ink over pre-printed stock
    fn = f"composite_{label}_PRINT_over_preprinted_203dpi.png"
    Image.fromarray(comp.clip(0, 255).astype(np.uint8)).save(REND / fn)
    R["renders"][f"composite_{label}"] = str((REND / fn).relative_to(ROOT))
    # red pixels left visible around the GHS diamonds in the composite (should be none)
    rr, gg, bb = comp[..., 0], comp[..., 1], comp[..., 2]
    R["renders"][f"composite_{label}_visible_red_px"] = int(((rr >= 120) & (gg < 110) & (bb < 110))[int(330 * DPI / 72):int(380 * DPI / 72), int(8 * DPI / 72):int(95 * DPI / 72)].sum())  # GHS area only

(OUT / "report.json").write_text(json.dumps(R, indent=1, default=str))
print(json.dumps(R, indent=1, default=str))
