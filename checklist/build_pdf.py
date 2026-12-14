"""Bangun PDF checklist 1 halaman (A4) dari print/checklist-a4.html.

Jalankan: python build_pdf.py
Output:
  checklist-fokus-1-halaman.pdf   (A4, 1 halaman)
  _preview_pdf.png                (render halaman untuk QA visual)
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
SRC = BASE / "print" / "checklist-a4.html"
PDF = BASE / "checklist-fokus-1-halaman.pdf"
PREVIEW = BASE / "_preview_pdf.png"
WEB_PREVIEW = BASE / "checklist-preview.png"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 794, "height": 1123})
    page.goto(SRC.as_uri())
    page.wait_for_load_state("networkidle")
    page.evaluate("async () => { await document.fonts.ready; }")
    page.pdf(
        path=str(PDF),
        format="A4",
        print_background=True,
        prefer_css_page_size=True,
        margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
    )
    browser.close()

    # render halaman PDF (QA visual + cek jumlah halaman)
    import pymupdf

    doc = pymupdf.open(PDF)
    assert doc.page_count == 1, f"harus 1 halaman, dapat {doc.page_count}"
    pix = doc[0].get_pixmap(dpi=110)
    pix.save(PREVIEW)
    web = doc[0].get_pixmap(dpi=132)
    web.save(WEB_PREVIEW)
    size_kb = PDF.stat().st_size / 1024
    print(
        f"ok: {PDF.name} ({size_kb:.0f} KB), {doc.page_count} halaman, "
        f"{pix.width}x{pix.height}px; preview web {web.width}x{web.height}px"
    )
