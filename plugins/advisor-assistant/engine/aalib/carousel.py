"""Instagram slides (1080x1350) and story frames (1080x1920) in the agency's brand, from a JSON spec.

{"format": "post" or "story", "slides": [
  {"type": "cover", "kicker": "Planning guide", "title": "...", "subtitle": "...", "image": "optional/photo.jpg"},
  {"type": "point", "number": 1, "title": "...", "body": "...", "image": "optional"},
  {"type": "cta", "kicker": "optional", "title": "...", "body": "..."}]}
Image paths are relative to the spec file.
"""
import html, os

from . import UserError, browser, profile, theme

SIZE = {"post": (1080, 1350), "story": (1080, 1920)}
CSS = """*{box-sizing:border-box;margin:0;padding:0}
html,body{width:%dpx;height:%dpx;overflow:hidden}
body{font-family:var(--sans);color:var(--body);background:var(--ground);position:relative}
.frame{position:absolute;inset:0;padding:96px 96px 150px;display:flex;flex-direction:column;justify-content:flex-end}
.brand{position:absolute;left:96px;right:96px;top:96px}
.brand img{max-height:110px;max-width:420px;display:block}
.brand .wordmark{font:600 40px var(--heading);color:var(--ink)}
.kicker{font-size:32px;font-weight:500;color:var(--primary-deep);margin-bottom:26px}
h1,h2{font-family:var(--heading);font-weight:400;color:var(--ink);text-wrap:balance}
.cover h1{font-size:104px;line-height:1.05}
.point h2{font-size:94px;line-height:1.08}
.cta h2{font-size:92px;line-height:1.08}
p{font-size:44px;line-height:1.45;margin-top:34px;max-width:888px;text-wrap:pretty}
.num{position:absolute;left:96px;top:96px;width:120px;height:120px;border-radius:50%%;background:var(--wash);color:var(--primary-deep);font:400 62px/120px var(--heading);text-align:center}
.foot{position:absolute;left:96px;right:96px;bottom:64px;display:flex;justify-content:space-between;font-size:27px;color:var(--muted)}
.cta{background:var(--button)}
.cta,.cta h2,.cta .kicker,.cta .foot,.cta .wordmark{color:var(--on-button)}
.photo,.photo h1,.photo h2,.photo .kicker,.photo .foot,.photo .wordmark{color:#fff}
.bg,.shade{position:absolute;inset:0}
.bg{background-size:cover;background-position:center}
.shade{background:linear-gradient(180deg,rgba(0,0,0,.18) 0%%,rgba(0,0,0,.12) 35%%,rgba(0,0,0,.78) 100%%)}
"""


def esc(s):
    return html.escape(str(s or "")).replace("\n", "<br>")


def slide(p, s, i, n, base, size):
    kind = s.get("type", "point")
    if kind not in ("cover", "point", "cta"):
        raise UserError(f"Slide {i}: type must be cover, point or cta")
    if not s.get("title"):
        raise UserError(f"Slide {i} has no title")
    light, _ = theme.css_vars(p["brand"])
    bg, photo = "", s.get("image")
    if photo:
        f = photo if os.path.isabs(photo) else os.path.join(base, photo)
        if not os.path.exists(f):
            raise UserError(f"Slide {i}: can't find the photo {f}")
        bg = f'<div class="bg" style="background-image:url({theme.data_uri(f)})"></div><div class="shade"></div>'
    h = "h1" if kind == "cover" else "h2"
    top = ""
    if kind == "cover" and not photo:
        top = f'<div class="brand">{theme.logo_html(p)}</div>'
    elif kind == "point" and s.get("number") is not None:
        top = f'<div class="num">{esc(s["number"])}</div>'
    kick = f'<div class="kicker">{esc(s["kicker"])}</div>' if s.get("kicker") else ""
    text = s.get("subtitle") if kind == "cover" else s.get("body")
    count = f"<span>{i} of {n}</span>" if n > 1 else "<span></span>"
    return (f'<!doctype html><html><head><meta charset="utf-8">{theme.fonts_link(p["brand"]).replace("display=swap", "display=block")}'
            f'<style>:root{{{light}}}{CSS % size}</style></head><body class="{kind}{" photo" if photo else ""}">{bg}{top}'
            f'<div class="frame">{kick}<{h}>{esc(s["title"])}</{h}>{f"<p>{esc(text)}</p>" if text else ""}</div>'
            f'<div class="foot"><span>{esc(p["agency"]["instagram"] or p["agency"]["name"])}</span>{count}</div></body></html>')


def build(p, spec_file, out_dir, html_only=False):
    spec = profile.read_json(spec_file)
    fmt, slides = spec.get("format", "post"), spec.get("slides") or []
    if fmt not in SIZE:
        raise UserError("format must be post or story")
    if not 1 <= len(slides) <= 10:
        raise UserError("Use 1 to 10 slides")
    os.makedirs(out_dir, exist_ok=True)
    out, base = [], os.path.dirname(os.path.abspath(spec_file))
    for i, s in enumerate(slides, 1):
        page = os.path.abspath(os.path.join(out_dir, f"{i:02d}.html"))
        with open(page, "w", encoding="utf-8") as f:
            f.write(slide(p, s, i, len(slides), base, SIZE[fmt]))
        if html_only:
            out.append(page)
            continue
        out.append(browser.shot(page, page[:-5] + ".png", *SIZE[fmt]))
        os.remove(page)
    return out
