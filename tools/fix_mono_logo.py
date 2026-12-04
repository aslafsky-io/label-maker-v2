"""Put the full-resolution outline logo ("bug") back into assets/monochrome-labels.pdf.

InDesign's PDF export downsampled the placed bug to 100 x 100 px (300 ppi at its 8.45 mm size). The
ring fills its canvas edge to edge, so at 100 px its round sides turn into straight runs of pixels
along the canvas edge and the logo looks cut off (DECISIONS 13). This replaces that one image, on all
three pages, with Adam's original artwork at 1444 x 1444 px: same shape, same dark grey, same
position and size (the placement and clip in the page content are untouched).

Run from the project root:  .venv\\Scripts\\python tools\\fix_mono_logo.py [pdf ...]
With no argument it fixes every monochrome template (DECISIONS 13, 19, 21): monochrome-labels.pdf and
the four CBAM 2 labels (Ink and PEEK, internal and external). Safe to run again: it only acts while the bug image is still the
low-resolution one.
"""
import hashlib
import os
import sys

import pymupdf as fitz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDFS = [os.path.join(ROOT, "assets", n) for n in
        ("monochrome-labels.pdf", "Internal CBAM 2 Ink.pdf", "External CBAM 2 Ink.pdf",
         "Internal CBAM 2 PEEK.pdf", "External CBAM 2 PEEK.pdf")]
ART = os.path.join(ROOT, "assets", "HI RES - io_logo - color match.png")
BUG_RECT = (18.35, 393.2, 42.31, 417.16)  # where the bug sits on every monochrome page (pt)


def bug_image(page):
    for im in page.get_images(full=True):
        for r in page.get_image_rects(im[0]):
            if all(abs(a - b) < 0.05 for a, b in zip(r, BUG_RECT)):
                return im
    return None


def main():
    for pdf in sys.argv[1:] or PDFS:
        fix(os.path.abspath(pdf))


def fix(PDF):
    print(f"--- {os.path.basename(PDF)}")
    doc = fitz.open(PDF)
    im = bug_image(doc[0])
    if im is None:
        print("No logo image at the expected position; nothing changed.")
        return
    if im[2] >= 1000:
        print(f"Already full resolution ({im[2]} x {im[3]} px); nothing to do.")
        return
    xref = im[0]
    pages_using = [p.number for p in doc if any(x[0] == xref for x in p.get_images(full=True))]
    before = hashlib.sha256(open(PDF, "rb").read()).hexdigest()
    doc[0].replace_image(xref, filename=ART)  # replaces the shared image object: all pages update
    # replace_image leaves the helper image it inserted ("fzImg…") in that page's resources; the page
    # never draws it, so drop the entry and let garbage collection remove the duplicate object.
    for page in doc:
        kind, val = doc.xref_get_key(page.xref, "Resources/XObject")
        if kind == "dict" and "/fzImg" in val:
            for name in [n for n in val.replace("<<", " ").replace(">>", " ").split("/") if n.startswith("fzImg")]:
                doc.xref_set_key(page.xref, f"Resources/XObject/{name.split()[0]}", "null")
    tmp = PDF + ".tmp"
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    os.replace(tmp, PDF)
    after = hashlib.sha256(open(PDF, "rb").read()).hexdigest()
    check = fitz.open(PDF)
    new = [bug_image(p) for p in check]
    print(f"Replaced image xref {xref} (was {im[2]} x {im[3]} px) on pages {pages_using} with {os.path.basename(ART)}")
    print("now:", [(n[2], n[3]) for n in new])
    print("sha256 before", before)
    print("sha256 after ", after, os.path.getsize(PDF), "bytes")


if __name__ == "__main__":
    main()
