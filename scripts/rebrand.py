"""Rebrand the mirrored Framer template as "VANDLABS Car Demo".

usage: python3 rebrand.py DIR
DIR is either the repository root or a mirror output directory. Safe to re-run.
Run after finalize.py (build.sh does this automatically).
"""
import os, re, sys

ROOT = sys.argv[1]
BRAND = "VANDLABS"
TITLE_SUFFIX_OLD = "| CAR DEALERSHIP©"
TITLE_SUFFIX_NEW = "| VANDLABS Car Demo©"
DESC_OLD = "Professional Framer template for luxury car dealerships. Includes inventory CMS, financing pages, trade-in forms &amp; blog. Fully customizable &amp; easy to edit."
DESC_NEW = "VANDLABS car website demo: a luxury car dealership site with inventory, financing, trade-in forms &amp; blog."
DESC_OLD_RAW = DESC_OLD.replace("&amp;", "&")
DESC_NEW_RAW = DESC_NEW.replace("&amp;", "&")

# Footer credit "Made By Akem in Framer" -> "Made By VANDLABS" (the "in Framer" parts are dropped).
AKEM_ANCHOR = re.compile(r'<a([^>]*?)href="https://marketplace\.framer\.com/@akem-design/"[^>]*>Akem</a>')
IN_FRAMER_BLOCKS = re.compile(
    r'<div class="framer-(?:378651|nusm02)" data-framer-component-type="RichTextContainer"[^>]*>'
    r'<p[^>]*>(?:<!--\$-->)?(?:in|<a[^>]*framer\.link/akem-design[^>]*>Framer</a>)(?:<!--/\$-->)?</p></div>')

LOGO_SVG = "LCUDmxyBWmrlhmlsPufEPSMYtTg.svg"  # header wordmark, an outlined "CAR DEALERSHIP" SVG
LOGO_FONT = "V2SN6OQGC3Z2CCFHLOEJRJKQXUTOKEBX.woff2"  # Space Grotesk 500, the wordmark's font


def make_logo(root):
    """Re-draw the header wordmark as outlined "VANDLABS" in the same box, size and position."""
    try:
        from fontTools.ttLib import TTFont
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        from fontTools.pens.boundsPen import BoundsPen
    except ImportError:
        print("rebrand: fontTools not installed, header logo not redrawn")
        return
    svg_path = next((os.path.join(d, LOGO_SVG) for d, _, f in os.walk(root) if LOGO_SVG in f), None)
    font_path = next((os.path.join(d, LOGO_FONT) for d, _, f in os.walk(root) if LOGO_FONT in f), None)
    if not svg_path or not font_path:
        print("rebrand: logo or font file not found, header logo not redrawn")
        return
    font = TTFont(font_path)
    gs, cmap = font.getGlyphSet(), font.getBestCmap()
    bp = BoundsPen(gs)
    gs[cmap[ord("H")]].draw(bp)
    cap_height = bp.bounds[3]
    scale = 224 / cap_height          # original wordmark: cap height ~224 units, baseline at y=344
    x, pen = 88.5, SVGPathPen(gs)     # original wordmark starts at x=88.5
    for ch in BRAND:
        g = gs[cmap[ord(ch)]]
        g.draw(TransformPen(pen, (scale, 0, 0, -scale, x, 344)))
        x += g.width * scale
    d = pen.getCommands()
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="3274.667" height="624" version="1.0" '
           f'viewBox="0 0 2456 468"><path d="{d}"/></svg>')
    open(svg_path, "w", encoding="utf-8").write(svg)


def phrase_fix(s):
    """'Car Dealership' copy -> 'VANDLABS Dealerships' (e.g. "#1 Luxury Car Dealership in Washington")."""
    s = re.sub(r"\bCar Dealership(?:s?)\b", "VANDLABS Dealerships", s)
    return re.sub(r"\bcar dealership(?:s?)\b", "VANDLABS dealerships", s)


def sub_once(s, old, new, path):
    if old not in s:
        return s
    return s.replace(old, new)


def rewrite(path, fn):
    s = open(path, encoding="utf-8").read()
    t = fn(s)
    if t != s:
        open(path, "w", encoding="utf-8").write(t)
        return True
    return False


def html_fix(s):
    s = s.replace(DESC_OLD, DESC_NEW).replace(DESC_OLD_RAW, DESC_NEW_RAW)
    s = s.replace(TITLE_SUFFIX_OLD, TITLE_SUFFIX_NEW)
    s = AKEM_ANCHOR.sub(lambda m: f'<span{m.group(1)}>{BRAND}</span>', s)
    s = IN_FRAMER_BLOCKS.sub("", s)
    return phrase_fix(s.replace("CAR DEALERSHIP", BRAND))


def search_fix(s):
    s = s.replace('"Made By","Akem","in","Framer",', '"Made By",')
    return phrase_fix(s.replace("CAR DEALERSHIP", BRAND))


def module_fix(s):
    # Framer runtime re-renders the footer credit on hydration, so patch the module too.
    s = s.replace("children:`Akem`", f"children:`{BRAND}`")
    s = s.replace("href:`https://marketplace.framer.com/@akem-design/`", "href:`/`")
    s = s.replace("dir:`auto`,children:`in`", "dir:`auto`,children:``")
    s = s.replace("children:`Framer`})})})}),className:`framer-nusm02`", "children:``})})})}),className:`framer-nusm02`")
    s = s.replace("href:`https://framer.link/akem-design`", "href:`/`")
    s = s.replace(DESC_OLD_RAW, DESC_NEW_RAW)
    s = s.replace("CAR DEALERSHIP\\xa9", "VANDLABS Car Demo\\xa9")
    s = s.replace("| CAR DEALERSHIP©", TITLE_SUFFIX_NEW)
    return phrase_fix(s.replace("CAR DEALERSHIP", BRAND))


make_logo(ROOT)
changed = 0
for dp, _, names in os.walk(ROOT):
    if ".git" in dp.split(os.sep):
        continue
    for n in names:
        p = os.path.join(dp, n)
        if n.endswith(".html"):
            changed += rewrite(p, html_fix)
        elif n.startswith("searchIndex") and n.endswith(".json"):
            changed += rewrite(p, search_fix)
        elif n.endswith(".mjs") and "/sites/" in p.replace(os.sep, "/"):
            changed += rewrite(p, module_fix)
print(f"rebrand: {changed} files updated")
