"""Tool guides: how to do each job in whichever system an agency uses.

One markdown file per tool in plugin/tools/<slot>/<id>.md. Playbooks say what to do ("draft an email");
the guide for the agency's own tool says how. Supporting a new tool = adding one file.
"""
import functools, os, re

from . import ROOT, UserError

DIR = os.path.join(ROOT, "tools")

# slot -> (what it is, in plain words; jobs every guide must explain; id used when the agency has nothing)
SLOTS = {
    "email": ("Email", ["search", "draft", "reply", "sent_check", "link"], None),
    "calendar": ("Calendar", ["free_times"], "none"),
    "chat": ("Where the assistant messages you", ["digest", "urgent", "approval"], "claude-app"),
    "tracker": ("Trip tracker", ["create", "read", "append", "update", "link"], "google-sheets"),
    "itinerary": ("Itinerary builder", ["list", "read", "record", "share"], "none"),
    "crm": ("Client records and invoices", ["list", "inquiries", "payments", "profile"], "none"),
    "commission": ("Commission system", ["log", "check"], "none"),
    "notes": ("Call notes", ["find"], "none"),
    "files": ("Shared files", ["save", "find"], "local"),
    "website": ("Website and blog", ["setup", "draft", "schedule", "unschedule", "check"], "none"),
    "social": ("Social scheduling", ["schedule", "unschedule", "check"], "none"),
    "page_host": ("Host for client trip pages", ["setup"], "none"),
}
ACCESS = {
    "connector": "a Claude connector",
    "browser": "your signed-in Chrome",
    "app": "this computer",
    "claude": "Claude itself",
    "none": "not used",
}


def _parse(text, where):
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        raise UserError(f"{where} has no header block")
    meta = {}
    for line in m.group(1).splitlines():
        if line.strip():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
    parts = re.split(r"^## (\w+)\s*$", m.group(2), flags=re.M)
    return meta, {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


@functools.lru_cache(maxsize=None)
def guide(slot, tool):
    f = os.path.join(DIR, slot, tool + ".md")
    if slot not in SLOTS or not os.path.exists(f):
        raise UserError(f"No guide for {slot} tool '{tool}'. Choices: {', '.join(ids(slot))}")
    with open(f, encoding="utf-8") as fh:
        meta, ops = _parse(fh.read(), f)
    if meta.get("extends"):
        base_meta, base_ops = guide(slot, meta["extends"])
        meta, ops = {**base_meta, **meta}, {**base_ops, **ops}
    return meta, ops


def ids(slot):
    d = os.path.join(DIR, slot)
    return sorted(f[:-3] for f in os.listdir(d) if f.endswith(".md") and not f.startswith("_")) if os.path.isdir(d) else []


def catalog():
    out = {}
    for slot, (label, _, _) in SLOTS.items():
        out[slot] = {"label": label, "choices": []}
        for i in ids(slot):
            m, _ = guide(slot, i)
            out[slot]["choices"].append({k: v for k, v in {
                "id": i, "name": m["name"], "works_through": ACCESS[m["access"]], "connector": m.get("connector", ""),
                "how_to_connect": m.get("connect", ""), "know_first": m.get("watch", "")}.items() if v})
    return out


def fill(chosen):
    out = {}
    for slot, (_, _, default) in SLOTS.items():
        t = dict(chosen.get(slot) or {})
        t["id"] = t.get("id") or default or ""
        if t["id"] in ids(slot):
            m, _ = guide(slot, t["id"])
            t["name"] = t.get("name") or m["name"]
            t["url"] = t.get("url") or m.get("url", "")
            t["access"] = m["access"]
            t["connector"] = m.get("connector", "")
        else:
            t.setdefault("name", t["id"]); t.setdefault("url", ""); t["access"] = "none"; t["connector"] = ""
        t.setdefault("notes", "")
        out[slot] = t
    for slot in chosen:
        if slot not in SLOTS:
            out[slot] = chosen[slot]
    return out


def problems(tools):
    out = []
    for slot, t in tools.items():
        if slot not in SLOTS:
            out.append(f"tools.{slot} isn't something the assistant knows about (choices: {', '.join(SLOTS)})")
        elif not t.get("id"):
            out.append(f"tools.{slot}: choose one of {', '.join(ids(slot))}")
        elif t["id"] not in ids(slot):
            out.append(f"tools.{slot}: '{t['id']}' isn't in the catalog. Use 'other' with a name and url"
                       if "other" in ids(slot) else f"tools.{slot}: '{t['id']}' isn't in the catalog ({', '.join(ids(slot))})")
        elif t["id"] == "other" and not (t.get("name") and t["name"] != "Another tool" and t.get("url")):
            out.append(f"tools.{slot} is 'other': give its name and the url where you sign in")
    return out


def job(p, slot, op):
    _, ops = guide(slot, p["tools"][slot]["id"])
    if op not in ops:
        raise UserError(f"The {p['tools'][slot]['name']} guide doesn't explain '{op}'")
    return ops[op]
