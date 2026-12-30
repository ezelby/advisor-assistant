"""Build a client's trip page: one private, passcode-locked web page in the agency's brand that works offline."""
import base64, hashlib, hmac, json, os, re, secrets, struct, zlib
from datetime import date, timedelta

from . import ROOT, UserError, aes, profile, theme

ITERATIONS = 210_000
TITLE = "Your trip itinerary"
WORDS = ("amber anchor apple aspen bamboo beacon birch canyon cedar cherry cliff cloud clover coral cove crane delta ember "
         "falcon fern fig fjord garden ginger grove harbor hazel heron honey indigo island ivory jasmine juniper lagoon lantern "
         "laurel lemon lilac linen lotus maple marble meadow mint mosaic olive orchid palm pearl pepper pine plum poppy prairie "
         "quartz quill reef river robin saffron sage sail sierra silver sparrow spruce summit thistle tulip valley velvet violet "
         "walnut willow winter wren zephyr").split()
# Every trip shares one web address, and so one store on the client's phone, so each page touches only its own
# saved copy. An error page never replaces a saved itinerary: the phone shows the saved one.
SW = """const C='trip-%s';
const saved=q=>caches.open(C).then(c=>c.match(q));
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(['./','./index.html','./icon.png','./manifest.webmanifest'])).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>
 caches.open(k).then(c=>c.match('./index.html')).then(old=>old&&caches.delete(k))))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;
 const keep=()=>saved(e.request).then(r=>r||(e.request.mode==='navigate'?saved('./index.html'):undefined));
 e.respondWith(fetch(e.request).then(r=>{
  if(!r.ok&&r.type!=='opaque')return keep().then(k=>k||r);
  const cp=r.clone();caches.open(C).then(c=>c.put(e.request,cp));return r},
  err=>keep().then(k=>{if(k)return k;throw err})))});
"""


def new_passcode():
    return f"{secrets.choice(WORDS)}-{secrets.choice(WORDS)}-{secrets.randbelow(90) + 10}"


def encrypt(plain, passcode):
    salt, iv = secrets.token_bytes(16), secrets.token_bytes(16)
    km = hashlib.pbkdf2_hmac("sha256", passcode.encode(), salt, ITERATIONS, 64)
    ct = aes.encrypt_cbc(plain, km[:32], iv)
    tag = hmac.new(km[32:], iv + ct, hashlib.sha256).digest()
    b = lambda x: base64.b64encode(x).decode()
    return {"v": 1, "iter": ITERATIONS, "salt": b(salt), "iv": b(iv), "ct": b(ct), "tag": b(tag)}


def check(t):
    """Everything wrong with a trip file at once, so it's fixed in one pass."""
    bad = [f"'{k}' is missing" for k in ("trip_id", "title", "start", "end", "timezone", "days") if not t.get(k)]
    if bad:
        raise UserError("The trip file needs fixing:\n- " + "\n- ".join(bad))
    iso = lambda v: bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v or ""))) and _real(v)
    for k in ("start", "end"):
        if not iso(t[k]):
            bad.append(f"{k} '{t[k]}' isn't a date like 2027-04-17")
    if not bad and t["end"] < t["start"]:
        bad.append("the trip ends before it starts")
    if "/" not in t["timezone"]:
        bad.append(f"timezone '{t['timezone']}' should look like Europe/Rome")
    last = ""
    for d in t["days"]:
        if not iso(d.get("date")):
            bad.append(f"a day has the date '{d.get('date')}'")
            continue
        if d["date"] <= last:
            bad.append(f"{d['date']} is out of order or repeated")
        if not bad and not t["start"] <= d["date"] <= t["end"]:
            bad.append(f"{d['date']} is outside the trip dates")
        last = d["date"]
        bad += [f"an item on {d['date']} has no title" for i in d.get("items", []) if not i.get("title")]
    for s in t.get("stays", []):
        if not (iso(s.get("check_in")) and iso(s.get("check_out")) and s["check_in"] < s["check_out"]):
            bad.append(f"{s.get('name', 'a stay')}: check-in and check-out dates don't work")
    text = json.dumps(t)
    if re.search(r'passport\s*(?:no|number|#)\W{0,6}[A-Z0-9]{6,}', text, re.I) or re.search(r"\b(?:\d[ -]?){15,16}\b", text):
        bad.append("it seems to contain a passport or card number: take it out")
    if bad:
        raise UserError("The trip file needs fixing:\n- " + "\n- ".join(bad))
    missing = gaps(t)
    known = {s["name"].lower() for s in t.get("stays", []) if s.get("confirmation")}
    for d in t["days"]:
        for i in d.get("items", []):
            if i.get("type") == "hotel" and any(n in i["title"].lower() for n in known):
                continue
            if i.get("type") in ("hotel", "flight", "transfer", "rail", "car", "tour") and not (i.get("confirmation") or (i.get("flight") or {}).get("record_locator")):
                missing.append(f"{d['date']} {i['title']}: no confirmation number")
            if i.get("type") in ("transfer", "tour", "flight", "rail") and not i.get("time"):
                missing.append(f"{d['date']} {i['title']}: no time")
    return missing


def gaps(t):
    """What a traveler would notice is missing."""
    out, night = [], date.fromisoformat(t["start"])
    beds = {(date.fromisoformat(s["check_in"]) + timedelta(days=n)).isoformat() for s in t.get("stays", [])
            for n in range((date.fromisoformat(s["check_out"]) - date.fromisoformat(s["check_in"])).days)}
    away = {d["date"] for d in t["days"] for i in d.get("items", []) if i.get("type") in ("flight", "rail", "cruise")}
    cruise = any(i.get("type") == "cruise" for d in t["days"] for i in d.get("items", []))
    while night.isoformat() < t["end"]:
        if night.isoformat() not in beds and night.isoformat() not in away and not cruise:
            out.append(f"{night}: nowhere to sleep that night")
        night += timedelta(days=1)
    listed = {d["date"] for d in t["days"]}
    n = (date.fromisoformat(t["end"]) - date.fromisoformat(t["start"])).days + 1
    if len(listed) < n:
        out.append(f"{n - len(listed)} of the {n} days aren't on the page")
    moves = {d["date"] for d in t["days"] for i in d.get("items", []) if i.get("type") in ("flight", "rail", "car", "transfer", "cruise", "note")}
    first, last = t["start"] in moves, t["end"] in moves
    if not first:
        out.append("how they get there (flight, train or car on the first day)")
    if not last:
        out.append("how they get home (flight, train or car on the last day)")
    for s in t.get("stays", []):
        gone = [k for k in ("address", "phone", "confirmation") if not s.get(k)]
        if gone:
            out.append(f"{s.get('name', 'a stay')}: no {', '.join(gone)}")
    if not (t.get("advisor") or {}).get("phone"):
        out.append("the advisor's phone number")
    if not any("emergency" in (c.get("group", "") + c.get("name", "")).lower() for c in t.get("contacts", [])):
        out.append("the local emergency number")
    return out


def _real(v):
    try:
        return bool(date.fromisoformat(v))
    except ValueError:
        return False


def plain_icon(color, size=512):
    """A solid square in the brand color, for agencies with no icon yet."""
    row = b"\0" + bytes(theme.rgb(color)) * size
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(row * size, 9)) + chunk(b"IEND", b"")


def build(p, trip_file, out_dir, passcode=None, slug=None, preview=False):
    t = profile.read_json(trip_file)
    missing = check(t)
    if not preview and "EXAMPLE" in json.dumps(t):
        raise UserError("This trip file still has facts from the example (look for EXAMPLE). Replace each with the client's own, or take it out.")
    if not preview:
        passcode = passcode or new_passcode()
        if len(passcode) < 8:
            raise UserError("The passcode is too short: use at least 8 characters, or leave it out and I'll make one")
    slug = slug or f"{re.sub(r'[^a-z0-9]+', '-', t['trip_id'].lower()).strip('-')[:40]}-{secrets.token_hex(5)}"
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{8,80}", slug):
        raise UserError(f"'{slug}' can't be used as a link name")
    a = p["agency"]
    brand = {"name": a["name"], "handle": a["instagram"], "logo": theme.logo_html(p),
             "closing": p["voice"]["closing_line"] or "Have a wonderful trip."}
    light, dark = theme.css_vars(p["brand"])
    payload = json.dumps(t, ensure_ascii=False)
    safe = lambda s: s.replace("<", "\\u003c")
    if preview:
        data = f'<script type="application/json" id="trip">{safe(payload)}</script>'
    else:
        data = f'<script type="application/json" id="enc">{json.dumps(encrypt(payload.encode(), passcode))}</script>'
    with open(os.path.join(ROOT, "templates", "trip.html"), encoding="utf-8") as f:
        page = f.read()
    for k, v in (("__LIGHT__", light), ("__DARK__", dark), ("__THEME__", p["brand"]["colors"]["primary"]),
                 ("__FONTS__", theme.fonts_link(p["brand"])), ("__TITLE__", TITLE),
                 ("__BRAND__", safe(json.dumps(brand, ensure_ascii=False))), ("__DATA__", data)):
        page = page.replace(k, v)
    out = os.path.join(out_dir, slug)
    os.makedirs(out, exist_ok=True)
    icon = theme.file(p["brand"], "icon")
    files = {"index.html": page.encode(), "sw.js": (SW % hashlib.sha1(page.encode()).hexdigest()[:10]).encode(),
             "icon.png": open(icon, "rb").read() if icon else plain_icon(p["brand"]["colors"]["primary"]),
             "manifest.webmanifest": json.dumps({
                 "name": TITLE, "short_name": "My trip", "start_url": "./", "scope": "./", "display": "standalone",
                 "background_color": "#FFFFFF", "theme_color": p["brand"]["colors"]["primary"],
                 "icons": [{"src": "icon.png", "sizes": "512x512", "type": "image/png"}]}).encode()}
    for name, body in files.items():
        with open(os.path.join(out, name), "wb") as f:
            f.write(body)
    return {"folder": out, "slug": slug, "passcode": passcode, "locked": not preview, "missing": missing}
