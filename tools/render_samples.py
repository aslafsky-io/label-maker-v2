"""Generate one sample job per label type into output/ and render the last label of each at the printer dpi.

Run from the project root:  .venv\Scripts\python tools\render_samples.py
Print layer: print_bitmap (exactly what the Zebra gets). COLOR: smooth preview.
"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import labelgen as lg  # noqa: E402

SAMPLES = [
    ("ink", dict(start="IS-4095", serial_count=3, labels_per_serial=2, date=dt.date(2026, 11, 18))),
    ("peek", dict(start="PM-9999", serial_count=2, labels_per_serial=1, date=dt.date(2026, 1, 5))),
    ("cf", dict(start="FR-5001-1600", serial_count=2, labels_per_serial=3, batch="A4-07-01",
                roll_id="Engineering Trial Roll 07")),
]
os.makedirs("output/renders", exist_ok=True)
for key, args in SAMPLES:
    job = lg.build(key, **args)
    pdf = lg.export_pdf(job, os.path.join("output", lg.default_filename(job)))
    art = lg.export_pdf(job, os.path.join("output", lg.default_filename(job, with_artwork=True)), with_artwork=True)
    base = os.path.splitext(os.path.basename(pdf))[0]
    lg.print_bitmap(job.items[-1].print_page).save(f"output/renders/{base}_last_PRINT_{lg.DEFAULT_DPI}dpi.png")
    lg.preview_image(job.items[-1].color_page).save(f"output/renders/{base}_last_COLOR_{lg.DEFAULT_DPI}dpi.png")
    print(pdf, art, [i.serial for i in job.items], job.warnings)
