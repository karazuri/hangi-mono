"""Write a self-contained specimen page for Hangi Mono.

Usage: python3 scripts/specimen.py DIST_DIR ORIGINAL_DIR [--bare]

DIST_DIR is the folder with ttf/. ORIGINAL_DIR holds Iosevka's unhinted TTFs
from before scripts/brush.py, used for the italic before/after rows. --bare leaves the page
background unset, for embedding the page somewhere that supplies its own.
"""
import base64
import html
import io
import os
import sys

from fontTools import subset
from fontTools.ttLib import TTFont

FOX = "The quick brown fox jumps over the lazy dog"
BRUSH = "abcdefghijklmnopqrstuvwxyz ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789"


def embed(path):
    """Subset to printable ASCII, keeping ligatures, and return a base64 WOFF2."""
    font = TTFont(path)
    glyf = font["glyf"]
    for name in font.getGlyphOrder():  # browsers reject Iosevka's misplaced overlap flags; see fix_flags.py
        g = glyf[name]
        if g.numberOfContours > 0:
            for i in range(1, len(g.flags)):
                g.flags[i] &= ~0x40 & 0xFF
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.flavor = "woff2"
    opts.name_IDs = ["*"]
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=list(range(0x20, 0x7F)) + [0xB7])
    sub.subset(font)
    buf = io.BytesIO()
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def face(family, path, weight, style):
    return (f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:{style};"
            f"src:url(data:font/woff2;base64,{embed(path)}) format('woff2')}}")


def main():
    dist, original = sys.argv[1], sys.argv[2]
    orig = lambda style: os.path.join(original, f"HangiMono-{style}.ttf")
    bare = "--bare" in sys.argv
    ttf = os.path.join(dist, "ttf")
    version = TTFont(os.path.join(ttf, "HangiMono-Regular.ttf"))["name"].getDebugName(5).split(";")[0].replace("Version ", "")
    faces = "".join([
        face("Hangi Mono", os.path.join(ttf, "HangiMono-Regular.ttf"), 400, "normal"),
        face("Hangi Mono", os.path.join(ttf, "HangiMono-Italic.ttf"), 400, "italic"),
        face("Hangi Mono", os.path.join(ttf, "HangiMono-Bold.ttf"), 700, "normal"),
        face("Hangi Mono", os.path.join(ttf, "HangiMono-BoldItalic.ttf"), 700, "italic"),
        face("Iosevka Original", orig("Italic"), 400, "italic"),
    ])
    body_bg = "" if bare else "body { background:#14141B; padding:24px 16px; }"
    code = (
        '<span class="c">// The quick brown fox jumps over the lazy dog</span>\n'
        '<span class="k">const</span> <span class="v">fox</span> <span class="o">=</span> '
        '<span class="p">{</span> <span class="fl">jumps</span><span class="p">:</span> <span class="cn">true</span>'
        '<span class="p">,</span> <span class="fl">over</span><span class="p">:</span> <span class="s">"the lazy dog"</span>'
        '<span class="p">,</span> <span class="fl">speed</span><span class="p">:</span> <span class="n">0x10</span> <span class="p">}</span>\n'
        '<span class="k">if</span> <span class="p">(</span><span class="v">fox</span><span class="p">.</span>'
        '<span class="fl">speed</span> <span class="o">&gt;=</span> <span class="n">10</span> <span class="o">&amp;&amp;</span> '
        '<span class="v">dog</span> <span class="o">!==</span> <span class="cn">null</span><span class="p">)</span> '
        '<span class="f">jump</span><span class="p">(</span><span class="p">(</span><span class="v">d</span><span class="p">)</span> '
        '<span class="o">=&gt;</span> <span class="v">d</span><span class="p">.</span><span class="fl">lazy</span><span class="p">)</span>\n'
        '<span class="v">fox</span> <span class="o">-&gt;</span> <span class="v">dog</span>  '
        '<span class="o">&lt;= == === != :: |&gt; &lt;- /* */ ..</span>'
    )
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hangi Mono specimen</title>
<style>
{faces}
:root {{ --bg0:#14141B; --bg:#1A1A22; --ui:#938FB0; --fg:#E2DCC5; --dim:#C8C093; --comment:#ABAAA4;
  --keyword:#C4A8F5; --func:#82A8E8; --string:#A3C97A; --number:#E08AA6; --constant:#F2A36B;
  --field:#E8C88A; --operator:#D6B77A; --punct:#9DAACC; --muted:#6c6a7e; }}
* {{ box-sizing:border-box; margin:0; }}
body {{ color:var(--fg); font-family:system-ui, sans-serif; }}
{body_bg}
main {{ max-width:1040px; margin:auto; display:grid; gap:14px; }}
.card {{ background:var(--bg); border-radius:12px; padding:20px; display:grid; gap:12px; overflow:hidden; }}
.label {{ display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap; color:var(--ui); font-size:13px; }}
.label b {{ color:var(--field); font-weight:600; }}
.mono {{ font-family:'Hangi Mono', monospace; }}
.row {{ display:grid; grid-template-columns:84px 1fr; gap:12px; align-items:baseline; }}
.row > span {{ color:var(--ui); font-size:12px; }}
.row p {{ font-size:clamp(14px, 2.6vw, 24px); line-height:1.3; }}
.code {{ background:var(--bg0); border-radius:8px; padding:14px 16px; font-size:13.5px; line-height:1.75; white-space:pre; overflow-x:auto; }}
.c {{ color:var(--comment); font-style:italic; }} .k {{ color:var(--keyword); font-weight:700; }} .f {{ color:var(--func); }}
.s {{ color:var(--string); }} .n {{ color:var(--number); }} .o {{ color:var(--operator); }} .p {{ color:var(--punct); }}
.fl {{ color:var(--field); }} .cn {{ color:var(--constant); }} .v {{ color:var(--fg); }}
.cmp {{ display:grid; gap:4px; background:var(--bg0); border-radius:8px; padding:12px 14px; }}
.cmp p {{ font-size:clamp(15px, 3.4vw, 30px); line-height:1.3; overflow-wrap:anywhere; }}
.cmp .before {{ font-family:'Iosevka Original', monospace; color:var(--muted); }}
.cmp small {{ color:var(--ui); font-size:11px; }}
.dots {{ font-size:clamp(28px, 6vw, 48px); letter-spacing:.08em; }}
@media (max-width:560px) {{ .row {{ grid-template-columns:1fr; gap:2px; }} }}
</style></head><body><main>

<section class="card mono">
  <div class="label"><span><b>Hangi Mono</b> {version}</span><span>Regular · Italic · Bold · Bold Italic</span></div>
  <div class="row"><span>Regular</span><p>{FOX}</p></div>
  <div class="row"><span>Italic</span><p style="font-style:italic;color:var(--comment)">{FOX}</p></div>
  <div class="row"><span>Bold</span><p style="font-weight:700;color:var(--keyword)">{FOX}</p></div>
  <div class="row"><span>Bold Italic</span><p style="font-weight:700;font-style:italic;color:var(--func)">{FOX}</p></div>
  <div class="row"><span>Caps</span><p style="color:var(--dim)">{FOX.upper()}</p></div>
  <div class="code">{code}</div>
</section>

<section class="card">
  <div class="label"><span><b>Hanko dots</b> square seals on i, j and punctuation. The 0 keeps its round moon.</span></div>
  <p class="mono dots">ij.:;!? 0O 1lI| äöü</p>
</section>

<section class="card">
  <div class="label"><span><b>Brush italic</b> every character that brush.py may change, before and after</span></div>
  <div class="cmp mono">
    <small>Iosevka italic, before brush.py</small><p class="before" style="font-style:italic">{html.escape(BRUSH)}</p>
    <small>Hangi Mono Italic</small><p style="font-style:italic">{html.escape(BRUSH)}</p>
  </div>
</section>
</main></body></html>
"""
    out = os.path.join(dist, "specimen.html")
    with open(out, "w") as fh:
        fh.write(page)
    print(f"specimen: {out}")


if __name__ == "__main__":
    main()
