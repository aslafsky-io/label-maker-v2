"""Check the template's spacing against the kit font, export the kerning table, and extract the QR grid.

Run from the project root:  .venv\\Scripts\\python tools\\build_spacing_and_qr.py
Writes:
  assets/kerning_kit_regular.json  non-zero GPOS 'kern' pair values of fonts/Montserrat-Regular.ttf,
                                   printable ASCII, in font units (1/1000 em)
  assets/qr_modules_29x29.txt      QR module grid (1 = dark), read from the vector rectangles
Fails (AssertionError) if a variable field in the PDF is not set exactly as kit Regular + metric kerning.
See DECISIONS.md sections 2.3 and 2.7.
"""
import collections
import json
import re
from pathlib import Path

import numpy as np
import pymupdf as fitz
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
doc = fitz.open(ROOT / "assets" / "Thermal Labels.pdf")
kit = TTFont(ROOT / "fonts" / "Montserrat-Regular.ttf")
cmap = kit.getBestCmap()
gpos = kit["GPOS"].table
KERN_LOOKUPS = sorted({i for fr in gpos.FeatureList.FeatureRecord if fr.FeatureTag == "kern"
                       for i in fr.Feature.LookupListIndex})
FIELDS = {1: ["FR-5001-1600", "A4-07-01", "Engineering"], 3: ["IS-4095", "6/18/2026"], 5: ["PM-5087", "6/18/2026"]}


def text_runs(p):
    """BT..ET runs: font xref, Tc, size, and the TJ items (strings and kerning numbers)."""
    fontmap = dict((n, int(r)) for n, r in
                   re.findall(r"/(\w+)\s+(\d+)\s+0\s+R", doc.xref_get_key(p.xref, "Resources/Font")[1]))
    s = p.read_contents().decode("latin-1")
    tok = re.compile(r"/(\w+)\s+[\d.]+\s+Tf|(-?[\d.]+)\s+Tc|"
                     r"([-\d.]+)\s+[-\d.]+\s+[-\d.]+\s+[-\d.]+\s+[-\d.]+\s+[-\d.]+\s+Tm|"
                     r"\[((?:\\.|[^\]])*)\]\s*TJ")
    font, tc, runs = None, 0.0, []
    for m in tok.finditer(s):
        if m.group(1):
            font = fontmap.get(m.group(1))
        elif m.group(2) is not None:
            tc = float(m.group(2))
        elif m.group(3) is not None:
            runs.append(dict(font=font, Tc=tc, size=float(m.group(3)), items=[]))
        elif m.group(4) is not None and runs:
            for sm in re.finditer(r"\(((?:\\.|[^)])*)\)|(-?[\d.]+)", m.group(4)):
                runs[-1]["items"].append(re.sub(r"\\(.)", r"\1", sm.group(1)) if sm.group(1) is not None
                                         else float(sm.group(2)))
            runs[-1]["font"], runs[-1]["Tc"] = font, tc
    return runs


def gpos_kern(a, b):
    """Pair kerning of kit Regular in font units: first matching subtable per 'kern' lookup."""
    ga, gb = cmap.get(ord(a)), cmap.get(ord(b))
    total = 0
    for li in KERN_LOOKUPS:
        lk = gpos.LookupList.Lookup[li]
        for st in lk.SubTable:
            if lk.LookupType == 9:
                if st.ExtensionLookupType != 2:
                    continue
                st = st.ExtSubTable
            elif lk.LookupType != 2:
                continue
            cov = st.Coverage.glyphs
            if ga not in cov:
                continue
            if st.Format == 1:
                hit = [pv for pv in st.PairSet[cov.index(ga)].PairValueRecord if pv.SecondGlyph == gb]
                if not hit:
                    continue
                v = hit[0].Value1
            else:
                v = st.Class1Record[st.ClassDef1.classDefs.get(ga, 0)].Class2Record[
                    st.ClassDef2.classDefs.get(gb, 0)].Value1
            total += (getattr(v, "XAdvance", 0) or 0) if v is not None else 0
            break
    return total


def pdf_spacing(run):
    """Text plus total spacing InDesign put after each glyph: Tc*1000 minus the following TJ number."""
    txt = "".join(x for x in run["items"] if isinstance(x, str))
    adj, pos = {}, 0
    for it in run["items"]:
        if isinstance(it, str):
            pos += len(it)
        else:
            adj[pos] = adj.get(pos, 0) - it
    return txt, [run["Tc"] * 1000 + adj.get(k + 1, 0) for k in range(len(txt) - 1)]


# ---------------------------------------------------------------- spacing check
# 1. Every variable field: same width as kit Regular advances + kit metric kerning, no tracking.
for pg, names in FIELDS.items():
    for r in text_runs(doc[pg]):
        txt, sp = pdf_spacing(r)
        if txt not in names:
            continue
        for k, got in enumerate(sp):
            exp = gpos_kern(txt[k], txt[k + 1])
            assert abs(got - exp) < 0.2, (txt, txt[k:k + 2], got, exp)
        adv = sum(kit["hmtx"][cmap[ord(c)]][0] for c in txt) + sum(sp)
        print(f"field {txt!r}: kit Regular + kern = {adv * r['size'] / 1000:.3f} pt, all pairs match")

# 2. All Regular text: tally differences (PDF uses Montserrat 9.000, the kit is 8.000).
regular_xrefs = set()
for x in range(1, doc.xref_length()):
    if "/Subtype /TrueType" in doc.xref_object(x):
        from io import BytesIO
        tt = TTFont(BytesIO(doc.extract_font(x)[3]))
        ok = all(tt["hmtx"][g][0] == kit["hmtx"][cmap[u]][0] for u, g in tt.getBestCmap().items()
                 if u in cmap and chr(u) in "0123456789-/ISPMFRAEgin")
        if ok:
            regular_xrefs.add(x)
diff = collections.Counter()
checked = 0
for pg in range(doc.page_count):
    for r in text_runs(doc[pg]):
        if r["font"] not in regular_xrefs:
            continue
        txt, sp = pdf_spacing(r)
        for k, got in enumerate(sp):
            exp = gpos_kern(txt[k], txt[k + 1])
            checked += 1
            if abs(got - exp) >= 0.2:
                diff[(txt[k:k + 2], round(got, 1), exp)] += 1
print(f"Regular xrefs {sorted(regular_xrefs)}; {checked} pairs checked; differing pairs (pair, PDF, kit): "
      f"{sorted(diff)}")

# ---------------------------------------------------------------- kerning export
chars = [chr(c) for c in range(33, 127)] + [" "]
pairs = {}
for a in chars:
    for b in chars:
        if ord(a) in cmap and ord(b) in cmap:
            v = gpos_kern(a, b)
            if v:
                pairs[a + b] = v
(ROOT / "assets" / "kerning_kit_regular.json").write_text(json.dumps(dict(
    font="fonts/Montserrat-Regular.ttf", units="font units, 1000 per em; add value*size/1000 pt after the first glyph",
    source="GPOS 'kern' feature of the kit font", tracking=0, pairs=dict(sorted(pairs.items()))), indent=0))
print(f"exported {len(pairs)} non-zero kerning pairs")

# ---------------------------------------------------------------- QR grid
p = doc[3]
rects = [d["rect"] for d in p.get_drawings()
         if d["type"] == "f" and d.get("fill") and abs(d["fill"][0] - 0x23 / 255) < 0.01]
x0, y0 = min(r.x0 for r in rects), min(r.y0 for r in rects)
x1, y1 = max(r.x1 for r in rects), max(r.y1 for r in rects)
N = 29
mw, mh = (x1 - x0) / N, (y1 - y0) / N
M = np.zeros((N, N), int)
for r in rects:
    M[round((r.y0 - y0) / mh):round((r.y1 - y0) / mh), round((r.x0 - x0) / mw):round((r.x1 - x0) / mw)] = 1
finder = np.array([[1] * 7, [1, 0, 0, 0, 0, 0, 1]] + [[1, 0, 1, 1, 1, 0, 1]] * 3 + [[1, 0, 0, 0, 0, 0, 1], [1] * 7])
assert (M[:7, :7] == finder).all() and (M[:7, -7:] == finder).all() and (M[-7:, :7] == finder).all()
assert "".join(map(str, M[6, 8:21])) == "1010101010101"
(ROOT / "assets" / "qr_modules_29x29.txt").write_text("\n".join("".join(map(str, row)) for row in M) + "\n")
print(f"QR {N}x{N}, pitch {mw:.4f} x {mh:.4f} pt, bbox {x0:.3f},{y0:.3f},{x1:.3f},{y1:.3f}, dark modules {M.sum()}")
