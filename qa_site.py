import json
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(r"C:\Users\atjati\Downloads\Video Referensi")
url = (root / "hasil" / "landing-fokus" / "index.html").as_uri()
outdir = root / "hasil" / "landing-fokus" / "preview"
outdir.mkdir(exist_ok=True)

JS = r"""
() => {
  const parse = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(Number); return {r:p[0], g:p[1], b:p[2], a: p.length > 3 ? p[3] : 1}; };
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

  return {
    hScroll: document.documentElement.scrollWidth > window.innerWidth + 1,
    scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
    contrast, smallTargets, missingAnchors,
    fonts: { outfit: document.fonts.check('800 40px Outfit'), newsreader: document.fonts.check('400 18px Newsreader') },
    title: document.title
  };
}
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    report = {}
    for name, w, h in [("mobile", 390, 844), ("desktop", 1440, 900)]:
        page = b.new_page(viewport={"width": w, "height": h})
        page.goto(url)
        page.wait_for_timeout(1500)
        report[name] = page.evaluate(JS)
        page.screenshot(path=str(outdir / f"site_{name}_top.png"))
        page.evaluate("document.getElementById('checklist').scrollIntoView()")
        page.wait_for_timeout(400)
        page.screenshot(path=str(outdir / f"site_{name}_checklist.png"))
        page.close()
    b.close()

print(json.dumps(report, ensure_ascii=False, indent=1))
