"""Move misplaced OVERLAP_SIMPLE flags to the first point of each glyph.

Usage: python3 scripts/fix_flags.py FONT.ttf [FONT.ttf ...]   (edits in place)

Iosevka 34.9.2 sets the overlap bit (0x40) on points after the first in about
1,200 glyphs. The OpenType spec allows it only on the first point, and browsers
(Chrome's OTS sanitizer) reject the whole font when it appears anywhere else.
Desktop systems ignore it. Point coordinates do not change, so hinting stays valid.
"""
import sys

from fontTools.ttLib import TTFont

OVERLAP = 0x40


def fix(path):
    font = TTFont(path)
    glyf = font["glyf"]
    fixed = 0
    for name in font.getGlyphOrder():
        g = glyf[name]
        if g.numberOfContours <= 0 or not any(f & OVERLAP for f in g.flags[1:]):
            continue
        g.flags[0] |= OVERLAP
        for i in range(1, len(g.flags)):
            g.flags[i] &= ~OVERLAP & 0xFF
        fixed += 1
    font.save(path)
    print(f"fix_flags: {fixed} glyphs in {path}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        fix(p)
