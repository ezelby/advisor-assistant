"""Put trip pages on the agency's own Netlify site. The journal (journal.py) shares the parts that talk to Netlify.

Several advisors can publish to the same site from different computers. Netlify replaces the whole site on every
deploy, so each deploy starts from what is live right now and changes one trip. Nobody's page depends on
anybody else's laptop.
"""
import hashlib, html, json, os, re, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request

from . import UserError, profile, theme, trip_page

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{8,80}$")
SIGN_IN = ("Netlify isn't signed in on this computer. In Netlify: avatar > User settings > Applications > Personal access "
           "tokens > New access token. Click Copy, then ask Claude to \"save my Netlify key\". Don't paste it into the chat.")
HEADERS = """/*
  X-Robots-Tag: noindex, nofollow, noarchive
  Referrer-Policy: no-referrer
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Permissions-Policy: camera=(), microphone=(), geolocation=()
"""


def api_root():
    return os.environ.get("NETLIFY_API", "https://api.netlify.com/api/v1")


def key_file():
    return profile.path(".netlify-key")


def key():
    if os.environ.get("NETLIFY_AUTH_TOKEN"):
        return os.environ["NETLIFY_AUTH_TOKEN"]
    if os.path.exists(key_file()):
        with open(key_file()) as f:
            return f.read().strip()
    raise UserError(SIGN_IN)


def call(method, path, body=None, raw=None, token=None):
    data = raw if raw is not None else json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(api_root() + path, data=data, method=method, headers={
        "Authorization": "Bearer " + (token or key()), "User-Agent": "advisor-assistant",
        "Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise UserError(SIGN_IN)
        detail = e.read().decode("utf-8", "replace")[:300]
        if e.code == 422 and path == "/sites":
            raise UserError("Netlify says that site name is taken. Try another.")
        raise UserError(f"Netlify said no ({e.code}) to {method} {path}: {detail}")
    except urllib.error.URLError as e:
        raise UserError(f"Can't reach Netlify: {e.reason}")


def clipboard(clear=False):
    if sys.platform == "darwin":
        get, put = ["pbpaste"], ["pbcopy"]
    elif os.name == "nt":
        get, put = ["powershell", "-NoProfile", "-Command", "Get-Clipboard"], ["clip"]
    else:
        get, put = ["xclip", "-selection", "clipboard", "-o"], ["xclip", "-selection", "clipboard"]
    try:
        if clear:
            subprocess.run(put, input=" ", text=True, timeout=10)
            return ""
        return subprocess.run(get, capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        raise UserError("I couldn't read the clipboard on this computer.")


def save_token():
    t = clipboard()
    if not re.fullmatch(r"[A-Za-z0-9_\-]{20,200}", t):
        raise UserError("The clipboard doesn't hold a Netlify key. Click Copy next to the new token in Netlify, then try again.")
    user = call("GET", "/user", token=t)
    os.makedirs(os.path.dirname(key_file()), exist_ok=True)
    fd = os.open(key_file(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(t)
    clipboard(clear=True)
    return {"ok": True, "signed_in_as": user.get("email")}


def site(p):
    s = p["tools"]["page_host"].get("site_id")
    if not s:
        raise UserError("There's no trip-page site yet. The agency owner creates it once during setup.")
    return s


def new_site(name):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,50}", name):
        raise UserError("Use lowercase letters, digits and hyphens for the site name")
    return call("POST", "/sites", {"name": name})


def create_site(p, name):
    if p["tools"]["page_host"].get("site_id"):
        raise UserError("This agency already has a trip-page site, so I didn't make another.")
    s = new_site(name)
    raw = profile.read_json(profile.path("agency.json"))
    raw["tools"].setdefault("page_host", {"id": "netlify"})["site_id"] = s["id"]
    profile.save(raw)
    p["tools"]["page_host"]["site_id"] = s["id"]
    deploy(p, "set up", first=True)
    return {"ok": True, "url": s.get("ssl_url") or s.get("url"),
            "next": f"In Netlify: {name} > Project configuration > General > turn off the 'Powered by Netlify' badge."}


def frame(p):
    """The pages every site needs: a private front door, a friendly 404, and headers that keep search engines out."""
    light, _ = theme.css_vars(p["brand"])
    a = p["agency"]
    link = f' or visit <a href="{html.escape(a["website"], quote=True)}">{html.escape(re.sub("^https?://(www.)?", "", a["website"]).strip("/"))}</a>' if a["website"] else ""

    def page(title, line):
        return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<meta name="robots" content="noindex,nofollow"><title>{html.escape(a["name"])}</title>{theme.fonts_link(p["brand"])}'
                f'<style>:root{{{light}}}*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;'
                'padding:24px 16px;background:var(--ground);color:var(--body);font:16px/1.6 var(--sans)}main{max-width:420px;text-align:center}'
                'img.logo{max-width:180px;max-height:80px;margin-bottom:24px}.wordmark{display:block;font:600 24px var(--heading);color:var(--ink);margin-bottom:24px}'
                'h1{font:400 30px/1.2 var(--heading);color:var(--ink);margin:0 0 12px}p{margin:0 0 12px}a{color:var(--primary-deep)}</style></head>'
                f'<body><main>{theme.logo_html(p)}<h1>{title}</h1><p>{line}</p><p>Questions? Reply to your advisor\'s email{link}.</p></main></body></html>').encode()
    return {"/index.html": page("Your trip, kept private", "Itineraries are shared by private link. Please use the link from your advisor."),
            "/404.html": page("We couldn't find that itinerary", "Check the link in your advisor's email. If it still doesn't open, let us know and we'll send a fresh one."),
            "/robots.txt": b"User-agent: *\nDisallow: /\n", "/_headers": HEADERS.encode()}


def live_files(sid):
    out, page = {}, 1
    while True:
        batch = {"/" + f["path"].lstrip("/"): f["sha"] for f in call("GET", f"/sites/{sid}/files?per_page=100&page={page}")}
        if not set(batch) - set(out):
            return out
        out.update(batch)
        page += 1


def live_since(sid):
    return (call("GET", f"/sites/{sid}").get("published_deploy") or {}).get("published_at") or ""


def overwritten(sid, since, mine):
    """What other advisors put live between our reading the site and our deploy replacing it."""
    try:
        recent = call("GET", f"/sites/{sid}/deploys?per_page=50")
    except UserError:
        return "Published, but I couldn't check whether someone else was publishing at the same moment. Check what's live."
    others = sorted({d.get("title") or d["id"] for d in recent if d.get("id") != mine and (d.get("published_at") or "") > since})
    return ("Someone else changed the live site at the same moment and this replaced theirs. Do these again now: "
            + "; ".join(others)) if others else None


def slugs(files):
    return {m.group(1) for m in (re.match(r"/([^/]+)/index\.html$", f) for f in files) if m and SLUG.match(m.group(1))}


def locked_build(folder, slug):
    src = os.path.join(folder, slug)
    if not SLUG.match(slug) or not os.path.isfile(os.path.join(src, "index.html")):
        raise UserError(f"No built trip page at {src}")
    out = {}
    for name in ("index.html", "sw.js", "icon.png", "manifest.webmanifest"):
        with open(os.path.join(src, name), "rb") as f:
            out[f"/{slug}/{name}"] = f.read()
    page = out[f"/{slug}/index.html"].decode("utf-8")
    if 'id="enc"' not in page or 'id="trip"' in page:
        raise UserError("That page isn't locked with a passcode, so it can't go online. Build it again without --preview.")
    if f"<title>{trip_page.TITLE}</title>" not in page or json.loads(out[f"/{slug}/manifest.webmanifest"])["name"] != trip_page.TITLE:
        raise UserError("The page title could give away the trip. Build it again.")
    return out


def push(sid, keep, bodies, message, prod, lost):
    """Send a whole site: files to keep as they are {path: sha}, and files to write {path: bytes}.
    `lost` words the error when Netlify has forgotten a file we meant to keep."""
    want = {**keep, **{k: hashlib.sha1(b).hexdigest() for k, b in bodies.items()}}
    d = call("POST", f"/sites/{sid}/deploys", {"files": want, "draft": not prod, "title": message})
    need, by_sha = set(d.get("required") or []), {hashlib.sha1(b).hexdigest(): (k, b) for k, b in bodies.items()}
    gone = need - set(by_sha)
    if gone:
        raise UserError(lost([k for k, v in want.items() if v in gone]))
    for sha in sorted(need):
        k, b = by_sha[sha]
        call("PUT", f"/deploys/{d['id']}/files/" + urllib.parse.quote(k.lstrip("/")), raw=b)
    for _ in range(90):
        d = call("GET", f"/deploys/{d['id']}")
        if d.get("state") == "ready":
            break
        if d.get("state") == "error":
            raise UserError(f"Netlify couldn't finish: {d.get('error_message')}. The live pages haven't changed.")
        time.sleep(float(os.environ.get("NETLIFY_POLL", "2")))
    else:
        raise UserError("Netlify is still working on it. Check again in a few minutes.")
    return {"id": d["id"], "preview_url": (d.get("deploy_ssl_url") or d.get("deploy_url") or "").rstrip("/"),
            "site_url": (d.get("ssl_url") or d.get("url") or "").rstrip("/")}


def deploy(p, message, new=None, drop=None, prod=True, first=False):
    sid = site(p)
    since = "" if first else live_since(sid)
    live = {} if first else live_files(sid)
    if since and "/index.html" not in live:
        raise UserError("I couldn't read what's on the live site, so I stopped. Nothing has changed.")
    if drop and drop not in slugs(live):
        raise UserError(f"No live trip page called '{drop}'. Live now: {', '.join(sorted(slugs(live))) or 'none'}")
    keep = {k: v for k, v in live.items() if not (drop and k.startswith(f"/{drop}/"))}
    out = push(sid, keep, {**frame(p), **(new or {})}, message, prod, lambda gone:
               "Netlify no longer has some files from another trip's page, so I stopped. Nothing live has changed. "
               "Rebuild and publish these again: " + ", ".join(sorted({k.split("/")[1] for k in gone})))
    mine = out.pop("id")
    if prod:
        warning = overwritten(sid, since, mine)
        if warning:
            out["warning"] = warning
    return out


FREE_PUBLISHES = 20  # Netlify's free plan: 300 credits a month, 15 per live publish. Previews are free. Checked 2026-12-22.


def allowance(p):
    """How many live publishes this month, trip pages and journal together: they share one Netlify account.
    On the free plan, running out takes every page offline, clients' trips included."""
    month, ds = time.strftime("%Y-%m", time.gmtime()), []
    try:
        for sid in {p["tools"][slot].get("site_id") for slot in ("page_host", "website")} - {None, ""}:
            ds += call("GET", f"/sites/{sid}/deploys?production=true&per_page=100")
    except UserError:
        return {}
    n = sum(1 for d in ds if str(d.get("created_at", "")).startswith(month) and d.get("context", "production") == "production")
    out = {"live_publishes_this_month": n}
    if n >= FREE_PUBLISHES - 5 and p["tools"]["page_host"].get("plan", "free") == "free":
        out["plan_warning"] = (f"{n} live publishes this month. Netlify's free plan covers about {FREE_PUBLISHES}, and once it runs out every trip "
                               "page goes offline until next month. Upgrade now (the Personal plan is $9 a month and covers about 66).")
    return out


def badge(url):
    """Free Netlify sites get a badge script. It shouldn't run on a page that holds a client's trip."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r:
            page = r.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001 - this check is advisory
        return f"I couldn't open {url} to check it: {e}"
    if "/.netlify/scripts/" in page:
        return "Netlify is adding its badge to the page. Turn it off: Netlify > the site > Project configuration > General."
    return None


def stage(p, folder, slug):
    r = deploy(p, f"preview {slug}", new=locked_build(folder, slug), prod=False)
    out = {"preview_link": f"{r['preview_url']}/{slug}/", "client_link_after_publish": f"{r['site_url']}/{slug}/"}
    note = badge(out["preview_link"])
    return dict(out, **({"check": note} if note else {}))


def publish(p, folder, slug):
    r = deploy(p, f"publish {slug}", new=locked_build(folder, slug))
    out = {"client_link": f"{r['site_url']}/{slug}/"}
    if r.get("warning"):
        out["warning"] = r["warning"]
    out.update(allowance(p))
    note = badge(out["client_link"])
    return dict(out, **({"check": note} if note else {}))


def status(p):
    s = call("GET", f"/sites/{site(p)}")
    base = (s.get("ssl_url") or s.get("url") or "").rstrip("/")
    return dict({"site_url": base, "live_trips": [f"{base}/{x}/" for x in sorted(slugs(live_files(site(p))))]}, **allowance(p))


def retire(p, slug):
    return dict(deploy(p, f"retire {slug}", drop=slug), retired=slug)
