"""Everything around the profile: what the assistant can and can't do with this agency's tools, setup progress,
email templates, schedules, and the pack that sets up a teammate's computer."""
import hashlib, json, os, re, shutil, sys, zipfile
from datetime import date, datetime, timedelta

from . import ROOT, VERSION, UserError, browser, home, owners, profile, render, schema, starter, theme, tracker
from . import tools as toolbox

STEPS = [
    ("profile", "Agency, team and how you work"), ("voice", "How your emails sound"), ("brand", "Logo, colors and fonts"),
    ("tools", "Connect your tools"), ("tracker", "Create the trip tracker"), ("pages", "Client trip pages and blog"),
    ("backfill", "Add your current trips"), ("dry_run", "Practice run, nothing drafted"), ("schedule", "Turn on the daily helpers"),
    ("team", "Set up teammates")]
DAYS = {"mondays": "1", "tuesdays": "2", "wednesdays": "3", "thursdays": "4", "fridays": "5", "saturdays": "6", "sundays": "0",
        "weekdays": "1-5", "every day": "*", "daily": "*"}
SHARED = ("agency.json", "voice.md", "email-map.md", "entry-overrides.json")   # what a teammate's computer needs
SHARED_DIRS = ("brand", "emails", "library")


# --- a stable copy of the engine in the agency folder

def stamp(folder):
    h = hashlib.sha1()
    for d, dirs, files in sorted(os.walk(folder)):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for f in sorted(files):
            if f.endswith(".pyc") or f == ".stamp":
                continue
            with open(os.path.join(d, f), "rb") as fh:
                h.update(os.path.relpath(os.path.join(d, f), folder).encode() + fh.read())
    return h.hexdigest()


def app_dir():
    return os.path.join(home(), "app")


def install():
    """Copy the engine out of the plugin. Plugin folders move with every update; scheduled helpers and saved
    permissions need one path that never changes."""
    app = app_dir()
    if not os.path.exists(profile.path("agency.json")):
        up_to_date()   # a computer that's just being set up has nothing to catch up on
    # Its own copy, or a chat that was already open when a newer version arrived: that one mustn't put the old copy back.
    if os.path.realpath(ROOT) == os.path.realpath(app) or number(copied()) > number(VERSION):
        launcher()
        return app
    now, mark = stamp(ROOT), os.path.join(app, ".stamp")
    if os.path.exists(mark) and open(mark).read() == now:
        launcher()
        return app
    os.makedirs(home(), exist_ok=True)
    tmp, old = app + ".new", app + ".old"
    for d in (tmp, old):
        shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(ROOT, tmp, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    with open(os.path.join(tmp, ".stamp"), "w") as f:
        f.write(now)
    if os.path.exists(app):
        os.rename(app, old)
    os.rename(tmp, app)
    shutil.rmtree(old, ignore_errors=True)
    launcher()
    return app


def launcher():
    """One short command that never moves: ~/AdvisorAssistant/aa"""
    py, script = sys.executable or "python3", os.path.join(app_dir(), "engine", "aa.py")
    sh, h = os.path.join(home(), "aa"), home()
    for path, text in ((sh, f'#!/bin/sh\nADVISOR_ASSISTANT_HOME="{h}" exec "{py}" "{script}" "$@"\n'),
                       (sh + ".cmd", f'@set "ADVISOR_ASSISTANT_HOME={h}"\r\n@"{py}" "{script}" %*\r\n')):
        if path.endswith(".cmd") and os.name != "nt":
            continue
        if not os.path.exists(path) or open(path, newline="").read() != text:
            with open(path, "w", newline="") as f:
                f.write(text)
            os.chmod(path, 0o755)


def command():
    f = os.path.join(home(), "aa")
    default = os.path.join(os.path.expanduser("~"), "AdvisorAssistant", "aa")
    return "~/AdvisorAssistant/aa" if f == default else f'"{f}"' if " " in f else f


# --- new versions, which can arrive without anyone installing them

def number(version):
    return tuple(int(x) for x in re.findall(r"\d+", version)[:3])


def copied():
    f = os.path.join(app_dir(), ".claude-plugin", "plugin.json")
    return profile.read_json(f)["version"] if os.path.exists(f) else ""


def up_to_date():
    """Remember that this computer has been brought up to date with the version that's running."""
    profile.write_json(profile.path("version.json"), {"done": VERSION})
    return f"This computer is up to date with version {VERSION}."


def news(p, book, today):
    """Said once a day at the end of a job, until the advisor has the update finished: the plugin can update itself, the settings can't."""
    f = profile.path("version.json")
    seen = profile.read_json(f) if os.path.exists(f) else {}
    if book in ("setup", "join-team", "update") or number(seen.get("done", "")) >= number(VERSION) or seen.get("told") == today.isoformat():
        return ""
    profile.write_json(f, dict(seen, told=today.isoformat()))
    return (f"\n\n---\n\n# One more thing: a new version is in\n\nAdvisor Assistant {VERSION} is on this computer, and the update isn't finished. Do the job above first, all of it. "
            f"Then add one sentence at the end of your answer or summary: a new version is in, and {p['me']['first_name']} can say \"finish the assistant update\" in a chat when it suits them. "
            f"Don't start the update yourself. If they say yes in this chat, run `{command()} brief update`.\n")


# --- what playbooks can refer to

def context(p):
    has = {slot: p["tools"][slot]["id"] not in ("none", "") for slot in toolbox.SLOTS}
    sources = list(dict.fromkeys(p["tools"][s]["name"] for s in ("crm", "itinerary") if has[s]))
    others = [m for m in p["team"] if m["id"] != p["me"]["id"]]
    return dict(p, aa=command(), sources=" and ".join(sources), home=home(), version=VERSION, has=has, phases=p["process"]["phases"],
                tracker={"id": tracker.where(p), "ranges": ", ".join(schema.ranges(p)),
                         "columns": ", ".join(f"{k} = \"{v}\"" for k, v in (p["tools"]["tracker"].get("columns") or {}).items())},
                owner_names=", ".join(m["first_name"] for m in p["team"] if m["role"] == "owner"),
                owners_page=(owners.where(p) if p["me"]["is_owner"] else {}) or {"slug": "", "link": ""},
                has_voice_guide=os.path.exists(profile.path("voice.md")), has_my_voice=os.path.exists(profile.path("my-voice.md")),
                has_library=os.path.exists(profile.path("library", "library.json")),
                without_assistant=", ".join(m["first_name"] for m in p["team"] if p["process"]["assistant_users"] and m["id"] not in p["process"]["assistant_users"]),
                support_names=", ".join(m["first_name"] for m in p["team"] if m["role"] == "support"),
                example_people=[m for m in p["team"] if m["id"] in p["voice"]["examples_from"]],
                step_keys=", ".join(f"`{k}` ({v})" for k, v in p["process"]["phases"].items() if k not in ("future", "closed", "lost")) + ", `any`",
                trip_types=", ".join(p["process"]["trip_types"]),
                others=others, other_names=", ".join(m["first_name"] for m in others),
                shared_jobs=", ".join(profile.SHAREABLE[j] for j in p["process"]["support_jobs"]))


def last_run(name):
    """When a helper last finished on this computer, so it knows how far back to look."""
    f = profile.path("runs.json")
    runs = profile.read_json(f) if os.path.exists(f) else {}
    now = datetime.now()
    last = datetime.fromisoformat(runs[name]) if name in runs else None
    since = last - timedelta(hours=1) if last else now - timedelta(days=1)
    return {"last_finished": last.isoformat(" ", "minutes") if last else "never", "look_back_to": since.isoformat(" ", "minutes")}


def finished(name):
    if name not in playbooks():
        raise UserError(f"No playbook called '{name}'")
    f = profile.path("runs.json")
    now = datetime.now().isoformat(" ", "minutes")
    profile.write_json(f, dict(profile.read_json(f) if os.path.exists(f) else {}, **{name: now}))
    return {"finished": name, "at": now}


def brief(p, name, short=False):
    if name.startswith("_"):
        raise UserError(f"'{name}' is a shared part, not a playbook")
    return render.render_file(name, dict(context(p), without_shared=short))


def playbooks():
    return sorted(f[:-3] for f in os.listdir(render.PLAYBOOKS) if f.endswith(".md") and not f.startswith("_"))


# --- email templates: the agency's own wording wins

EMAILS = os.path.join(ROOT, "emails")


EMAIL_ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def standard_ids():
    return sorted(f[:-3] for f in os.listdir(EMAILS) if f.endswith(".md"))


def own_ids():
    d = profile.path("emails")
    return sorted(f[:-3] for f in os.listdir(d) if f.endswith(".md") and EMAIL_ID.fullmatch(f[:-3])) if os.path.isdir(d) else []


def email_ids():
    """The standard emails, plus any other kind this agency sends."""
    return sorted(set(standard_ids()) | set(own_ids()))


def _head(text):
    """The heading block of a template (use, stage, to, subject), and the rest."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return (dict(re.findall(r"^(\w+): *(.*)$", m.group(1), re.M)), text[m.end():]) if m else ({}, text)


def email(p, name):
    if name not in email_ids():
        raise UserError(f"No email template called '{name}'. Choices: {', '.join(email_ids())}")
    own, standard = profile.path("emails", name + ".md"), os.path.join(EMAILS, name + ".md")
    text = ""
    if os.path.exists(standard):
        with open(standard, encoding="utf-8") as f:
            text = render.render(f.read(), context(p), f"email {name}")
    if not os.path.exists(own):
        return text
    with open(own, encoding="utf-8") as f:
        mine = f.read()
    # One wording serves the whole team, so whoever is writing is filled in here.
    me = p["me"]
    for label, v in ((r"(?:my|your) first name", me["first_name"]), (r"(?:my|your)(?: full)? name", me["name"]), (r"(?:my|your) sign-?off", me["signoff"]),
                     (r"booking link", p["process"]["booking_link"]), (r"agency number", p["agency"].get("agency_number"))):
        if v:
            mine = re.sub(r"\[" + label + r"\]", lambda _, v=v: v, mine, flags=re.I)
    head = re.match(r"---\n.*?\n---\n", text or mine, re.S)
    return (head.group(0) if head else "") + f"\n(This is {p['agency']['short_name']}'s own wording. Keep it, its greeting and its sign-off; fill in the brackets. If it has a Subject line, that one wins over the one above.)\n\n" + _head(mine)[1]


def email_list(p):
    """Every kind of email, in the order a trip runs. An agency's own kinds sit beside the standard ones."""
    out, standard, own = [], standard_ids(), own_ids()
    order = list(p["process"]["phases"]) + ["any"]
    for i in email_ids():
        mine = ""
        if i in own:
            with open(profile.path("emails", i + ".md"), encoding="utf-8") as f:
                mine = f.read()
        if i in standard:
            with open(os.path.join(EMAILS, i + ".md"), encoding="utf-8") as f:
                head = _head(f.read())[0]
        else:
            head = _head(mine)[0]
        stage = head.get("stage", "any").strip().lower()
        stage = next((k for k in order if stage in (k, p["process"]["phases"].get(k, "").lower())), "any")
        row = {"id": i, "step": p["process"]["phases"].get(stage, "Any time"), "use": head.get("use", "(no description: add a heading block)"),
               "wording": "standard" if i not in own else "agency's own" if i in standard else "agency's own, an extra kind"}
        versions = re.findall(r"^## When: *(.+?) *$", mine, re.M)
        out.append((order.index(stage), i, dict(row, versions=versions) if versions else row))
    return [r for _, _, r in sorted(out, key=lambda x: x[:2])]


# --- what this agency gets with its tools

def capabilities(p):
    t, has = p["tools"], {s: p["tools"][s]["id"] not in ("none", "") for s in toolbox.SLOTS}
    out = []

    def say(job, how, note=""):
        out.append({"job": job, "how": how, **({"note": note} if note else {})})
    auto = t["email"]["id"] != "other"
    say("Morning check and drafts", "runs by itself" if auto else "works in Chrome while you're signed in", "Your computer has to be awake with Claude open." if auto else f"{t['email']['name']} has no Claude connection, so it's slower and needs your computer on and signed in.")
    say("Client and supplier inbox", "runs by itself" if auto else "works in Chrome while you're signed in", "Your computer has to be awake with Claude open." if auto else "")
    say("New inquiries from your website form", "from the notices in your email" + (", and from Chrome while you're signed in" if t["crm"]["access"] == "browser" and t["crm"]["id"] != "clientbase" else ""),
        f"{p['intake']['first_name']} takes these for the team, so each one is answered once." if len(p["team"]) > 1 else "")
    if t["crm"]["access"] == "connector":
        say("Recording payments", "runs by itself")
    elif has["crm"]:
        say("Recording payments", "from payment emails, and from Chrome while you're signed in", f"{t['crm']['name']} has no Claude connection.")
    else:
        say("Recording payments", "from payment emails only", "Payments that don't email you have to be typed into the tracker.")
    if has["itinerary"]:
        say(f"Adding confirmations to {t['itinerary']['name']}", "runs by itself" if t["itinerary"]["access"] == "connector" else "works in Chrome while you're signed in")
    else:
        say("Adding confirmations", "to the tracker only", "No itinerary builder is set.")
    say("Client trip page on their phone", {"page": "built and previewed for you; you say when it goes live", "tool": f"uses {t['itinerary']['name']}'s own client link", "document": "sent as a document"}[p["process"]["client_itinerary"]])
    say("Proposals", f"written up for you to check, then typed into {t['itinerary']['name']}" if p["process"]["proposals_in"] == "itinerary" else "made in your brand", "" if os.path.exists(profile.path("library", "library.json")) else "They get better once your past trips are in the library.")
    say("Client profiles from calls", f"from {t['notes']['name']}" if has["notes"] else "you paste in your notes")
    say("Hotel, restaurant and supplier research", "on request")
    say("Entry requirements", "drafted, with a check on official sites first" if p["agency"]["client_passport"] == "US" else "researched each time", "" if p["agency"]["client_passport"] == "US" else "The built-in rules cover US passports only.")
    say("Offering call times", "from your calendar" if has["calendar"] else "you add the times")
    say("Commission follow-up", "flags unpaid commission and drafts the chase" if p["process"]["commissions_tracked"] else "off")
    if p["process"]["commissions_tracked"] and has["commission"]:
        say(f"Entering bookings in {t['commission']['name']}", "listed for you each morning; on request, typed in for you in Chrome while you're signed in", "It never saves the form until you've looked at it.")
    if len(p["team"]) > 1 and p["me"]["is_owner"] and p["process"]["owner_overview"]:
        say("What's stuck across the team", "in your morning summary", "It looks at colleagues' trips but never drafts on them.")
    c = p["content"]
    if c["on"]:
        what = " and ".join(x for x, y in (("a blog post", c["blog"]), ("an Instagram post", c["instagram"])) if y)
        sched = [t[s]["name"] for s, y in (("website", c["blog"]), ("social", c["instagram"])) if y and has[s]]
        say("Weekly marketing", f"drafts {what} each week for approval", f"Schedules approved pieces in {' and '.join(sched)}." if sched else "You post the approved pieces yourself.")
    else:
        say("Weekly marketing", "off")
    return out


def doctor(p):
    """What's right and wrong on this computer, plus what only Claude can test (its own connections)."""
    good, fix, ask = [f"Advisor Assistant {VERSION}, Python {sys.version.split()[0]}", f"Set up for {p['me']['name']} at {p['agency']['name']}"], [], []
    if p["brand"]["logo"]:
        theme.file(p["brand"]); good.append("Logo found")
    else:
        fix.append("No logo yet, so pages show the agency's name in type (optional)")
    (good if browser.find() else fix).append("Chrome or Edge found" if browser.find() else "Chrome or Edge isn't installed: Instagram slides and PDFs can't be made")
    ref = tracker.where(p)
    if not ref:
        fix.append("No trip tracker yet")
    elif p["tools"]["tracker"]["id"] == "excel":
        try:
            n = len(schema.rows(p, tracker.read(p).get("Trips"), "Trips"))
            good.append(f"Tracker opens ({n} trips)")
        except UserError as e:
            fix.append(str(e))
    if p["process"]["client_itinerary"] == "page":
        from . import publish
        have = os.path.exists(publish.key_file()) or os.environ.get("NETLIFY_AUTH_TOKEN")
        (good if have else fix).append("Netlify key saved" if have else "Netlify isn't connected on this computer, so trip pages can't be published")
        if not p["tools"]["page_host"].get("site_id"):
            fix.append("The trip-page site hasn't been created")
    if p["content"]["on"] and p["content"]["blog"] and p["tools"]["website"]["id"] == "netlify-journal" and p["me"]["runs_marketing"]:
        from . import publish
        if p["process"]["client_itinerary"] != "page" and not (os.path.exists(publish.key_file()) or os.environ.get("NETLIFY_AUTH_TOKEN")):
            fix.append("Netlify isn't connected on this computer, so journal posts can't be published")
        (good if p["tools"]["website"].get("site_id") else fix).append("Journal site ready" if p["tools"]["website"].get("site_id") else "The journal site hasn't been created")
    if ref and p["tools"]["tracker"]["id"] == "claude-page":
        ask.append({"check": "Tracker page", "how": f"Call db_list on {ref} for `trips`, limit 1", "if_missing": "Its owner gives this person Contributor access from the page's Share menu. If db_list isn't one of your tools here, this tracker can't be used from this session."})
    seen = set()
    for slot, (label, _, _) in toolbox.SLOTS.items():
        t = p["tools"][slot]
        if t["access"] == "connector" and t["connector"] not in seen:
            seen.add(t["connector"])
            m, _ = toolbox.guide(slot, t["id"])
            ask.append({"check": f"{t['connector']} connector", "how": "Do one small read with it", "if_missing": m.get("connect", "")})
        elif t["access"] == "browser" and t["url"] not in seen:
            seen.add(t["url"])
            ask.append({"check": f"{t['name']} in Chrome", "how": f"Open {t['url']} in the advisor's Chrome and see whether it's signed in", "if_missing": "Ask them to sign in. Never type a password."})
    return {"good": good, "fix": fix, "claude_must_check": ask}


# --- setup progress, so setup can stop and pick up later

def progress():
    f = profile.path("setup.json")
    return profile.read_json(f) if os.path.exists(f) else {"done": {}, "notes": {}}


def status():
    s = progress()
    nxt = next((k for k, _ in STEPS if k not in s["done"]), None)
    return {"steps": [{"step": k, "what": w, "done": s["done"].get(k), **({"note": s["notes"][k]} if s["notes"].get(k) else {})} for k, w in STEPS],
            "next": nxt, "home": home(), "profile_exists": os.path.exists(profile.path("agency.json")),
            **({"starter_file": "opened, not used yet: run `starter show`"} if starter.waiting() else {})}


def mark(step, today, note="", undo=False):
    if step not in dict(STEPS):
        raise UserError(f"No setup step '{step}'. Steps: {', '.join(k for k, _ in STEPS)}")
    s = progress()
    if undo:
        s["done"].pop(step, None)
    else:
        s["done"][step] = today.isoformat()
    s["notes"][step] = note
    profile.write_json(profile.path("setup.json"), s)
    return status()


# --- schedules

def crons(text):
    """'weekdays 09:00, 13:30' -> ['0 9 * * 1-5', '30 13 * * 1-5'] (one per distinct minute)."""
    m = re.fullmatch(r"\s*([A-Za-z ]+?)\s+([\d:, ]+)", text or "")
    day = DAYS.get(m.group(1).lower()) if m else None
    times = re.findall(r"(\d{1,2}):(\d{2})", m.group(2)) if m else []
    if day is None or not times or any(int(h) > 23 or int(mi) > 59 for h, mi in times):
        raise UserError(f"Can't read the schedule '{text}'. Write it like: weekdays 07:00  or  Mondays 08:00")
    by_min = {}
    for h, mi in times:
        by_min.setdefault(int(mi), []).append(str(int(h)))
    return [f"{mi} {','.join(hs)} * * {day}" for mi, hs in sorted(by_min.items())]


def schedules(p):
    jobs = [("daily", "Morning trip check", "daily-pulse"), ("inbox", "Inbox helper", "inbox")]
    c = p["content"]
    if p["me"]["runs_marketing"] and owners.where(p):
        jobs.append(("owners", "Weekly sales update", "owners"))
    if c["on"] and p["me"]["runs_marketing"]:
        jobs.append(("content_draft", "Weekly marketing drafts", "content"))
        if any(p["tools"][s]["id"] != "none" for s, y in (("website", c["blog"]), ("social", c["instagram"])) if y):
            jobs.append(("content_schedule", "Marketing approvals", "content-schedule"))
    out = []
    for key, title, book in jobs:
        for n, cron in enumerate(crons(p["schedule"][key]), 1):
            out.append({"name": f"{p['agency']['short_name']}: {title}" + (f" ({n})" if n > 1 else ""), "when": p["schedule"][key], "cron": cron,
                        "prompt": f"Run this command and follow the instructions it prints, exactly:\n\n{command()} brief {book}\n\n"
                                  "It is the advisor's own Advisor Assistant playbook. If the command fails, tell the advisor what it said and stop."})
    return out


# --- teammates

def pack(p, out):
    if not p["me"]["is_owner"]:
        raise UserError("Only the agency owner makes the team pack, so everyone gets the same settings.")
    if os.path.exists(out):
        raise UserError(f"{out} already exists. Choose another name.")
    names = []
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in SHARED:
            if os.path.exists(profile.path(n)):
                z.write(profile.path(n), n); names.append(n)
        for d in SHARED_DIRS:
            for r, _, fs in os.walk(profile.path(d)):
                for f in sorted(fs):
                    if not f.startswith("."):
                        rel = os.path.relpath(os.path.join(r, f), home()).replace(os.sep, "/")
                        z.write(os.path.join(r, f), rel); names.append(rel)
    return {"file": os.path.abspath(out), "contains": names,
            "left_out": "client trips, trip pages, the Netlify key and anything about this computer"}


def join(zip_path):
    try:
        z = zipfile.ZipFile(zip_path)
    except (OSError, zipfile.BadZipFile):
        raise UserError(f"{zip_path} isn't a team pack")
    with z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        bad = [n for n in names if ".." in n.split("/") or n.startswith("/") or "\\" in n or ":" in n
               or not (n in SHARED or n.split("/")[0] in SHARED_DIRS and "/" in n)]
        if bad or "agency.json" not in names:
            raise UserError("That file isn't a team pack from the agency owner, so I didn't open it" + (f" (unexpected: {bad[0]})" if bad else ""))
        raw = json.loads(z.read("agency.json").decode("utf-8"))
        cur = profile.path("agency.json")
        if os.path.exists(cur) and profile.read_json(cur).get("agency", {}).get("name") != raw["agency"].get("name"):
            raise UserError(f"This computer is already set up for {profile.read_json(cur)['agency']['name']}. I didn't change anything.")
        for n in names:
            dst = profile.path(*n.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as f:
                f.write(z.read(n))
    p = profile.save(raw)
    today = date.today()
    for step in ("profile", "voice", "brand", "team") + (("tracker",) if p["tools"]["tracker"].get("file_id") else ()):
        mark(step, today, "from the team pack")
    return {"agency": p["agency"]["name"], "files": len(names), "team": [{"id": m["id"], "name": m["name"], "role": m["role"]} for m in p["team"]],
            "next": "Run: me <your id>"}
