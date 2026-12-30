"""One agency's brand colors and fonts, turned into a full palette that stays readable whatever they pick."""
import base64, mimetypes, os, re
from urllib.parse import quote_plus

from . import UserError, home


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexa(c):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(x))) for x in c)


def mix(a, b, t):
    return hexa(x + (y - x) * t for x, y in zip(rgb(a), rgb(b)))


def lum(h):
    v = [(x / 255 / 12.92) if x / 255 <= .03928 else ((x / 255 + .055) / 1.055) ** 2.4 for x in rgb(h)]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + .05) / (lo + .05)


def readable(color, on, ratio=4.6):
    """The closest shade of `color` that can be read as text on `on`."""
    toward = "#000000" if lum(on) > .3 else "#FFFFFF"
    for i in range(0, 41):
        c = mix(color, toward, i / 40)
        if contrast(c, on) >= ratio:
            return c
    return toward


def palette(brand):
    c = brand["colors"]
    pri, ink, bg = c["primary"], c["ink"], c["background"]
    acc = c.get("accent") or pri
    ink = readable(ink, bg, 7)
    dark = "#151716"
    wash = mix(bg, pri, .09)
    d_wash = mix(dark, pri, .16)
    deep = readable(readable(pri, bg), wash)
    d_deep = readable(readable(pri, dark), d_wash)
    return {
        "ground": bg, "paper": mix(bg, ink, .035), "ink": ink, "body": readable(mix(ink, bg, .2), mix(bg, ink, .035)),
        "muted": readable(mix(ink, bg, .42), mix(bg, ink, .035)), "primary": pri, "primary-light": mix(bg, pri, .38), "primary-deep": deep,
        "wash": wash, "rule": mix(bg, ink, .13), "accent": acc, "accent-deep": readable(acc, bg),
        "button": deep, "on-button": "#FFFFFF" if contrast("#FFFFFF", deep) >= 4.5 else "#111111",
        "alert": readable("#9A5B1E", "#FBF3E6"), "alert-wash": "#FBF3E6",
        "d-ground": dark, "d-paper": mix(dark, "#FFFFFF", .05), "d-ink": "#EEEFEE", "d-body": "#C8CBCA", "d-muted": "#9BA09E",
        "d-primary-light": mix(dark, pri, .42), "d-primary-deep": d_deep, "d-wash": d_wash, "d-rule": mix(dark, "#FFFFFF", .13)}


SERIFS = ("lora", "garamond", "playfair", "cormorant", "baskerville", "merriweather", "bodoni", "crimson", "spectral",
          "fraunces", "dm serif", "marcellus", "cinzel", "gilda", "prata", "newsreader", "source serif", "serif")


def stack(font):
    f = re.sub(r"[^\w \-]", "", font).strip()
    low = f.lower()
    serif = any(s in low for s in SERIFS) and "sans" not in low
    return f'"{f}",' + ('Georgia,"Times New Roman",serif' if serif else 'system-ui,"Helvetica Neue",Arial,sans-serif')


def fonts_link(brand):
    """Google Fonts link. A font Google doesn't carry simply falls back to the system font."""
    fam = []
    for f, w in ((brand["fonts"]["heading"], "ital,wght@0,400;0,600;1,400"), (brand["fonts"]["body"], "wght@400;500;600")):
        name = re.sub(r"[^\w \-]", "", f).strip()
        if name and not any(name in x for x in fam):
            fam.append(f"family={quote_plus(name)}:{w}")
    # Google rejects the whole request if one family lacks an italic, so each family gets its own link.
    return "\n".join(f'<link href="https://fonts.googleapis.com/css2?{f}&amp;display=swap" rel="stylesheet">' for f in fam) + (
        "\n" + "\n".join(f'<link href="https://fonts.googleapis.com/css2?{f.split(":")[0]}&amp;display=swap" rel="stylesheet">' for f in fam))


def css_vars(brand):
    t = palette(brand)
    light = ";".join(f"--{k}:{v}" for k, v in t.items() if not k.startswith("d-"))
    fonts = f'--heading:{stack(brand["fonts"]["heading"])};--sans:{stack(brand["fonts"]["body"])}'
    radius = "10px" if brand.get("corners") == "soft" else "0px"
    dark = ";".join(f"--{k[2:]}:{v}" for k, v in t.items() if k.startswith("d-")) + \
        f";--button:{t['d-primary-deep']};--on-button:#111111;--alert:#E0B377;--alert-wash:#2B2418"
    return light + ";" + fonts + f";--radius:{radius}", dark


def file(brand, which="logo"):
    f = brand.get(which)
    if not f:
        return None
    f = f if os.path.isabs(f) else os.path.join(home(), f)
    if not os.path.exists(f):
        raise UserError(f"Can't find the {which} at {f}. Fix brand.{which} in the profile.")
    return f


def data_uri(f):
    mime = mimetypes.guess_type(f)[0] or "image/png"
    with open(f, "rb") as fh:
        return f"data:{mime};base64," + base64.b64encode(fh.read()).decode()


def logo_html(p, cls="logo", height=None):
    """The logo, or the agency's name set in its heading font when there's no logo file."""
    f = file(p["brand"])
    style = f' style="height:{height}px"' if height else ""
    name = p["agency"]["name"].replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
    return f'<img class="{cls}"{style} src="{data_uri(f)}" alt="{name}">' if f else f'<span class="{cls} wordmark">{name}</span>'
