"""The agency's own past trips, stripped of anything personal: which hotels, tours and routes they really book.

Built up from CSV rows the assistant extracts from old itineraries. The importer refuses anything that looks like
a client detail, so the library is safe to share inside the agency.
CSV columns: trip, day, country, city, category, name, details, nights   (trip = any label; it's replaced by a number)
"""
import collections, csv, os, re

from . import UserError, profile

CATEGORIES = ["Hotel", "Dining", "Tour", "Spa", "Golf", "Cruise", "Transfer", "Rail", "Flight", "Other"]
PRIVATE = [(re.compile(r"[\w.+-]+@[\w-]+\.\w+"), "an email address"),
           (re.compile(r"(?<!\w)\+?\d[\d\s().-]{8,}\d(?!\w)"), "a phone or reference number"),
           (re.compile(r"\b(?:conf(?:irmation)?|record locator|pnr|booking ref)\b\.?\s*[#:]", re.I), "a confirmation number"),
           (re.compile(r"[$€£¥]\s?\d"), "a price"),
           (re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr)\.?\s+[A-Z][a-z]+"), "a person's name"),
           (re.compile(r"\b(?:19|20)\d\d-\d\d-\d\d\b"), "a travel date")]


def _file():
    return profile.path("library", "library.json")


def load():
    f = _file()
    if not os.path.exists(f):
        raise UserError("There's no past-trips library yet. Ask Claude to \"build my past-trips library\".")
    return profile.read_json(f)


def surnames(trips):
    out = set()
    for t in trips:
        first = str(t.get("Trip", "")).split("·")[0].replace("[SAMPLE]", "").strip()
        out |= {w for w in re.findall(r"[A-Z][a-zA-Z'’-]{3,}", first)}
    return out


def add(csv_path, client_names=()):
    lib = profile.read_json(_file()) if os.path.exists(_file()) else {"trips": []}
    with open(csv_path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    need = {"trip", "day", "country", "city", "category", "name"}
    if not rows or not need <= set(rows[0]):
        raise UserError(f"The CSV needs these columns: {', '.join(sorted(need))}")
    names = [re.compile(rf"\b(?:{re.escape(n)}|{re.escape(n.upper())})(?:e?s|['’]s)?\b") for n in client_names]
    refused, groups = [], collections.OrderedDict()
    for i, r in enumerate(rows, 2):
        text = " | ".join(str(r.get(k) or "") for k in ("country", "city", "name", "details"))
        why = next((w for rx, w in PRIVATE if rx.search(text)), None) or ("a client's name" if any(n.search(text) for n in names) else None)
        if why:
            refused.append(f"line {i}: looks like it contains {why}")
            continue
        cat = str(r["category"]).strip().title()
        if cat not in CATEGORIES:
            refused.append(f"line {i}: category '{r['category']}' isn't one of {', '.join(CATEGORIES)}")
            continue
        if not str(r["name"]).strip():
            continue
        num = lambda v: int(float(v)) if str(v or "").strip().replace(".", "", 1).isdigit() else None
        groups.setdefault(r["trip"], []).append(
            {"day": num(r["day"]), "country": r["country"].strip(), "city": r["city"].strip(), "category": cat,
             "name": r["name"].strip(), "details": (r.get("details") or "").strip(), "nights": num(r.get("nights"))})
    known = {repr(t["items"]) for t in lib["trips"]}
    fresh = [items for items in groups.values() if repr(items) not in known]
    start = len(lib["trips"])
    for n, items in enumerate(fresh, start + 1):
        lib["trips"].append({"n": n, "items": items})
    profile.write_json(_file(), lib)
    return {"trips_added": len(fresh), "already_there": len(groups) - len(fresh), "trips_total": len(lib["trips"]), "rows_refused": refused}


def places(where="", country="", category="", top=15):
    rx = re.compile(where, re.I) if where else None
    seen, info = collections.defaultdict(set), {}
    for t in load()["trips"]:
        for i in t["items"]:
            if country and i["country"].lower() != country.lower() or category and i["category"].lower() != category.lower():
                continue
            if rx and not (rx.search(i["city"]) or rx.search(i["name"]) or rx.search(i["country"])):
                continue
            k = (i["category"], i["name"].lower(), i["city"].lower())
            seen[k].add(t["n"])
            info.setdefault(k, i)
    out = collections.OrderedDict()
    for c in CATEGORIES:
        hits = sorted((k for k in seen if k[0] == c), key=lambda k: (-len(seen[k]), k[1]))[:top]
        if hits:
            out[c] = [{"booked_in_trips": len(seen[k]), "name": info[k]["name"], "city": info[k]["city"], "country": info[k]["country"],
                       **({"details": info[k]["details"]} if info[k]["details"] else {})} for k in hits]
    return out


def route(t):
    stops = []
    for i in sorted((i for i in t["items"] if i["category"] == "Hotel"), key=lambda i: i["day"] or 0):
        if not stops or stops[-1][0] != i["city"]:
            stops.append([i["city"], i["nights"] or 0])
        else:
            stops[-1][1] += i["nights"] or 0
    return " → ".join(f"{c} {n}n" if n else c for c, n in stops)


def trips(through, show=5):
    rx = re.compile(through, re.I)
    hits = [t for t in load()["trips"] if any(rx.search(i["city"]) or rx.search(i["country"]) for i in t["items"])]
    routes = collections.Counter(filter(None, (route(t) for t in hits)))
    return {"matching_trips": len(hits), "routes": [{"trips": n, "route": r} for r, n in routes.most_common(12)],
            "examples": [{"route": route(t), "items": [f"D{i['day']} {i['city']}: {i['name']} ({i['category']})"
                          for i in sorted(t["items"], key=lambda i: i["day"] or 0) if i["category"] != "Flight"]} for t in hits[:show]]}


def summary():
    lib = load()["trips"]
    c = collections.Counter(x for t in lib for x in {i["country"] for i in t["items"]})
    return {"trips": len(lib), "top_countries": [{"country": k, "trips": n} for k, n in c.most_common(20)]}
