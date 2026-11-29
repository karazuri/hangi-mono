"""Taper the stroke ends of letters and digits to a brush point.

Usage: python3 scripts/brush.py IN.ttf OUT.ttf

The script edits unhinted TrueType outlines. It finds the straight cut at the
free end of a curved stroke (c, s, the hooks of f, j, t and so on), moves both
corners of that cut to one point past the stroke end, and narrows the stroke
over the last ~2 stroke widths so it ends like a brush lifting off the paper.

Only the glyphs for BRUSH_CHARS and the outlines they are built from change. Point
counts stay the same, so Iosevka's ttfautohint control file still matches.
"""
import math
import sys

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

BRUSH_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
FLAT_HOOK_CHARS = "adfjtuJ"  # letters whose tails and hooks end in a flat cut

TAPER_SPAN = 2.2      # how far back along the stroke the narrowing starts, in stroke widths
TIP_LENGTH = 0.7      # how far the point extends past the old end, in stroke widths
FLAT_TIP_LENGTH = 0.35  # shorter on flat hooks, where a long point reads as a spur
SQUEEZE = 0.62        # how much of the stroke width is gone just before the tip


def stem_width(font):
    """Horizontal width of the I stem at mid height. Works for slanted stems too."""
    glyf = font["glyf"]
    coords, ends, flags = glyf[font.getBestCmap()[ord("I")]].getCoordinates(glyf)
    xs, start, y = [], 0, 350
    for end in ends:
        pts = [(coords[i], flags[i] & 1) for i in range(start, end + 1)]
        start = end + 1
        for (a, aon), (b, bon) in zip(pts, pts[1:] + pts[:1]):
            if aon and bon and min(a[1], b[1]) < y < max(a[1], b[1]):
                xs.append(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
    xs.sort()
    return xs[-1] - xs[0]


def segments(points):
    """Split one contour into (start, end, control_or_None) segments, adding implied on-curve points."""
    pts = []
    n = len(points)
    for i in range(n):
        p, on = points[i]
        q, qon = points[(i + 1) % n]
        pts.append((p, on))
        if not on and not qon:
            pts.append((((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), True))
    while not pts[0][1]:
        pts.append(pts.pop(0))
    segs, i, n = [], 0, len(pts)
    while i < n:
        p = pts[i][0]
        q, qon = pts[(i + 1) % n]
        if qon:
            segs.append((p, q, None))
            i += 1
        else:
            segs.append((p, pts[(i + 2) % n][0], q))
            i += 2
    return segs


def signed_area(points):
    pts = [p for p, _ in points]
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) / 2


def unit(v):
    length = math.hypot(*v) or 1
    return v[0] / length, v[1] / length


def side_ok(seg, beyond, corner, dx, dy, t, into):
    """Whether one side of a cut looks like the edge of a stroke that ends there.

    The edge must meet the cut at close to a right angle, and must be a curve or a
    short straight run (under 1.25 stroke widths) that bends into a curve. Stem
    feet, bar ends and serifs continue into long straight edges or corners instead.
    """
    start, end, ctrl = seg
    if ctrl is not None:
        tangent = (corner[0] - ctrl[0], corner[1] - ctrl[1]) if into else (ctrl[0] - corner[0], ctrl[1] - corner[1])
    else:
        if math.dist(start, end) > 1.25 * t or beyond[2] is None:
            return False
        tangent = (end[0] - start[0], end[1] - start[1])
    u = unit(tangent)
    return abs(u[0] * dx + u[1] * dy) < 0.5


def find_tips(contours, t, allow_flat):
    """Return (corner_a, corner_b, apex) for each hook end in the glyph.

    A stroke end is a straight cut about one stroke wide whose two sides pass
    side_ok. Straight pieces inside a curve, like the sides of a bold o, continue
    the curve smoothly and fail that test. With allow_flat, the
    vertical cut at the end of a flat hook (f, j, t and others) counts too.
    """
    tips = []
    for points in contours:
        if len(points) < 4:
            continue
        orient = 1 if signed_area(points) > 0 else -1
        segs = segments(points)
        n = len(segs)
        for i, (a, b, ctrl) in enumerate(segs):
            if ctrl:
                continue
            length = math.dist(a, b)
            if not 0.8 * t <= length <= 1.15 * t:
                continue
            dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
            prev, nxt = segs[i - 1], segs[(i + 1) % n]
            stroke_end = side_ok(prev, segs[i - 2], a, dx, dy, t, into=True) and \
                side_ok(nxt, segs[(i + 2) % n], b, dx, dy, t, into=False)
            # a flat hook: horizontal edges on both sides of a vertical cut, and at least one
            # of them bends into a curve. Crossbar and serif ends only meet straight corners.
            flat_end = (
                allow_flat
                and prev[2] is None and nxt[2] is None
                and abs(a[0] - b[0]) < 0.2 * length
                and abs(prev[0][1] - prev[1][1]) < 2 and abs(nxt[0][1] - nxt[1][1]) < 2
                and (segs[i - 2][2] is not None or segs[(i + 2) % n][2] is not None)
            )
            if not (stroke_end or flat_end):
                continue
            nx, ny = dy * orient, -dx * orient          # points out of the stroke end
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            k = (TIP_LENGTH if stroke_end else FLAT_TIP_LENGTH) * t
            tips.append((a, b, (mx + nx * k, my + ny * k)))
    return tips


def taper(contours, tips, t):
    span = TAPER_SPAN * t
    for a, b, apex in tips:
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        nx, ny = apex[0] - mx, apex[1] - my
        nl = math.hypot(nx, ny)
        nx, ny = nx / nl, ny / nl
        lx, ly = -ny, nx
        for points in contours:
            for i, (p, on) in enumerate(points):
                if p == a or p == b:
                    points[i] = (apex, on)
                    continue
                rx, ry = p[0] - mx, p[1] - my
                along, lat = rx * nx + ry * ny, rx * lx + ry * ly
                if -span <= along <= 0.05 * t and abs(lat) <= 0.75 * t:
                    squeeze = SQUEEZE * (1 + along / span) ** 1.4
                    nlat = lat * (1 - squeeze)
                    points[i] = ((mx + along * nx + nlat * lx, my + along * ny + nlat * ly), on)


def simple_glyphs(glyf, name, seen):
    """Yield the simple glyphs a glyph is drawn from, following composites."""
    if name in seen:
        return
    seen.add(name)
    g = glyf[name]
    if g.isComposite():
        for comp in g.components:
            yield from simple_glyphs(glyf, comp.glyphName, seen)
    elif g.numberOfContours > 0:
        yield name


def brush(font):
    glyf, hmtx = font["glyf"], font["hmtx"]
    cmap = font.getBestCmap()
    t = stem_width(font)
    seen, report = set(), {}
    for ch in BRUSH_CHARS:
        if ord(ch) not in cmap:
            continue
        for name in simple_glyphs(glyf, cmap[ord(ch)], seen):
            allow_flat = ch in FLAT_HOOK_CHARS
            g = glyf[name]
            coords, ends = list(g.coordinates), g.endPtsOfContours
            flags = g.flags
            contours, start = [], 0
            for end in ends:
                contours.append([(tuple(coords[i]), bool(flags[i] & 1)) for i in range(start, end + 1)])
                start = end + 1
            tips = find_tips(contours, t, allow_flat)
            if not tips:
                continue
            taper(contours, tips, t)
            g.coordinates = GlyphCoordinates([(round(x), round(y)) for c in contours for (x, y), _ in c])
            g.recalcBounds(glyf)
            hmtx[name] = (hmtx[name][0], g.xMin)
            report[name] = len(tips)
    return t, report


def main():
    src, dst = sys.argv[1], sys.argv[2]
    font = TTFont(src)
    t, report = brush(font)
    font.save(dst)
    total = sum(report.values())
    print(f"brush: {total} hook ends in {len(report)} glyphs (stem {t:.0f} units) -> {dst}")
    print("  " + " ".join(f"{n}:{c}" for n, c in sorted(report.items())))


if __name__ == "__main__":
    main()
