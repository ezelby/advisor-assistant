"""The trip tracker as a web page: a Claude artifact whose own database holds every trip.

One document per row, with the canonical column names as its fields, so the page and the assistant always share one
set of data. Python here only builds the page, turns what Claude reads into the grid the rest of the engine uses, and
turns new rows into the exact writes for Claude to make. It never contacts anything itself.
"""
import hashlib
import html
import json
import os
import re
import shutil

from . import ROOT, UserError, profile, pulse, schema, theme, tracker

TABS = ("Trips", "Bookings", "Tasks", "Settings", "Content", "Activity")
KEYS = dict(schema.ID_COLUMN, Settings="Rule")
# People who can only view, and anyone who arrives by a public link, see no client details.
RULES = {"db": {"rules": [{"path": "", "read": "interact", "write": "interact"}]}, "user": {}}
BATCH = 50
SLUG = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")


def colors(brand):
    c, t = brand["colors"], theme.palette(brand)
    bg, ink, dark = t["ground"], t["ink"], t["d-ground"]

    def on(x):
        return max(("#FFFFFF", "#111111"), key=lambda y: theme.contrast(x, y))
    block = theme.readable(c["primary"], on(c["primary"]), 5.5)
    act = theme.readable(t["accent"], bg)
    d_act = theme.mix(act, "#FFFFFF", .16) if on(act) == "#FFFFFF" else act
    band = {"block": block, "on-block": on(block), "block-rule": theme.mix(block, on(block), .3), "block-on": theme.mix(block, "#000000" if on(block) == "#FFFFFF" else "#FFFFFF", .22)}
    light = dict(band, line=theme.mix(bg, ink, .55), act=act, late=theme.readable("#A8341B", t["paper"], 5), **{"on-act": on(act)})
    night = {"line": theme.mix(dark, "#FFFFFF", .5), "act": d_act, "late": "#F2A48F", "on-act": on(d_act)}
    return tuple(";".join(f"--{k}:{v}" for k, v in x.items()) for x in (light, night))


def page(p, out, practice=False):
    """Write the tracker page. It holds no trips: those live in its database."""
    tabs, has = schema.tabs(p), p["tools"]["commission"]["id"] not in ("none", "")
    config = {
        "symbol": p["agency"]["currency_symbol"], "phases": dict(tabs["Trips"])["Phase"], "everyone": [m["tracker_name"] for m in p["team"]],
        "over": [p["process"]["phases"][k] for k in ("closed", "lost")], "future": p["process"]["phases"]["future"],
        "amounts": p["process"]["amounts"] != "owners", "logs": has, "pays": pulse.PAYS_COMMISSION,
        "planning": [p["process"]["phases"][k] for k in ("consult", "curate")], "booked": [p["process"]["phases"][k] for k in ("confirm", "connect", "commence", "capture", "closed")], "ids": KEYS,
        "rules": {r: {k: v[k] for k in ("days", "on", "what")} for r, v in schema.live_rules(p, None).items()},
        "tabs": {t: tabs[t] for t in ("Trips", "Bookings", "Tasks", "Content")},
        "home": p["process"]["phases"]["capture"], "insurance": p["process"]["insurance"]["handled_by"] != "none", "commissions": bool(p["process"]["commissions_tracked"]),
        "content": bool(p["content"]["on"])}
    r = write_page(p, out, "tracker.html", f"{p['agency']['short_name']} Trip Tracker", config, practice)
    if not practice:   # kept as made, so anything changed on the live page by hand can be told apart later
        shutil.copyfile(out, profile.path("tracker-page.html"))
    return r


def write_page(p, out, template, title, config, practice=False):
    if os.path.exists(out):
        raise UserError(f"{out} already exists. Choose another name, so nothing gets overwritten.")

    def read(name):
        with open(os.path.join(ROOT, "templates", name), encoding="utf-8") as f:
            return f.read()
    base, extra = theme.css_vars(p["brand"]), colors(p["brand"])
    text = read(template).replace("%%STYLE%%", re.search(r"<style>.*?</style>", read("tracker.html"), re.S).group(0))   # both pages share one look
    fill = {
        "TITLE": html.escape(title), "FONTS": theme.fonts_link(p["brand"]),
        "LIGHT": base[0] + ";" + extra[0], "DARK": base[1] + ";" + extra[1], "LOGO": theme.logo_html(p),
        "NOTE": '<div id="made"><div class="in">Practice copy: every client, trip and booking here is made up.</div></div>\n' if practice else "",
        "CONFIG": json.dumps(config, ensure_ascii=False).replace("<", "\\u003c")}
    text = re.sub(r"%%([A-Z]+)%%", lambda m: fill[m.group(1)], text)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    return {"created": out, "title": title, "capabilities": RULES}


def doc_id(key):
    """The same rule as C.doc in templates/tracker.html, so the page and the assistant agree on every address."""
    return re.sub(r"[^A-Za-z0-9_\-.~:@+]", "_", str(key).replace("|", "~"))[:190]


def address(tab, key):
    if tab not in KEYS:
        raise UserError(f"No tab called '{tab}'. Choices: {', '.join(TABS)}")
    return f"{tab.lower()}/{doc_id(key)}"


def _clean(p, tab, row):
    """Canonical names and real types only, so a slip in a column name stops here instead of vanishing on the page."""
    kinds = {"Rule": None, "Days": None, "What it controls": None} if tab == "Settings" else dict(schema.tabs(p)[tab])
    if isinstance(row, list):   # `aa pulse` gives append_rows in column order
        row = dict(zip(kinds, row))
    out = {}
    for col, v in row.items():
        known(p, tab, col, kinds)
        if v not in (None, ""):
            out[col] = tracker.typed(v, kinds[col]) if kinds[col] == "money" else str(tracker.typed(v, kinds[col])) if kinds[col] == "date" else v
    return out


def known(p, tab, col, cols):
    if col in schema.hidden(p, tab):
        raise UserError(f"'{col}' isn't kept on the team's tracker: amounts go on the owners' page only. Leave it out.")
    if col not in cols:
        raise UserError(f"The {tab} tab has no '{col}' column")


def new_rows(p, tab, rows):
    """Writes that add rows. They carry no version, so the database refuses any row that's already there."""
    if tab not in TABS or tab == "Settings":
        raise UserError(f"Rows can't be added to '{tab}'")
    ops, seen = [], set()
    for n, row in enumerate(rows):
        d = _clean(p, tab, row)
        if tab == "Activity":
            if not d.get("Action"):
                raise UserError("An Activity row needs an Action")
            digest = hashlib.sha256(json.dumps([n, d], sort_keys=True, default=str).encode()).hexdigest()[:10]
            key = f"{d.get('When', '')}-{digest}".replace(" ", "T")
        else:
            key = str(d.get(KEYS[tab], "")).strip()
            if not key:
                raise UserError(f"A new {tab} row needs a {KEYS[tab]}")
        at = address(tab, key) if tab != "Activity" else f"activity/{doc_id(key)}"
        if at in seen:
            raise UserError(f"{key} is in that list twice")
        seen.add(at)
        ops.append({"op": "set", "path": at, "data": d})
    return ops


def cut(ops):
    return [ops[i:i + BATCH] for i in range(0, len(ops), BATCH)]


def batches(ops):
    return {"send_each_list_with_db_write": cut(ops)}


def documents(files):
    """Whatever db_list, db_query or db_get saved: one JSON object per line, among lines that aren't documents."""
    out = []
    for f in files:
        if not os.path.exists(f):
            raise UserError(f"Can't find {f}")
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        try:
            whole = json.loads(text)
            found = whole if isinstance(whole, list) else whole.get("docs") or whole.get("documents") or [whole]
        except ValueError:
            found = []
            for line in text.splitlines():
                try:
                    found.append(json.loads(line))
                except ValueError:
                    continue
        for d in found:
            if isinstance(d, dict) and d.get("tooLarge"):
                raise UserError(f"One row is too large to read ({d.get('id')}). Shorten its notes on the page.")
            if isinstance(d, dict) and isinstance(d.get("data"), dict):
                out.append(d)
    return out


def tab_of(row):
    # Bookings, tasks and activity all name their trip too, so Trips is the last to be tried.
    for tab, mark in (("Bookings", "Booking ID"), ("Settings", "Rule"), ("Content", "Channel"), ("Tasks", "Task"), ("Activity", "Action"), ("Trips", "Trip ID")):
        if mark in row:
            return tab
    return None


def grid(p, files):
    """The page's rows as the same grid a spreadsheet gives: {"Trips": [[headings], [row], …], …}"""
    tabs = schema.tabs(p)
    out = {t: [[c for c, _ in tabs[t]]] for t in ("Trips", "Bookings", "Tasks", "Content")}
    out["Settings"] = [["Rule", "Days", "What it controls"]]
    for d in documents(files):
        t = tab_of(d["data"])
        if t in out:
            out[t].append(["" if d["data"].get(c) is None else str(d["data"].get(c)) for c in out[t][0]])
    return out


def change(p, tab, rid, values, files, replace=False):
    """One write that changes a row, checked against the copy just read. The version stops it if someone got there first."""
    if tab not in schema.ID_COLUMN:
        raise UserError(f"Rows on {tab} can't be edited here")
    hit = [d for d in documents(files) if tab_of(d["data"]) == tab and str(d["data"].get(KEYS[tab])) == rid]
    if len(hit) != 1:
        raise UserError(f"That file doesn't hold the {tab} row '{rid}'. Read it again with db_get at {address(tab, rid)}, saved to a file.")
    now, wrote, kept = hit[0]["data"], {}, []
    cols = {c for c, _ in schema.tabs(p)[tab]}
    free = schema.FREE.get(tab, set())
    for col, v in values.items():
        known(p, tab, col, cols)
        old = str(now.get(col) or "").strip()
        if old and old != str(v) and not replace and col not in free:
            kept.append(f"{col} already says '{old}'")
            continue
        wrote[col] = _clean(p, tab, {col: v}).get(col, "")
    ops = [{"op": "update", "path": address(tab, rid), "data": wrote, "ifVersion": hit[0].get("version")}] if wrote else []
    return dict(batches(ops) if ops else {}, left_alone=kept)


def export(p, data, folder):
    """Move a whole tracker (the grid a spreadsheet gives) onto a new page: one file per row, listed for db_write_files."""
    os.makedirs(folder, exist_ok=True)
    if os.listdir(folder):
        raise UserError(f"{folder} isn't empty. Choose a new folder.")
    ops = []
    for tab in ("Trips", "Bookings", "Tasks", "Content"):
        ops += new_rows(p, tab, schema.rows(p, data.get(tab), tab))
    # Timing the team never changed keeps coming from the profile, so only their own changes need a row.
    live = {r: v for r, v in schema.live_rules(p, data.get("Settings")).items() if (v["days"], v["on"]) != (p["rules"][r]["days"], p["rules"][r]["on"])}
    ops += [{"op": "set", "path": address("Settings", r), "data": {"Rule": r, "Days": v["days"] if v["on"] else "off", "What it controls": v["what"]}}
            for r, v in live.items()]
    files = []
    for i, o in enumerate(ops, 1):
        f = os.path.join(os.path.abspath(folder), f"{i:04d}.json")
        with open(f, "w", encoding="utf-8") as fh:
            json.dump(o["data"], fh, ensure_ascii=False)
        files.append({"op": "set", "path": o["path"], "file_path": f})
    counts = {t: sum(o["path"].startswith(t.lower() + "/") for o in ops) for t in ("Trips", "Bookings", "Tasks", "Content", "Settings")}
    return {"rows": counts, "send_each_list_with_db_write_files": [files[i:i + BATCH] for i in range(0, len(files), BATCH)]}
