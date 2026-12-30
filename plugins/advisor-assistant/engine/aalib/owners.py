"""Sales, budgets and commission on a page of their own, so only the owners see them.

It's a second private artifact with its own database, one document per trip. Hiding a column on the shared tracker wouldn't
be private: anyone who can edit a page can read everything in its database. As in webtracker, Python only builds the page and
works out the exact writes for Claude to make.
"""
import html
import json
import os
import re

from . import ROOT, UserError, profile, schema, theme, tracker, webtracker
from .profile import phase_key
from .pulse import day

SHARED = ("Trip", "Advisor", "Phase", "Depart date", "Return date")   # copied from the tracker on every update
BOOKED = ("confirm", "connect", "commence", "capture", "closed")
PLANNING = ("inquiry", "consult", "curate")


def columns(p):
    trips = dict(schema.tabs(p)["Trips"])
    return [("Trip ID", None)] + [(c, trips[c]) for c in SHARED] + [
        ("Budget", "money"), ("Trip total", "money"), ("Fee", "money"), ("Commission expected", "money"), ("Commission received", "money"), ("Source", None), ("Notes", None)]


def _owner(p):
    if not p["me"]["is_owner"]:
        raise UserError("Sales, budgets and commission totals are for the agency's owners only.")


def _file():
    return profile.path("owners.json")   # never part of a team pack


def where(p):
    _owner(p)
    return profile.read_json(_file()) if os.path.exists(_file()) else {}


def use(p, ref, link):
    _owner(p)
    if not webtracker.SLUG.fullmatch(ref) or not link.startswith("https://claude.ai/"):
        raise UserError('Give both: aa owners use "<slug>" "<link>", as publish_files gave them')
    if ref == tracker.where(p):
        raise UserError("That's the team's tracker. The owners' page has to be a page of its own.")
    profile.write_json(_file(), {"slug": ref, "link": link})
    return where(p)


def page(p, out, practice=False):
    """Write the owners' page. Like the tracker it holds no figures itself."""
    _owner(p)
    ph = p["process"]["phases"]
    config = {"symbol": p["agency"]["currency_symbol"], "columns": columns(p), "everyone": [m["tracker_name"] for m in p["team"]],
              "booked": [ph[k] for k in BOOKED], "planning": [ph[k] for k in PLANNING]}
    return webtracker.write_page(p, out, "owners.html", f"{p['agency']['short_name']} Sales and Budgets", config, practice)


def _docs(p, files):
    return {d["data"]["Trip ID"]: d for d in webtracker.documents(files) if d["data"].get("Trip ID")}


def _typed(p, values):
    kinds, out = dict(columns(p)), {}
    for c, v in values.items():
        if c not in kinds:
            raise UserError(f"The owners' page has no '{c}' column. It has: {', '.join(kinds)}")
        out[c] = "" if v in (None, "") else tracker.typed(v, "money") if kinds[c] == "money" else str(tracker.typed(v, "date")) if kinds[c] == "date" else v
    return out


def sync(p, grid, files, raw=()):
    """What changed on the tracker, as writes for the owners' page, and which trips still have no amount.

    raw: the tracker's own rows as db_list saved them. Amounts typed there before they were private are moved: saved here
    first, then taken off the tracker."""
    _owner(p)
    trips, have = schema.rows(p, grid.get("Trips"), "Trips"), _docs(p, files)
    left, clear = {}, []
    for d in webtracker.documents(raw):
        r, tab = d["data"], webtracker.tab_of(d["data"])
        found = {c: r[c] for c in schema.AMOUNTS.get(tab, ()) if r.get(c) not in (None, "")}
        if not found:
            continue
        x = left.setdefault(r.get("Trip ID"), {"notes": [], "commission": 0})
        for c, v in found.items():
            if c == "Trip total":
                x["Trip total"] = tracker.typed(v, "money")
            elif c == "Commission expected":
                n = tracker.typed(v, "money")
                x["commission"] += n
                x["notes"].append(f"Commission on {r.get('Supplier') or r.get('Booking') or r.get('Booking ID')}: {n}")
            else:
                x["notes"].append(f"{c}: {tracker.typed(v, 'money')}")
        clear.append((r.get("Trip ID"), {"op": "update", "path": f"{tab.lower()}/{d.get('id') or webtracker.doc_id(r[webtracker.KEYS[tab]])}",
                      "data": {c: {"__delete__": True} for c in found}, "ifVersion": d.get("version")}))
    ops, look, slash = [], [], p["agency"]["slash_dates"]
    for f in trips:
        tid, phase = f["Trip ID"], phase_key(p, f.get("Phase"))
        now = have.get(tid, {}).get("data", {})
        if phase == "lost" and not now:
            continue
        dates = {c: day(f.get(c), slash) for c in ("Depart date", "Return date")}
        want = {c: (dates[c].isoformat() if dates.get(c) else "") if c in dates else f.get(c, "") for c in SHARED}
        old = left.pop(tid, None)
        if old:
            if old.get("Trip total") and not now.get("Trip total"):
                want["Trip total"] = old["Trip total"]
            if old["commission"] and not now.get("Commission expected"):
                want["Commission expected"] = old["commission"]
            fresh = [n for n in old["notes"] if n not in str(now.get("Notes", ""))]
            if fresh:
                want["Notes"] = "\n".join(x for x in [str(now.get("Notes", ""))] + ["Moved from the tracker. " + "; ".join(fresh) + "."] if x)
        diff = {c: v for c, v in want.items() if str(now.get(c) or "") != str(v)}
        at = f"money/{webtracker.doc_id(tid)}"
        if not now:
            ops.append({"op": "set", "path": at, "data": {"Trip ID": tid, **{c: v for c, v in want.items() if v != ""}}})
        elif diff:
            ops.append({"op": "update", "path": at, "data": diff, "ifVersion": have[tid].get("version")})
        need = [c for c, ph in (("Trip total", BOOKED), ("Budget", PLANNING)) if phase in ph and not (now.get(c) or want.get(c))]
        if need:
            look.append({"Trip ID": tid, "trip": f.get("Trip") or tid, "lead": f.get("Advisor", ""), "leaves": want["Depart date"], "missing": need[0]})
    ids = {f["Trip ID"] for f in trips}
    # Trips leaving soonest first, then those with no date.
    look.sort(key=lambda x: (x["leaves"] == "", x["leaves"]))
    out = {"first_send_to_the_owners_page": webtracker.cut(ops), "trips_with_no_amount": look, "not_on_the_tracker": sorted(set(have) - ids)}
    if raw:
        # An amount whose trip isn't in the list has nowhere to go yet, so it stays where it is and is named here.
        out["then_send_to_the_tracker"] = webtracker.cut([op for tid, op in clear if tid not in left])
        out["amounts_with_no_trip"] = sorted(str(x) for x in left)
        money = re.compile(re.escape(p["agency"]["currency_symbol"]) + r"\s?\d")
        out["text_that_mentions_an_amount"] = [f"{webtracker.tab_of(d['data'])} {d['data'].get(webtracker.KEYS.get(webtracker.tab_of(d['data']), 'When'))}: {c}" for d in webtracker.documents(raw)
                                               for c, v in d["data"].items() if isinstance(v, str) and money.search(v) and c not in schema.AMOUNTS.get(webtracker.tab_of(d["data"]), ())]
    return out


def change(p, tid, values, files, replace=False):
    _owner(p)
    d = _docs(p, files).get(tid)
    if not d:
        raise UserError(f"That file doesn't hold the trip '{tid}'. Read it again with db_get at money/{webtracker.doc_id(tid)}, saved to a file.")
    bad = [c for c in values if c in SHARED or c == "Trip ID"]
    if bad:
        raise UserError(f"{bad[0]} comes from the tracker. Change it there.")
    new, wrote, kept = _typed(p, values), {}, []
    for c, v in new.items():
        old = d["data"].get(c)
        if old not in (None, "") and str(old) != str(v) and not replace and c not in ("Source", "Notes"):
            kept.append(f"{c} already says '{old}'")
        else:
            wrote[c] = v
    ops = [{"op": "update", "path": f"money/{webtracker.doc_id(tid)}", "data": wrote, "ifVersion": d.get("version")}] if wrote else []
    return dict(webtracker.batches(ops) if ops else {}, left_alone=kept)


def report(p, files, year):
    """The same sums the page shows, for a message: booked trips by the month they leave."""
    _owner(p)
    if not re.fullmatch(r"\d{4}", str(year)):
        raise UserError("Give a year, like 2027")
    ph, months, people = p["process"]["phases"], {}, {}
    booked, planning = {ph[k] for k in BOOKED}, {ph[k] for k in PLANNING}
    total = {"trips": 0, "sales": 0, "commission_expected": 0, "commission_received": 0, "no_amount": 0}
    budget, undated = 0, 0

    def num(v):
        return v if isinstance(v, (int, float)) else tracker.typed(v, "money") if v not in (None, "") else 0
    for d in _docs(p, files).values():
        r = d["data"]
        dep = str(r.get("Depart date") or "")
        if r.get("Phase") in booked and not dep:
            undated += 1
        if not dep.startswith(str(year)):
            continue
        if r.get("Phase") in planning:
            budget += num(r.get("Budget"))
        if r.get("Phase") not in booked:
            continue
        for x in (total, months.setdefault(dep[:7], dict.fromkeys(total, 0)), people.setdefault(r.get("Advisor") or "No advisor", dict.fromkeys(total, 0))):
            x["trips"] += 1
            x["sales"] += num(r.get("Trip total"))
            x["commission_expected"] += num(r.get("Commission expected"))
            x["commission_received"] += num(r.get("Commission received"))
            x["no_amount"] += not num(r.get("Trip total"))
    return {"year": str(year), "total": total, "by_month": dict(sorted(months.items())), "by_advisor": people,
            "budgets_still_being_planned": budget, "booked_with_no_date": undated}
