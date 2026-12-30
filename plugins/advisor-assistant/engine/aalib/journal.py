"""The agency's journal: a small blog on its own Netlify site, for agencies whose website has no blog editor.

The live site is the only copy that counts. /journal.json on it holds every post, so each publish reads what's live,
changes one thing and rebuilds every page. Nothing depends on the computer that wrote last week's post.
"""
import hashlib, html, json, os, re, shutil, urllib.error, urllib.request
from datetime import date, datetime, timedelta
from email.utils import format_datetime
from urllib.parse import urlparse

from . import UserError, photo, profile, publish, theme

SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RESERVED = {"images", "fonts", "feed", "journal", "index", "404"}
FIELDS = ("title", "slug", "description", "author", "category", "image", "image_alt", "image_credit", "seo_title")
TOO_LATE = timedelta(days=3)   # an approved post this overdue may be out of date, so ask again
esc = lambda s: html.escape(str(s or ""), quote=True)


# --- the post file: a few "name: value" lines between --- marks, then Markdown

def slugify(title):
    return re.sub(r"-{2,}", "-", re.sub(r"[^a-z0-9]+", "-", title.lower().replace("'", "").replace("’", ""))).strip("-")[:70].strip("-")


def quotes(s):
    """Straight quotes to printed ones."""
    s = re.sub(r"(^|[\s(\[\u2014\u201c*_])'(?=\S)", "\\1\u2018", re.sub(r"(^|[\s(\[\u2014'*_])\"(?=\S)", "\\1\u201c", s))
    return re.sub(r"\u2018(?=\d0s)", "\u2019", s.replace("'", "\u2019").replace('"', "\u201d"))


def link(url):
    if not re.match(r"(https?://|mailto:|/|#)", url):
        raise UserError(f"The link '{url}' should start with https://")
    return url


def inline(text):
    links = []

    def hold(m):
        links.append((m.group(1), link(html.unescape(m.group(2)))))
        return f"\0{len(links) - 1}\0"
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", hold, html.escape(text, quote=False))
    t = quotes(t)
    style = lambda s: re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])|(?<!\w)_([^_\n]+)_(?!\w)", lambda m: f"<em>{m.group(1) or m.group(2)}</em>",
                             re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s))
    return re.sub("\0(\\d+)\0", lambda m: f'<a href="{esc(links[int(m.group(1))][1])}">{style(quotes(links[int(m.group(1))][0]))}</a>', style(t))


def markdown(text, picture):
    """The parts of Markdown a blog post needs. Anything else, HTML included, shows up as plain text."""
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()):
        lines = [x.rstrip() for x in block.strip("\n").split("\n")]
        while lines:
            first = lines[0].strip()
            head, pic = re.match(r"(#{1,4})\s+(.*)", first), re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", first)
            if head:
                n = 2 if len(head.group(1)) < 3 else 3
                out.append(f"<h{n}>{inline(head.group(2))}</h{n}>"); lines.pop(0)
            elif pic:
                out.append(f'<figure><img src="{esc(picture(pic.group(2)))}" alt="{esc(pic.group(1))}" loading="lazy"></figure>'); lines.pop(0)
            elif re.fullmatch(r"(-{3,}|\*{3,})", first):
                out.append("<hr>"); lines.pop(0)
            else:
                kind = next((k for k, pat in (("ul", r"[-*•]\s+"), ("ol", r"\d+[.)]\s+"), ("quote", r">\s?")) if re.match(pat, first)), "p")
                pat = {"ul": r"[-*•]\s+", "ol": r"\d+[.)]\s+", "quote": r">\s?"}.get(kind)
                run = []
                while lines and not re.match(r"#{1,4}\s|!\[", lines[0].strip()) and (kind == "p" or re.match(pat, lines[0].strip()) or (run and lines[0].startswith("  "))):
                    x = lines.pop(0).strip()
                    if pat and re.match(pat, x):
                        run.append(re.sub(pat, "", x, count=1))
                    elif kind in ("ul", "ol"):
                        run[-1] += " " + x
                    else:
                        run.append(x)
                if kind in ("ul", "ol"):
                    out.append(f"<{kind}>" + "".join(f"<li>{inline(x)}</li>" for x in run) + f"</{kind}>")
                else:
                    body = f"<p>{inline(' '.join(run))}</p>"
                    out.append(f"<blockquote>{body}</blockquote>" if kind == "quote" else body)
    return "\n".join(out)


def own_site(p, url):
    host = lambda u: re.sub(r"^www\.", "", urlparse(u).netloc.lower())
    return url.startswith("https://") and host(url) == host(p["agency"]["website"] or "") != ""


def read(p, file):
    """(post, {web path: photo bytes}). Lists everything wrong at once."""
    file = os.path.abspath(os.path.expanduser(file))
    if not os.path.isfile(file):
        raise UserError(f"Can't find {file}")
    with open(file, encoding="utf-8") as f:
        m = re.match(r"\s*---\n(.*?)\n---\n(.*)", f.read().replace("\r\n", "\n"), re.S)
    if not m:
        raise UserError("The post should start with a --- line, then title: and description:, then another --- line")
    given = {k.strip().lower(): re.sub(r'^"(.*)"$', r"\1", v.strip()) for k, _, v in (x.partition(":") for x in m.group(1).split("\n")) if k.strip()}
    post, bad, files = {k: given.get(k, "") for k in FIELDS}, [], {}
    bad += [f"'{k}' isn't something a post has (use {', '.join(FIELDS)})" for k in given if k not in FIELDS]
    post["slug"] = post["slug"] or slugify(post["title"])

    def picture(src):
        if own_site(p, src):
            return src   # already on the agency's own website
        if "://" in src:
            raise UserError(f"The photo {src} is on someone else's website. Use a file, or one from {p['agency']['website'] or 'your own website'}.")
        data, kind = photo.clean(os.path.join(os.path.dirname(file), os.path.expanduser(src)))
        path = f"/images/{post['slug']}-{hashlib.sha1(data).hexdigest()[:8]}.{kind}"
        files[path] = data
        return path

    def attempt(fn):
        try:
            return fn()
        except UserError as e:
            bad.append(str(e))
            return ""
    for k in ("title", "description", "image_alt", "image_credit", "seo_title"):
        post[k] = quotes(post[k])
    body = m.group(2).strip()
    post["body"] = re.sub(r"^(\s*!\[[^\]]*\]\()([^)]+)(\)\s*)$", lambda x: x.group(1) + attempt(lambda: picture(x.group(2).strip())) + x.group(3), body, flags=re.M)
    if post["image"]:
        post["image"] = attempt(lambda: picture(given["image"]))
        if not post["image_alt"]:
            bad.append("image_alt is missing: say in a few words what the photo shows, for people who can't see it")
    if not post["title"]:
        bad.append("title is missing")
    if not post["description"]:
        bad.append("description is missing: one or two sentences for Google and the front page")
    elif len(post["description"]) > 200:
        bad.append(f"description is {len(post['description'])} characters. Keep it under 155 if you can, 200 at most.")
    if post["title"] and (not SLUG.match(post["slug"]) or post["slug"] in RESERVED):
        bad.append(f"slug '{post['slug']}' can't be a web address. Use lowercase words joined by hyphens.")
    if len(body.split()) < 80:
        bad.append("the post is under 80 words")
    left = sorted(set(re.findall(r"\[(?:MISSING|PHOTO|CHECK|TODO|LINK)[^\]]*\]?|\bTODO\b|\bTKTK\b", "\n".join([body, *(post[k] for k in FIELDS)]))))
    if left:
        bad.append("still to fill in: " + ", ".join(left))
    if not bad:
        attempt(lambda: markdown(post["body"], lambda s: s))
    if bad:
        raise UserError("This post isn't ready:\n- " + "\n- ".join(bad))
    return post, files


# --- the pages

CSS = """*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--ground);color:var(--body);font:400 17px/1.65 var(--sans);-webkit-font-smoothing:antialiased;overflow-wrap:break-word}
img{display:block;max-width:100%}a{color:inherit;text-underline-offset:.18em}
:focus-visible{outline:2px solid var(--primary-deep);outline-offset:3px}
.wrap{max-width:1240px;margin:0 auto;padding:0 clamp(18px,3vw,36px)}
.top{border-bottom:1px solid var(--rule)}.top .wrap{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:72px}
.top a{text-decoration:none}img.logo{height:34px;width:auto}.wordmark{font:400 25px/1 var(--heading);color:var(--primary-deep)}
.pill{display:inline-block;background:var(--act);color:var(--on-act);border-radius:99px;padding:11px 22px;font-size:14px;line-height:1.3;font-weight:500;text-decoration:none;white-space:nowrap}
.pill:hover{filter:brightness(1.12)}
h1,h2,h3{font-family:var(--heading);font-weight:400;color:var(--ink);margin:0;text-wrap:balance}
.meta{font-size:14px;line-height:1.5;color:var(--muted);margin:0}
.front{padding:clamp(28px,5vw,64px) 0 clamp(28px,4vw,48px)}
.front h1{font-size:clamp(60px,11vw,148px);line-height:.92;letter-spacing:-.025em}
.front p{max-width:34em;margin:18px 0 0;font-size:18px}
.lead{display:grid;grid-template-columns:5fr 7fr;gap:clamp(20px,4vw,56px);align-items:center;border-top:3px solid var(--ink);padding:18px 0 clamp(40px,6vw,80px)}
.lead h2{font-size:clamp(38px,5.2vw,72px);line-height:.98;letter-spacing:-.02em;margin:10px 0 16px}
.shot{overflow:hidden;background:var(--wash);border-radius:var(--radius)}.shot img{width:100%;height:100%;object-fit:cover;object-position:50% 25%}
.lead .shot{aspect-ratio:4/3}.lead a,.card a{text-decoration:none}.lead a:hover h2,.card a:hover h3{color:var(--primary-deep)}
.more{border-top:1px solid var(--rule);padding:28px 0 clamp(48px,7vw,96px)}.more>h2{font-size:32px;line-height:1.1;margin-bottom:22px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:40px clamp(18px,2.4vw,32px)}
.card .shot{aspect-ratio:4/3;margin-bottom:14px}.card h3{font-size:29px;line-height:1.08;letter-spacing:-.01em;margin:6px 0 8px}.card p{margin:0}.card .say{font-size:16px;line-height:1.55}
.post header{padding:clamp(24px,4vw,52px) 0 clamp(28px,4vw,56px);max-width:980px}
.post header.pic{display:grid;grid-template-columns:1fr 1fr;gap:clamp(24px,4vw,56px);align-items:center;max-width:none}
.post h1{font-size:clamp(44px,6.6vw,92px);line-height:.95;letter-spacing:-.025em;margin:12px 0 20px}
.deck{font-size:clamp(19px,1.9vw,23px);line-height:1.45;max-width:32em;margin:0 0 18px;color:var(--ink)}
.hero{margin:0}.hero .shot{aspect-ratio:1}.hero figcaption,.text figcaption{font-size:14px;color:var(--muted);margin-top:8px}
.text{max-width:37em;margin:0 auto;font-size:18px}.text>*{margin:0 0 1.15em}.text h2{font-size:clamp(30px,3.4vw,42px);line-height:1.06;letter-spacing:-.01em;margin:1.35em 0 .5em}
.text h3{font:600 18px/1.4 var(--sans);margin:1.6em 0 .3em}.text a{color:var(--primary-deep)}.text ul,.text ol{padding-left:1.25em}.text li{margin:0 0 .45em}
.text figure img{margin:0 auto;max-height:620px;border-radius:var(--radius)}.text hr{border:0;border-top:1px solid var(--rule);margin:2.4em 0}
.text blockquote{margin:1.7em 0;padding:0}.text blockquote p{font:400 clamp(27px,3.2vw,38px)/1.16 var(--heading);color:var(--primary-deep);margin:0;text-wrap:balance}
.ask{background:var(--wash);border-radius:var(--radius);margin:clamp(40px,6vw,80px) 0;padding:clamp(32px,5vw,64px) 24px;text-align:center}
.ask h2{font-size:clamp(34px,4.6vw,60px);line-height:1;letter-spacing:-.02em;margin:0 auto 22px;max-width:16em}
.foot{background:var(--block);color:var(--on-block);margin-top:24px}.foot .wrap{display:flex;flex-wrap:wrap;gap:18px 40px;justify-content:space-between;align-items:end;padding-top:36px;padding-bottom:36px}
.foot b{font:400 clamp(36px,5vw,64px)/1 var(--heading);display:block}.foot nav{display:flex;flex-wrap:wrap;gap:6px 24px;font-size:15px}.foot a{text-decoration:none}.foot a:hover{text-decoration:underline}
.notice{background:var(--ink);color:var(--ground);text-align:center;font-size:14px;line-height:1.45;padding:9px 18px}
@media(max-width:760px){.lead{grid-template-columns:1fr;gap:18px}.lead .shot{order:-1}.post header.pic{grid-template-columns:1fr}.hero .shot{aspect-ratio:4/3}.top .wrap{min-height:62px}.pill{padding:10px 17px}.text{font-size:17px}}"""


def nice(day):
    d = date.fromisoformat(day)
    return f"{d:%B} {d.day}, {d.year}"


def fonts(p):
    """(css, link tags, files) An agency's own font files win over the Google Fonts of the same name."""
    b, css, files = p["brand"], "", {}
    names = dict(b["fonts"])
    for which, f in (b.get("font_files") or {}).items():
        f = f if os.path.isabs(f) else profile.path(f)
        ext = os.path.splitext(f)[1].lower()
        if which not in names or ext not in (".woff2", ".woff", ".ttf", ".otf") or not os.path.isfile(f):
            raise UserError(f"brand.font_files.{which}: I can't use {f}. It should be the heading or body font, as a .woff2 file.")
        files[f"/fonts/{which}{ext}"] = open(f, "rb").read()
        css += f'@font-face{{font-family:"{re.sub(chr(34), "", names[which])}";src:url("ROOT/fonts/{which}{ext}");font-display:swap}}'
        names[which] = ""
    return css, theme.fonts_link(dict(b, fonts=names)), files


def render(p, posts, base="", local=False, notice=""):
    """Every page on the site: {web path: bytes}. `posts` newest first."""
    a, c, pal = p["agency"], p["content"], theme.palette(p["brand"])
    name, title, tail = a["name"], c["journal_name"], "index.html" if local else ""
    light, _ = theme.css_vars(p["brand"])
    act = pal["accent-deep"]
    on = lambda bg: "#FFFFFF" if theme.contrast("#FFFFFF", bg) >= 4.5 else "#111111"
    face, links, files = fonts(p)
    main_site, ask = a["website"], c["cta_url"] or a["website"]
    logo = theme.logo_html(p)

    def src(path, root):
        return path if "://" in path else root + path

    def page(head_title, desc, inner, root, path="", post=None, index=True):
        url = f"{base}/{path}"
        tags = "" if index and not notice else '<meta name="robots" content="noindex">'
        if base:
            tags += f'<link rel="canonical" href="{esc(url)}"><meta property="og:url" content="{esc(url)}">'
            if post and post["image"]:
                tags += f'<meta property="og:image" content="{esc(src(post["image"], base))}"><meta name="twitter:card" content="summary_large_image">'
        if post:
            ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": post["title"], "description": post["description"],
                  "datePublished": post["date"], "dateModified": post.get("updated") or post["date"],
                  "author": {"@type": "Person" if post["author"] else "Organization", "name": post["author"] or name}, "publisher": {"@type": "Organization", "name": name}}
            if base:
                ld["mainEntityOfPage"] = url
            tags += '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c") + "</script>"
        nav = "".join(f'<a href="{esc(u)}">{esc(t)}</a>' for t, u in ((title, f"{root}/{tail}"), (f"{a['short_name']} website", main_site), (c["cta_text"], c["cta_url"])) if u)
        return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(head_title)}</title>'
                f'<meta name="description" content="{esc(desc)}"><meta property="og:title" content="{esc(head_title)}"><meta property="og:description" content="{esc(desc)}">'
                f'<meta property="og:site_name" content="{esc(name)}"><meta property="og:type" content="{"article" if post else "website"}">{tags}'
                f'<link rel="alternate" type="application/rss+xml" title="{esc(name)}: {esc(title)}" href="{root}/feed.xml">{links}'
                f'<style>{face.replace("ROOT", root)}:root{{{light};--act:{act};--on-act:{on(act)};--block:{pal["primary-deep"]};--on-block:{on(pal["primary-deep"])}}}{CSS}</style></head><body>'
                + (f'<div class="notice">{esc(notice)}</div>' if notice else "")
                + f'<div class="top"><div class="wrap"><a href="{esc(main_site or root + "/" + tail)}" aria-label="{esc(name)}">{logo}</a>'
                + (f'<a class="pill" href="{esc(ask)}">{esc(c["cta_text"])}</a>' if ask else "") + f'</div></div><main class="wrap">{inner}</main>'
                f'<footer class="foot"><div class="wrap"><b>{esc(a["short_name"])}</b><nav>{nav}</nav></div></footer></body></html>').encode("utf-8")

    def meta(x):
        return " · ".join(esc(v) for v in (x["category"], nice(x["date"])) if v)

    def shot(x, root, eager=False):
        return f'<div class="shot"><img src="{esc(src(x["image"], root))}" alt="{esc(x["image_alt"])}"{"" if eager else " loading=" + chr(34) + "lazy" + chr(34)}></div>' if x["image"] else ""

    def card(x, root):
        return (f'<article class="card"><a href="{root}/{x["slug"]}/{tail}">{shot(x, root)}<p class="meta">{meta(x)}</p><h3>{esc(x["title"])}</h3>'
                f'<p class="say">{esc(x["description"])}</p></a></article>')

    front = f'<div class="front"><h1>{esc(title)}</h1>' + (f'<p>{esc(c["journal_intro"])}</p>' if c["journal_intro"] else "") + "</div>"
    if posts:
        x = posts[0]
        front += (f'<a class="lead" style="text-decoration:none" href="./{x["slug"]}/{tail}"><div><p class="meta">{meta(x)}</p><h2>{esc(x["title"])}</h2>'
                  f'<p>{esc(x["description"])}</p></div>{shot(x, ".", True)}</a>')
        if posts[1:]:
            front += '<section class="more"><h2>Earlier</h2><div class="cards">' + "".join(card(y, ".") for y in posts[1:]) + "</div></section>"
    else:
        front += '<div class="more"><p>The first story is on its way.</p></div>'
    out = dict(files)
    out["/index.html"] = page(f"{title} | {name}", c["journal_intro"] or f"Stories and travel advice from {name}", front, ".")
    for i, x in enumerate(posts):
        by = " · ".join(v for v in (f"By {esc(x['author'])}" if x["author"] else "", f"Updated {nice(x['updated'])}" if x.get("updated") else "") if v)
        hero = (f'<figure class="hero">{shot(x, "..", True)}' + (f'<figcaption>{esc(x["image_credit"])}</figcaption>' if x["image_credit"] else "") + "</figure>") if x["image"] else ""
        others = (posts[i + 1:] + posts[:i])[:3]
        inner = (f'<article class="post"><header{" class=pic" if hero else ""}><div><p class="meta">{meta(x)}</p><h1>{esc(x["title"])}</h1><p class="deck">{esc(x["description"])}</p>'
                 + (f'<p class="meta">{by}</p>' if by else "") + f'</div>{hero}</header><div class="text">{markdown(x["body"], lambda s: src(s, ".."))}</div></article>'
                 + (f'<section class="ask"><h2>{esc(c["cta_line"])}</h2><a class="pill" href="{esc(ask)}">{esc(c["cta_text"])}</a></section>' if ask else "")
                 + ('<section class="more"><h2>Keep reading</h2><div class="cards">' + "".join(card(y, "..") for y in others) + "</div></section>" if others else ""))
        out[f"/{x['slug']}/index.html"] = page(x["seo_title"] or f"{x['title']} | {name}", x["description"], inner, "..", x["slug"] + "/", x)
    if local:
        return out
    out["/404.html"] = page(f"Page not found | {name}", "", f'<div class="front"><h1>Lost?</h1><p>That page isn\'t here. <a href="/">See everything in {esc(title)}</a>.</p></div>', "", index=False)
    items = "".join(f"<item><title>{esc(x['title'])}</title><link>{base}/{x['slug']}/</link><guid>{base}/{x['slug']}/</guid><description>{esc(x['description'])}</description>"
                    f"<pubDate>{format_datetime(datetime.fromisoformat(x['date']))}</pubDate></item>" for x in posts[:20])
    out["/feed.xml"] = (f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{esc(name)}: {esc(title)}</title><link>{base}/</link>'
                        f'<description>{esc(c["journal_intro"] or name)}</description>{items}</channel></rss>').encode("utf-8")
    out["/sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(
        f"<url><loc>{base}/{x}</loc></url>" for x in [""] + [y["slug"] + "/" for y in posts]) + "</urlset>").encode("utf-8")
    out["/robots.txt"] = f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n".encode()
    out["/_headers"] = b"/*\n  X-Content-Type-Options: nosniff\n  X-Frame-Options: DENY\n  Referrer-Policy: strict-origin-when-cross-origin\n/journal.json\n  X-Robots-Tag: noindex\n"
    out["/journal.json"] = json.dumps({"version": 1, "posts": posts}, ensure_ascii=False, indent=1).encode("utf-8")
    return out


# --- what's live, and changing it

def site(p):
    s = p["tools"]["website"].get("site_id") if p["tools"]["website"]["id"] == "netlify-journal" else None
    if not s:
        raise UserError("There's no journal site yet. The agency owner creates it once during setup.")
    return s


def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
            return r.read()
    except (urllib.error.URLError, OSError):
        return b""


def live(sid):
    """(posts, {path: sha}, web address, when it was published)"""
    s = publish.call("GET", f"/sites/{sid}")
    base, now = (s.get("ssl_url") or s.get("url") or "").rstrip("/"), s.get("published_deploy") or {}
    if not now.get("published_at"):
        return [], {}, base, ""
    files = publish.live_files(sid)
    d = publish.call("GET", f"/deploys/{now['id']}")
    # This deploy's own address never changes and is never cached. The checksum proves it's the same file.
    raw = fetch((d.get("deploy_ssl_url") or d.get("deploy_url") or "").rstrip("/") + "/journal.json")
    if not raw or hashlib.sha1(raw).hexdigest() != files.get("/journal.json"):
        raise UserError("I couldn't read what's on the live journal, so I stopped. Nothing has changed.")
    return json.loads(raw.decode("utf-8"))["posts"], files, base, now["published_at"]


def used(posts):
    found = set()
    for x in posts:
        found |= {x["image"]} | set(re.findall(r"^\s*!\[[^\]]*\]\(([^)]+)\)", x["body"], re.M))
    return {f for f in found if f.startswith("/images/")}


def put(p, message, add=(), drop=None, prod=True, notice=""):
    """Read what's live, change it, send the whole site back. `add` is a list of (post, photos)."""
    sid = site(p)
    old, files, base, since = live(sid)
    new = {x["slug"]: x for x in old if x["slug"] != drop}
    if drop and drop not in {x["slug"] for x in old}:
        raise UserError(f"No live post called '{drop}'. Live now: {', '.join(x['slug'] for x in old) or 'none'}")
    photos = {}
    for post, pics in add:
        before = new.get(post["slug"])
        new[post["slug"]] = dict(post, date=before["date"], updated=post["date"]) if before else post
        photos.update(pics)
    # Same day: the one added last comes first.
    posts = sorted(reversed(list(new.values())), key=lambda x: x["date"], reverse=True)
    bodies = {**render(p, posts, base, notice=notice), **photos}
    need = used(posts)
    lost = sorted(f for f in need if f not in files and f not in bodies)
    if lost:
        raise UserError("These photos are missing from the live journal, so I stopped. Nothing has changed: " + ", ".join(lost))
    ours = lambda f: f in ("/index.html", "/404.html") or f.startswith(("/images/", "/fonts/")) or f in {f"/{x['slug']}/index.html" for x in old}
    keep = {f: sha for f, sha in files.items() if f in need or not ours(f)}   # a Google verification file, say, stays
    r = publish.push(sid, keep, bodies, message, prod, lambda gone: "Netlify no longer has some of the journal's photos, so I stopped. Nothing live has changed. "
                     "Add these again: " + ", ".join(sorted(gone)))
    if prod and since:
        warning = publish.overwritten(sid, since, r["id"])
        if warning:
            r["warning"] = warning
    return r, posts


def create_site(p, name):
    if p["tools"]["website"]["id"] != "netlify-journal":
        raise UserError("First set the website tool: profile set tools.website.id=netlify-journal")
    if p["tools"]["website"].get("site_id"):
        raise UserError("This agency already has a journal site, so I didn't make another.")
    s = publish.new_site(name)
    raw = profile.read_json(profile.path("agency.json"))
    raw["tools"].setdefault("website", {})["site_id"] = s["id"]
    profile.save(raw)
    p["tools"]["website"]["site_id"] = s["id"]
    put(p, "set up")
    return {"ok": True, "url": s.get("ssl_url") or s.get("url"),
            "next": f"In Netlify: {name} > Domain management > Add a domain. Then turn off the 'Powered by Netlify' badge under Project configuration > General."}


# --- draft, approve, publish

def folder(*parts):
    return profile.path("journal", *parts)


def now(p):
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(p["agency"]["home_timezone"])).replace(tzinfo=None)
    except Exception:  # noqa: BLE001 - no time zone data (some Windows PCs): this computer's own clock
        return datetime.now()


def write(where, files):
    shutil.rmtree(where, ignore_errors=True)
    for path, data in files.items():
        f = os.path.join(where, *path.strip("/").split("/"))
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "wb") as fh:
            fh.write(data)


def start(p, slug):
    """An empty draft with the lines to fill in. Leaves a draft that's already there alone."""
    if not SLUG.match(slug) or slug in RESERVED:
        raise UserError(f"'{slug}' can't be a web address. Use lowercase words joined by hyphens.")
    f = folder("drafts", slug + ".md")
    new = not os.path.exists(f)
    if new:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write("---\n" + "".join(f"{k}: {slug if k == 'slug' else ''}\n" for k in FIELDS) + "---\n\n")
    return {"file": f, "new": new,
            "header": {"title": "the headline", "description": "one or two sentences, under 155 characters", "author": "who it's from", "category": "one or two words",
                       "image": "a photo file beside this one, or the address of a photo on the agency's own website. No photo: leave the three image lines empty",
                       "image_alt": "what the photo shows", "image_credit": "photographer or hotel, if it isn't the agency's own photo", "seo_title": "only if Google should show a different title"},
            "body": "Markdown under the second --- line: ## for headings, > for a quote, ![what it shows](photo.jpg) for a photo in the text"}


def fingerprint(post, pics):
    return hashlib.sha1(json.dumps([{k: v for k, v in post.items() if k != "date"}, sorted(pics)], sort_keys=True).encode("utf-8")).hexdigest()


def preview(p, file):
    """See the post in place. Never changes the live journal."""
    post, pics = read(p, file)
    seen = profile.read_json(folder("previewed.json")) if os.path.exists(folder("previewed.json")) else {}
    seen[post["slug"]] = fingerprint(post, pics)   # so that only this version can be scheduled
    post["date"], note = now(p).date().isoformat(), "Preview for approval. Not published."
    try:
        online = bool(site(p))
    except UserError:
        online = False
    if online:
        r, _ = put(p, f"preview {post['slug']}", [(post, pics)], prod=False, notice=note)
        profile.write_json(folder("previewed.json"), seen)
        return {"preview_link": f"{r['preview_url']}/{post['slug']}/", "slug": post["slug"], "words": len(post["body"].split())}
    write(folder("preview"), {**render(p, [post], local=True, notice=note), **pics})
    return {"preview_file": folder("preview", post["slug"], "index.html"), "slug": post["slug"], "words": len(post["body"].split()),
            "note": "The journal site hasn't been created yet, so this copy opens only on this computer."}


def schedule(p, file, at):
    """Keep the version that was previewed and approved until its time comes."""
    site(p)
    try:
        when = datetime.strptime(at or "", "%Y-%m-%d %H:%M")
    except ValueError:
        raise UserError('Give the approved time like this: --at "2027-01-14 09:00"')
    if when <= now(p):
        raise UserError(f"{at} has already passed ({p['agency']['home_timezone']}). Ask for a new time.")
    post, pics = read(p, file)
    seen = profile.read_json(folder("previewed.json")) if os.path.exists(folder("previewed.json")) else {}
    if seen.get(post["slug"]) != fingerprint(post, pics):
        raise UserError("This isn't the version in the last preview, so it hasn't been approved. Preview it again and ask for approval again.")
    where = folder("queue", post["slug"])
    write(where, {**pics, "/post.json": json.dumps({"at": at, "post": post, "photos": sorted(pics)}, ensure_ascii=False, indent=1).encode("utf-8")})
    return {"scheduled": post["slug"], "goes_live": f"at the first marketing check after {at}"}


def queue():
    out = []
    for slug in sorted(os.listdir(folder("queue"))) if os.path.isdir(folder("queue")) else []:
        if os.path.exists(folder("queue", slug, "post.json")):
            out.append(profile.read_json(folder("queue", slug, "post.json")))
    return sorted(out, key=lambda q: q["at"])


def unschedule(p, slug):
    if slug not in [q["post"]["slug"] for q in queue()]:
        raise UserError(f"'{slug}' isn't waiting to go live. Waiting: {', '.join(q['post']['slug'] for q in queue()) or 'none'}")
    shutil.rmtree(folder("queue", slug))
    return {"unscheduled": slug}


def due(p):
    """Publish approved posts whose time has come, all in one go. Safe to run as often as you like."""
    t, ready, late, waiting = now(p), [], [], []
    for q in queue():
        when = datetime.strptime(q["at"], "%Y-%m-%d %H:%M")
        (waiting if when > t else late if t - when > TOO_LATE else ready).append(q)
    out = {"published": [], "waiting": [{"slug": q["post"]["slug"], "at": q["at"]} for q in waiting]}
    if late:
        out["ask_first"] = [{"slug": q["post"]["slug"], "at": q["at"], "why": "more than 3 days late, so it may be out of date. Ask for a new time, then schedule it again."} for q in late]
    if ready:
        add = []
        for q in ready:
            slug = q["post"]["slug"]
            add.append((dict(q["post"], date=t.date().isoformat()), {f: open(folder("queue", slug, *f.strip("/").split("/")), "rb").read() for f in q["photos"]}))
        r, _ = put(p, "publish " + ", ".join(x["slug"] for x, _ in add), add)
        for x, _ in add:
            shutil.rmtree(folder("queue", x["slug"]))
            url = f"{r['site_url']}/{x['slug']}/"
            seen = esc(x["title"]).encode("utf-8") in fetch(url)
            out["published"].append({"slug": x["slug"], "url": url, **({} if seen else {"check": "I couldn't see it at that address yet. Open it to make sure."})})
        out.update({k: v for k, v in {"warning": r.get("warning"), **publish.allowance(p)}.items() if v})
    return out


def remove(p, slug):
    r, _ = put(p, f"remove {slug}", drop=slug)
    return dict(removed=slug, **{k: r[k] for k in ("warning",) if r.get(k)})


def refresh(p):
    """Rebuild every page, after the brand or the button wording changed."""
    r, posts = put(p, "refresh the design")
    return dict(refreshed=len(posts), url=r["site_url"], **{k: r[k] for k in ("warning",) if r.get(k)})


def status(p):
    posts, _, base, _ = live(site(p))
    return dict({"site_url": base, "live": [{"slug": x["slug"], "title": x["title"], "date": x["date"], "url": f"{base}/{x['slug']}/"} for x in posts],
                 "waiting": [{"slug": q["post"]["slug"], "at": q["at"]} for q in queue()]}, **publish.allowance(p))
