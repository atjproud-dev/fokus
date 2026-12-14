"""QA halaman checklist: kontras, target sentuh, link PDF, overflow, screenshot."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
URL = BASE.joinpath("index.html").as_uri()
OUT = BASE / "preview"
OUT.mkdir(exist_ok=True)

JS = r"""
() => {
  const parse = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(Number); return {r:p[0],g:p[1],b:p[2],a: p.length > 3 ? p[3] : 1}; };
  const lin = v => { v /= 255; return v <= 0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); };
  const lum = c => 0.2126*lin(c.r) + 0.7152*lin(c.g) + 0.0722*lin(c.b);
  const ratio = (a,b) => { const [h,l] = [lum(a),lum(b)].sort((x,y)=>y-x); return (h+0.05)/(l+0.05); };
  const bgOf = el => { let n = el; while (n) { const c = parse(getComputedStyle(n).backgroundColor); if (c && c.a > 0.9) return c; n = n.parentElement; } return {r:255,g:255,b:255,a:1}; };
  const hasText = el => [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length);

  const contrast = [];
  for (const el of document.querySelectorAll('body *')) {
    if (!hasText(el)) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    const fs = parseFloat(cs.fontSize), fw = parseInt(cs.fontWeight);
    const fg = parse(cs.color), bg = bgOf(el);
    if (!fg) continue;
    const cr = ratio(fg, bg);
    const large = fs >= 24 || (fs >= 18.66 && fw >= 700);
    if (cr < (large ? 3 : 4.5)) contrast.push({el: el.className || el.tagName, text: el.textContent.trim().slice(0,40), cr: +cr.toFixed(2), fs});
  }

  const smallTargets = [];
  for (const el of document.querySelectorAll('a, button')) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (r.height < 44 || r.width < 24) smallTargets.push({el: el.textContent.trim().slice(0,30), w: Math.round(r.width), h: Math.round(r.height)});
  }

  const anchors = [...document.querySelectorAll('a[href^="#"]')].map(a => a.getAttribute('href'));
  const missingAnchors = anchors.filter(h => h.length > 1 && !document.querySelector(h));

  const pdf = [...document.querySelectorAll('a[href$=".pdf"]')].map(a => ({href: a.getAttribute('href'), download: a.getAttribute('download')}));

  return {
    hScroll: document.documentElement.scrollWidth > window.innerWidth + 1,
    scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
    contrast, smallTargets, missingAnchors, pdf,
    h1: (document.querySelector('h1')||{}).innerText,
    fonts: {
      outfit: document.fonts.check('800 40px Outfit'),
      newsreader: document.fonts.check('400 18px Newsreader'),
      mono: document.fonts.check('500 12px "JetBrains Mono"')
    },
    title: document.title
  };
}
"""

report = {}
with sync_playwright() as p:
    browser = p.chromium.launch()
    for name, w, h in [("mobile", 390, 844), ("desktop", 1440, 900)]:
        page = browser.new_page(viewport={"width": w, "height": h})
        page.goto(URL)
        page.wait_for_load_state("networkidle")
        page.evaluate("async () => { await document.fonts.ready; }")
        page.wait_for_timeout(600)
        report[name] = page.evaluate(JS)
        page.screenshot(path=str(OUT / f"checklist_{name}_top.png"))
        page.evaluate("document.getElementById('isi').scrollIntoView()")
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / f"checklist_{name}_isi.png"))
        page.evaluate("document.getElementById('macet').scrollIntoView()")
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / f"checklist_{name}_macet.png"))

        # cek gambar pratinjau benar-benar termuat
        img = page.evaluate("""() => { const i = document.querySelector('.sheet-frame img'); return { nw: i.naturalWidth, nh: i.naturalHeight, ok: i.complete && i.naturalWidth > 0 }; }""")
        report[name]["preview_img"] = img

        # cek file PDF ada dan tidak kosong (link relatif harus resolve)
        pdf_path = BASE / "checklist-fokus-1-halaman.pdf"
        report[name]["pdf_bytes"] = pdf_path.stat().st_size if pdf_path.exists() else 0
        page.close()
    browser.close()

print(json.dumps(report, ensure_ascii=False, indent=1))
