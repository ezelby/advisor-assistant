"""Entry requirements for a trip: visas, ETAs, passport validity, minors' papers. US passports only.

The rules library ships with the plugin. When an advisor's assistant re-checks a rule on the official site, the new
date (and any corrected wording) is saved in the agency's own folder, so a plugin update never undoes it.
"""
import os, re
from datetime import date

from . import ROOT, UserError, profile

REF = os.path.join(ROOT, "reference", "entry")
STALE_DAYS = 120
AIRSIDE = ("UK ETA", "NZeTA")  # the only rules that can apply to a connection without leaving the airport


def load():
    rules, c = profile.read_json(os.path.join(REF, "rules.json")), profile.read_json(os.path.join(REF, "countries.json"))
    f = profile.path("entry-overrides.json")
    over = profile.read_json(f) if os.path.exists(f) else {}
    for r in rules:
        o = over.get(r["code"])
        if o and o.get("verified", "") >= r["verified"]:
            r.update(o)
    return rules, c


def find(text, rules, c):
    t = " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9&.' ]+", " ", text.lower())) + " "
    names = set(c["none_needed"]) | set(c["needs_manual_check"]) | {k for r in rules for k in r["countries"]}
    out = [n for n in sorted(names, key=lambda n: (-len(n), n)) if f" {n.lower()} " in t]
    for a, country in sorted(c["aliases"].items(), key=lambda kv: (-len(kv[0]), kv[0])):
        if f" {a} " in t and country not in out:
            out.append(country)
    return out


def check(dest, via="", minors=False, nationality="US", today=None):
    rules, c = load()
    today = today or date.today()
    countries = find(dest, rules, c)
    transit = [x for x in find(via, rules, c) if x not in countries] if via else []
    out = {"destination": dest, "countries": countries, "transit": transit, "entry_requirements": "", "blocks": [], "passport": [],
           "advisor_notes": [], "verify_first": [], "watch": [], "unknown": []}
    if nationality.upper() not in ("US", "USA", "UNITED STATES"):
        out["unknown"].append(f"{nationality} passport: this library covers US passports only. Check each country's official site.")
    elif not countries:
        out["unknown"].append(f"No country recognized in '{dest}'. Run it again with the country name.")
    if out["unknown"]:
        out["entry_requirements"] = "Unknown"
        return out
    codes, covered = [], {k for r in rules for k in r["countries"]}
    schengen = next(r for r in rules if r["code"] == "EU EES")["countries"]
    for country in countries + transit:
        for r in rules:
            if country not in r["countries"] or (r.get("minors_only") and not minors) or r["code"] in codes \
                    or (country in transit and r["code"] not in AIRSIDE):
                continue
            if r["status"] != "live":
                note = f"{r['code']} (not in force yet): {r['advisor_note']} {r['url']}"
                if note not in out["watch"]:
                    out["watch"].append(note)
                continue
            codes.append(r["code"])
            out["blocks"].append(r["block"])
            out["advisor_notes"].append(f"{r['code']} ({r['cost']}; apply: {r['apply_before']}). {r['advisor_note']}")
            stale = (today - date.fromisoformat(r["verified"])).days > STALE_DAYS
            if r.get("verify_before_sending") or stale:
                out["verify_first"].append(f"{r['code']}: last checked {r['verified']}{' (over 4 months ago)' if stale else ''}. {r['url']}")
        if country in transit:
            continue
        if country in c["needs_manual_check"] or (country not in c["none_needed"] and country not in covered):
            out["unknown"].append(f"{country}: not in the library. Check travel.state.gov and the country's official immigration site.")
        out["passport"].append(f"{country}: " + (c["schengen_passport"] if country in schengen else c["passport"].get(country)
                               or c["none_needed"].get(country, c["default_passport_rule"])))
    out["entry_requirements"] = ", ".join(codes + (["Unknown"] if out["unknown"] else [])) or "None"
    return out


def verified(code, today, changes=None):
    rules, _ = load()
    if code not in {r["code"] for r in rules}:
        raise UserError(f"No rule called '{code}'. Choices: {', '.join(r['code'] for r in rules)}")
    bad = set(changes or {}) - {"cost", "apply_before", "advisor_note", "block", "status", "url"}
    if bad:
        raise UserError(f"Can't change {', '.join(sorted(bad))} on an entry rule")
    f = profile.path("entry-overrides.json")
    over = profile.read_json(f) if os.path.exists(f) else {}
    over[code] = {**over.get(code, {}), **(changes or {}), "verified": today.isoformat()}
    profile.write_json(f, over)
    return over[code]
