"""Náhľadový obrázok článku pri zdieľaní (1200 x 630) -> public/og/<slug>.png

Každý nový článok ho musí mať. Použitie:
  python3 scripts/nahlad.py <slug> "<krátky nadpis>" "<názov lieku>" "<firma>" "<TICKER>"
(firma je povinná pri článku o lieku; ticker vynechaj, ak firma nie je na burze)
Potrebuje: pip install playwright && playwright install chromium, písmo Inter.
Pri zmene existujúceho obrázka zvýš ?v= v src/pages/clanky/[...slug].astro.
"""
import base64, html, pathlib, re, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
slug, nadpis, liek = sys.argv[1:4]
firma, ticker = (sys.argv[4:6] + ["", ""])[:2]
if not (ROOT / f"src/content/articles/{slug}.md").exists():
    sys.exit(f"Článok {slug} neexistuje")
logo = base64.b64encode((ROOT / "public/logo.png").read_bytes()).decode()
# jednoznakové slová a predložky nenechávať na konci riadka
nadpis = re.sub(r"\b([aAsSvVkKzZoOuU]|na|pri|až|je) ", lambda m: m[1] + "\u00a0", html.escape(nadpis))
nadpis = nadpis.replace("GLP-1", "<nobr>GLP-1</nobr>")
CSS = """*{box-sizing:border-box;margin:0}body{font-family:Inter,sans-serif}
.c{width:1200px;height:630px;background:#0d3d59;color:#fff;padding:66px 80px 58px;display:flex;flex-direction:column}
h1{max-width:860px;font-size:62px;line-height:1.16;font-weight:700;letter-spacing:-.015em;text-wrap:balance}
.s{font-size:36px;margin-top:22px;color:#c4d8e1}
.k{font-size:32px;margin-top:14px;color:#fff;font-weight:600;display:flex;align-items:center;gap:16px}.k b{font-size:26px;letter-spacing:.04em;color:#7fd0d6;border:2px solid #7fd0d6;border-radius:9px;padding:3px 13px}
.f{margin-top:auto;display:flex;align-items:center;gap:18px;font-size:32px;font-weight:600;color:#7fd0d6}.f em{font-style:normal;color:#e8a33d}
.f i{width:76px;height:76px;border-radius:50%;background:#fff url(data:image/png;base64,LOGO) 50% 24%/185%}""".replace("LOGO", logo)
znacka = f'<div class="k">{html.escape(firma)}{"".join(f"<b>{html.escape(t)}</b>" for t in ticker.split())}</div>' if firma or ticker else ''
page_html = f'<meta charset="utf-8"><style>{CSS}</style><div class="c"><h1>{nadpis}</h1><div class="s">{html.escape(liek)}</div>{znacka}<div class="f"><i></i><span><em>viac na</em> biotechspravy.sk</span></div></div>'
out = ROOT / f"public/og/{slug}.png"
out.parent.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1200, "height": 630})
    pg.set_content(page_html)
    gap = pg.evaluate("document.querySelector('.f').getBoundingClientRect().top-document.querySelector('.f').previousElementSibling.getBoundingClientRect().bottom")
    if gap < 40:
        sys.exit("Nadpis je pridlhý, skráť ho")
    pg.screenshot(path=str(out))
    b.close()
print("Hotovo:", out)
