#!/usr/bin/env python3
"""Advisor Assistant command line. Claude runs this; advisors don't need to.

Run it with no arguments, or `aa.py <command> -h`, for help.
"""
import argparse, json, os, re, sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from aalib import UserError, agency, browser, carousel, entry, home, journal, library, owners, profile, proposal, publish, pulse, schema, starter, tracker, trip_page, webtracker  # noqa: E402
from aalib import tools as toolbox  # noqa: E402


def show(x):
    print(x if isinstance(x, str) else json.dumps(x, indent=2, ensure_ascii=False, default=str))


def value(text):
    try:
        return json.loads(text)
    except ValueError:
        return text


def pairs(items):
    out = {}
    for i in items:
        k, eq, v = i.partition("=")
        if not eq:
            raise UserError(f"'{i}' should look like name=value")
        out[k.strip()] = v
    return out


def pages():
    return profile.path("trip-pages")


def brief(a):
    agency.install()
    book = a.playbook
    if book == "setup" or not os.path.exists(profile.path("agency.json")):
        # Setup has to work before there's a profile, so it isn't rendered through one.
        from aalib import render
        if book not in ("setup", "join-team"):
            print("(This computer isn't set up yet, so here is setup instead.)\n")
            book = "setup"
        known = {}
        if os.path.exists(profile.path("agency.json")):
            try:
                known = agency.context(profile.load())
            except UserError as e:
                known = {"profile_problem": str(e)}
        base = {"aa": agency.command(), "home": home(), "profile_problem": "", "has_profile": bool(known.get("agency")),
                "me": None, "is_group": False}
        return render.render_file(book, dict(base, **known))
    p = profile.load()
    return agency.brief(p, book, a.short) + agency.news(p, book, date.today())


def into(cur, key):
    """One step down a setting's name. In the team list a person's id works as well as their number: team.theo.phone"""
    if not isinstance(cur, list):
        return key
    n = int(key) if key.isdigit() else next((i for i, x in enumerate(cur) if isinstance(x, dict) and x.get("id") == key), -1)
    if not 0 <= n < len(cur):
        raise UserError(f"Nothing called '{key}' in that list")
    return n


def add_rules(raw, rules):
    """The agency's own rules. One that starts with the same **heading** takes the old one's place, so nothing is said twice."""
    def heading(r):
        m = re.match(r"\s*\*\*(.+?)\*\*", r)
        return re.sub(r"\W+", " ", m.group(1)).strip().lower() if m else None
    have, done = raw.setdefault("process", {}).setdefault("extra_rules", []), []
    for r in rules:
        at = [i for i, x in enumerate(have) if heading(r) and heading(x) == heading(r)]
        if at:
            have[at[0]] = r
        elif r not in have:
            have.append(r)
        done.append(("replaced" if at else "added") + f": {r[:60]}")
    return done


def profile_cmd(a):
    f = profile.path("agency.json")
    if a.what == "options":
        return {"tools": toolbox.catalog(), "steps_of_a_trip": {k: {"usual_name": profile.PHASE_LABELS[k], "means": v} for k, v in profile.PHASE_MEANING.items()},
                "jobs_support_can_take": {j: {"what": w, "on_by_default": j in profile.DEFAULTS["process"]["support_jobs"]} for j, w in profile.SHAREABLE.items()},
                "timing_rules": {r: {"days": d, "on": on, "what": w} for r, (d, on, w) in profile.RULES.items()},
                "defaults_for_everything_else": {k: v for k, v in profile.DEFAULTS.items() if k not in ("tools", "rules")}}
    if a.what == "import":
        if not a.values:
            raise UserError("Give the file to import")
        if os.path.exists(f) and not a.replace:
            raise UserError("There's already a profile here. Use `profile set` to change it, or add --replace.")
        raw = profile.read_json(a.values[0])
        agency.install()
        profile.save(raw)
        return {"saved": f}
    if a.what == "set":
        raw = profile.read_json(f)
        for k, v in pairs(a.values).items():
            cur, parts = raw, k.split(".")
            for x in parts[:-1]:
                cur = cur[into(cur, x)] if isinstance(cur, list) else cur.setdefault(x, {})
            cur[into(cur, parts[-1])] = value(v)
        profile.save(raw)
        return {"saved": f, "changed": a.values}
    if a.what == "rule":
        if not a.values:
            raise UserError('Usage: profile rule "**Heading:** the rule in plain words" …')
        raw = profile.read_json(f)
        done = add_rules(raw, a.values)
        profile.save(raw)
        return {"saved": f, "rules": done}
    p = profile.load()
    if a.what == "check":
        return {"ok": True, "agency": p["agency"]["name"], "team": [m["name"] for m in p["team"]]}
    if a.values:
        from aalib import render
        v = render.look(p, a.values[0])
        if v is render.MISSING:
            raise UserError(f"No setting called '{a.values[0]}'")
        return v
    return {k: v for k, v in p.items() if not k.startswith("_")}


def tracker_cmd(a):
    p = profile.load()
    x = a.args

    def need(n, usage):
        if len(x) < n:
            raise UserError(f"Usage: tracker {usage}")
    web = p["tools"]["tracker"]["id"] == "claude-page"
    if a.what == "new" and web:
        need(1, "new <index.html>")
        return webtracker.page(p, os.path.abspath(os.path.expanduser(x[0])), a.practice)
    if a.what == "move":
        need(2, "move <old tracker.json> <new empty folder>")
        if not web:
            raise UserError("'move' puts an old tracker onto a tracker page. This agency's tracker is a spreadsheet.")
        return webtracker.export(p, profile.read_json(x[0]), os.path.abspath(os.path.expanduser(x[1])))
    if web and a.what == "read":
        need(1, "read <file from db_list> …")
        return webtracker.grid(p, x)
    if web and a.what == "append":
        need(2, "append <tab> <rows.json>")
        rows = profile.read_json(x[1])
        return webtracker.batches(webtracker.new_rows(p, x[0], rows if isinstance(rows, list) else [rows]))
    if web and a.what == "set":
        need(3, "set <tab> <row id> <column>=<value> … --row <file from db_get>")
        if not a.row:
            raise UserError("Read the row with db_get first (as_file true), then add --row \"<that file>\"")
        return webtracker.change(p, x[0], x[1], pairs(x[2:]), [a.row], a.replace)
    if a.what == "new":
        need(1, "new <file.xlsx>")
        return {"created": tracker.build(p, os.path.abspath(os.path.expanduser(x[0])))}
    if a.what == "use":
        need(1, "use <file, Google Sheets id or tracker page address>")
        return {"tracker": tracker.use(p, x[0], x[1] if len(x) > 1 else "")}
    if a.what == "where":
        return {"tracker": tracker.where(p) or "not set up yet", "ranges": schema.ranges(p)}
    if a.what == "columns":
        return {t: [{"column": schema.heading(p, c), "kind": k or "text"} for c, k in cols] for t, cols in schema.tabs(p).items()}
    if a.what == "read":
        return tracker.read(p)
    if a.what == "append":
        need(2, "append <tab> <rows.json>")
        rows = profile.read_json(x[1])
        return {"added": tracker.append(p, x[0], rows if isinstance(rows, list) else [rows])}
    need(3, "set <tab> <row id> <column>=<value> …")
    return tracker.set_cells(p, x[0], x[1], pairs(x[2:]), a.replace)


def owners_cmd(a):
    p, x = profile.load(), a.args

    def need(n, usage):
        if len(x) < n:
            raise UserError(f"Usage: owners {usage}")
    if a.what == "new":
        need(1, "new <index.html>")
        return owners.page(p, os.path.abspath(os.path.expanduser(x[0])), a.practice)
    if a.what == "use":
        need(2, 'use "<slug>" "<link>"')
        return owners.use(p, x[0].strip(), x[1].strip())
    if a.what == "where":
        return owners.where(p) or "not set up yet"
    if a.what == "sync":
        need(1, "sync <tracker.json> <files from db_list on the owners' page> …")
        return owners.sync(p, profile.read_json(x[0]), x[1:], a.tracker_rows or ())
    if a.what == "report":
        need(2, "report <year> <files from db_list on the owners' page> …")
        return owners.report(p, x[1:], x[0])
    need(2, 'set "<Trip ID>" <column>=<value> … --row <file from db_get>')
    if not a.row:
        raise UserError("Read the trip with db_get first (as_file true), then add --row \"<that file>\"")
    return owners.change(p, x[0], pairs(x[1:]), [a.row], a.replace)


def starter_cmd(a):
    if a.what == "show":
        return starter.show()
    if len(a.args) < (2 if a.what == "make" else 1):
        raise UserError("Usage: starter open <file.zip>, or starter make <folder> <new file.zip>")
    if a.what == "make":
        return starter.make(*(os.path.abspath(os.path.expanduser(x)) for x in a.args[:2]))
    agency.install()
    return starter.unpack(os.path.expanduser(a.args[0]))


def pulse_cmd(a):
    p = profile.load()
    if a.file:
        data = json.load(sys.stdin) if a.file == "-" else profile.read_json(a.file)
    else:
        data = tracker.read(p)
    if not isinstance(data, dict) or not data.get("Trips"):
        raise UserError("That file has no Trips tab. It should look like {\"Trips\": [[headings], [row], …], \"Bookings\": …, \"Tasks\": …, \"Settings\": …}")
    when = date.fromisoformat(a.today) if a.today else date.today()
    return pulse.overview(p, data, when) if a.cmd == "overview" else pulse.run(p, data, when, a.everyone)


def trip_cmd(a):
    p = profile.load()
    if a.what == "check":
        return {"ok": True, "missing": trip_page.check(profile.read_json(a.file))}
    return trip_page.build(p, a.file, pages(), a.passcode, a.slug, a.preview)


def publish_cmd(a):
    if a.what == "save-token":
        return publish.save_token()
    p = profile.load()
    if a.what == "status":
        return publish.status(p)
    if not a.name:
        raise UserError(f"Usage: publish {a.what} <name>")
    if a.what == "create-site":
        if not p["me"]["is_owner"]:
            raise UserError("Only the agency owner creates the site. Ask them for an updated team pack.")
        return publish.create_site(p, a.name)
    if a.what == "retire":
        return publish.retire(p, a.name)
    return {"stage": publish.stage, "live": publish.publish}[a.what](p, pages(), a.name)


def journal_cmd(a):
    p = profile.load()
    if a.what in ("due", "status", "refresh"):
        return {"due": journal.due, "status": journal.status, "refresh": journal.refresh}[a.what](p)
    if not a.name:
        raise UserError(f"Usage: journal {a.what} <{'name' if a.what in ('create-site', 'new', 'unschedule', 'remove') else 'post.md'}>")
    if a.what == "create-site":
        if not p["me"]["is_owner"]:
            raise UserError("Only the agency owner creates the site. Ask them for an updated team pack.")
        return journal.create_site(p, a.name)
    if a.what == "schedule":
        return journal.schedule(p, a.name, a.at)
    return {"new": journal.start, "preview": journal.preview, "unschedule": journal.unschedule, "remove": journal.remove}[a.what](p, a.name)


def entry_cmd(a):
    p = profile.load()
    return entry.check(a.destination, a.via, a.minors, a.passport or p["agency"]["client_passport"])


def library_cmd(a):
    if a.what == "add":
        p = profile.load()
        names = set()
        try:
            names = library.surnames(schema.rows(p, tracker.read(p).get("Trips"), "Trips")) if p["tools"]["tracker"]["id"] == "excel" else set()
        except UserError:
            pass
        names |= {n for n in (a.client_names or "").split(",") if n.strip()}
        return library.add(a.where, {n.strip() for n in names})
    if a.what == "places":
        return library.places(a.where or "", a.country or "", a.category or "")
    if a.what == "trips":
        return library.trips(a.where or "")
    return library.summary()


def me_cmd(a):
    f = profile.path("me.json")
    raw = profile.fill(profile.read_json(profile.path("agency.json")))
    ids = [m["id"] for m in raw["team"]]
    if a.id not in ids:
        raise UserError(f"No one on the team has the id '{a.id}'. Choices: {', '.join(ids)}")
    profile.write_json(f, dict(profile.read_json(f) if os.path.exists(f) else {}, advisor=a.id))
    return {"this_computer_belongs_to": next(m["name"] for m in raw["team"] if m["id"] == a.id)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", metavar="command")

    def cmd(name, fn, help, *args):
        s = sub.add_parser(name, help=help)
        s.set_defaults(fn=fn)
        for names, kw in args:
            s.add_argument(*names, **kw)
    opt = lambda *n, **k: (n, k)
    today = lambda a: date.today()
    cmd("brief", brief, "print the instructions for a job, written for this agency", opt("playbook"), opt("--short", action="store_true", help="leave out the shared rules, for a job run from inside another"))
    cmd("last-run", lambda a: agency.last_run(a.playbook), "when a helper last finished here, and how far back to look", opt("playbook"))
    cmd("finished", lambda a: agency.finished(a.playbook), "note that a helper has finished", opt("playbook"))
    cmd("list", lambda a: {"playbooks": agency.playbooks(), "emails": agency.email_ids()}, "list playbooks and email templates")
    cmd("how", lambda a: agency.render.render("{{do %s.%s}}" % (a.slot, a.job), agency.context(profile.load())), "how to do one job in this agency's tool", opt("slot"), opt("job"))
    cmd("email", lambda a: agency.email(profile.load(), a.id) if a.id else agency.email_list(profile.load()), "print an email template", opt("id", nargs="?"))
    cmd("pulse", pulse_cmd, "what's due today", opt("file", nargs="?"), opt("--today"), opt("--everyone", action="store_true"))
    cmd("overview", pulse_cmd, "every open trip in the agency: who leads it, whose move it is, what's stuck", opt("file", nargs="?"), opt("--today"))
    cmd("tracker", tracker_cmd, "create, read and edit the trip tracker", opt("what", choices=["new", "use", "where", "columns", "read", "append", "set", "move"]),
        opt("args", nargs="*"), opt("--replace", action="store_true"), opt("--row", help="tracker page only: the row as db_get just saved it"),
        opt("--practice", action="store_true", help="tracker page only: say on the page that its trips are made up"))
    cmd("owners", owners_cmd, "sales, budgets and commission, on a page only the owners can open", opt("what", choices=["new", "use", "where", "sync", "set", "report"]),
        opt("args", nargs="*"), opt("--row", help="the trip as db_get just saved it"), opt("--replace", action="store_true"), opt("--practice", action="store_true"),
        opt("--tracker-rows", nargs="+", help="the tracker's trips and bookings as db_list saved them, to move amounts off it"))
    cmd("entry", entry_cmd, "entry requirements for a trip", opt("destination"), opt("--via", default=""), opt("--minors", action="store_true"), opt("--passport"))
    cmd("entry-verified", lambda a: entry.verified(a.rule, today(a), pairs(a.changes)), "record that a rule was re-checked on its official site", opt("rule"), opt("changes", nargs="*"))
    cmd("library", library_cmd, "the agency's own past trips", opt("what", choices=["add", "places", "trips", "summary"]), opt("where", nargs="?"),
        opt("--country"), opt("--category"), opt("--client-names"))
    cmd("trip", trip_cmd, "check or build a client's trip page", opt("what", choices=["check", "build"]), opt("file"), opt("--slug"), opt("--passcode"), opt("--preview", action="store_true"))
    cmd("publish", publish_cmd, "put trip pages online", opt("what", choices=["save-token", "create-site", "stage", "live", "retire", "status"]), opt("name", nargs="?"))
    cmd("journal", journal_cmd, "the agency's own blog", opt("what", choices=["create-site", "new", "preview", "schedule", "unschedule", "due", "status", "remove", "refresh"]),
        opt("name", nargs="?"), opt("--at", help="approved time, like 2027-01-14 09:00"))
    cmd("proposal", lambda a: {"page": proposal.build(profile.load(), a.spec, a.out)}, "make a proposal page", opt("spec"), opt("out"))
    cmd("slides", lambda a: {"slides": carousel.build(profile.load(), a.spec, a.out)}, "make Instagram slides or story frames", opt("spec"), opt("out"))
    cmd("pdf", lambda a: {"pdf": browser.pdf(a.page, os.path.abspath(a.out))}, "turn a page into a PDF", opt("page"), opt("out"))
    cmd("profile", profile_cmd, "see or change the agency profile", opt("what", choices=["options", "import", "set", "rule", "show", "check"]), opt("values", nargs="*"), opt("--replace", action="store_true"))
    cmd("me", me_cmd, "say which advisor uses this computer", opt("id"))
    cmd("can-do", lambda a: agency.capabilities(profile.load()), "what works automatically with this agency's tools")
    cmd("doctor", lambda a: agency.doctor(profile.load()), "check this computer")
    cmd("up-to-date", lambda a: agency.up_to_date(), "remember that a new version's update is finished")
    cmd("setup-status", lambda a: agency.status(), "how far setup has got")
    cmd("setup-done", lambda a: agency.mark(a.step, today(a), a.note, a.undo), "tick off a setup step", opt("step"), opt("--note", default=""), opt("--undo", action="store_true"))
    cmd("schedules", lambda a: agency.schedules(profile.load()), "the scheduled helpers this computer should have")
    cmd("starter", starter_cmd, "what was prepared for this agency before setup", opt("what", choices=["open", "show", "make"]), opt("args", nargs="*"))
    cmd("team-pack", lambda a: agency.pack(profile.load(), os.path.abspath(os.path.expanduser(a.file))), "make the file that sets up a teammate", opt("file"))
    cmd("team-join", lambda a: (agency.install(), agency.join(os.path.expanduser(a.file)))[1], "set up this computer from a team pack", opt("file"))
    a = ap.parse_args()
    if not a.cmd:
        return ap.print_help()
    show(a.fn(a))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stdin):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        main()
    except UserError as e:
        sys.exit(str(e))
    except FileNotFoundError as e:
        sys.exit(f"Can't find the file {e.filename}")
    except BrokenPipeError:
        pass
