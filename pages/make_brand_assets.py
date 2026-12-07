#!/usr/bin/env python3
"""Generate the icon and share image into pages/static/.

These are committed rather than built in CI: the runner has no browser, and a
share image that regenerates on every deploy would churn the repository for no
reason. Running this by hand after a brand change keeps them reproducible
instead of being binaries nobody can rebuild.

    python3 -m pip install playwright && python3 -m playwright install chromium
    python3 pages/make_brand_assets.py

Writes favicon.svg (drawn here, no browser needed) plus icon-180.png,
icon-512.png and og.png, rasterised through headless Chromium.
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")

INK = "#1c1918"
CREAM = "#f6f1ea"
TEAL = "#3fdbd3"
CHIP = "#bfe6e1"
SITE = "appliedpqc.io"
TAGLINE = "Post-quantum cryptography, from lattices to byte-exact FIPS code"

FONT = ('-apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", '
        'Helvetica, Arial, sans-serif')
MONO = 'ui-monospace, "SF Mono", "JetBrains Mono", Menlo, Consolas, monospace'


def lattice(ink, dot, accent):
    pts = [(i, j, 32 + 13 * i + 5 * j, 32 + 12 * j) for j in (-1, 0, 1) for i in (-1, 0, 1)]
    tip = [(x, y) for i, j, x, y in pts if (i, j) == (1, -1)][0]
    dots = "".join('<circle cx="%g" cy="%g" r="4" fill="%s"/>' % (x, y, dot)
                   for i, j, x, y in pts if (i, j) != (1, -1))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
            '<rect width="64" height="64" rx="12" fill="%s"/>'
            '<path d="M32 32 L%g %g" stroke="%s" stroke-width="4" stroke-linecap="round"/>%s'
            '<circle cx="%g" cy="%g" r="5.5" fill="%s"/></svg>\n'
            % (ink, tip[0], tip[1], accent, dots, tip[0], tip[1], accent))


FAVICON = lattice(INK, CREAM, TEAL)


def og_html():
    """The 1200x630 share card: the mark and wordmark on the ink field."""
    return """<!doctype html><meta charset="utf-8"><style>
  * { margin: 0; box-sizing: border-box; }
  body { width: 1200px; height: 630px; font-family: %s; overflow: hidden; }
  .card {
    width: 1200px; height: 630px; position: relative; color: %s;
    background: %s radial-gradient(rgba(246, 241, 234, .22) 1.4px, transparent 2px) 0 0 / 56px 56px;
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 34px;
  }
  .mark { display: flex; align-items: center; gap: 30px; }
  .mark svg { width: 132px; height: 132px; display: block; }
  .word { font-size: 112px; font-weight: 700; letter-spacing: -.04em; line-height: 1; }
  .chip { font-family: %s; font-size: 84px; font-weight: 600; letter-spacing: 0; line-height: 1;
    padding: 8px 20px 12px; color: %s; background: %s; border: 4px solid %s; box-shadow: 9px 9px 0 %s; }
  .tag { font-size: 30px; color: #cbc3b9; letter-spacing: -.01em; text-align: center; max-width: 900px; }
  .host { position: absolute; bottom: 46px; font-family: %s; font-size: 22px; color: #a39a91; letter-spacing: .04em; }
</style>
<div class="card">
  <div class="mark">%s<span class="word">Applied</span><span class="chip">PQC</span></div>
  <div class="tag">%s</div>
  <div class="host">%s</div>
</div>
""" % (FONT, CREAM, INK, MONO, INK, CHIP, CREAM, CREAM, MONO,
       lattice("transparent", CREAM, TEAL).replace("\n", ""), TAGLINE, SITE)


def icon_html(px):
    """The SVG icon at a fixed pixel size, for the raster fallbacks."""
    return ('<!doctype html><meta charset="utf-8">'
            '<style>*{margin:0}body{width:%dpx;height:%dpx;overflow:hidden}'
            'svg{display:block;width:%dpx;height:%dpx}</style>%s'
            % (px, px, px, px, FAVICON))


def main():
    os.makedirs(STATIC, exist_ok=True)
    with open(os.path.join(STATIC, "favicon.svg"), "w") as f:
        f.write(FAVICON)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise SystemExit("favicon.svg written. Install playwright for the "
                         "raster assets: pip install playwright && "
                         "playwright install chromium")

    jobs = [("og.png", og_html(), 1200, 630),
            ("icon-180.png", icon_html(180), 180, 180),
            ("icon-512.png", icon_html(512), 512, 512)]
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name, html, w, h in jobs:
            page = browser.new_page(viewport={"width": w, "height": h},
                                    device_scale_factor=1)
            page.set_content(html)
            page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(STATIC, name))
            print("wrote static/%s (%dx%d)" % (name, w, h))
        browser.close()


if __name__ == "__main__":
    main()
