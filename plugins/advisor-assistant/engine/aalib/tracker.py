"""Create the trip tracker, and (for Excel agencies) read and write it safely."""
import os
import re
from datetime import date

from . import UserError, profile, schema, theme, xlsx

WIDE = {"Trip": 42, "Preferences": 40, "Clients": 30, "Task": 54, "Notes": 46, "Action": 60, "Booking": 30, "Supplier": 30, "Destination": 26,
        "Key": 30, "Trigger": 24, "Air booked by": 24, "Entry requirements": 22, "Booked via": 26, "Itinerary link": 24,
        "CRM link": 24, "Title / hook": 40, "What it controls": 86, "Rule": 28}
KIND_STYLE = {"date": xlsx.DATE, "money": xlsx.MONEY}


def build(p, out, sample=None):
    """Write a new tracker workbook. Google Drive turns it into a Sheet on upload; Excel opens it as is."""
    if os.path.exists(out):
        raise UserError(f"{out} already exists. Choose another name, so nothing gets overwritten.")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tabs, sheets, lists = schema.tabs(p), [], []
    for tab, cols in tabs.items():
        s = xlsx.Sheet(tab)
        s.freeze, s.header_height = ("B2" if tab != "Activity" else "A2"), True
        for c, (name, kind) in enumerate(cols, 1):
            head = schema.heading(p, name)
            s.put(1, c, head, xlsx.HEAD)
            style = KIND_STYLE.get(kind, xlsx.BODY) if isinstance(kind, (str, type(None))) else xlsx.BODY
            s.cols[c] = (WIDE.get(name, 16), style)
            if isinstance(kind, list) and kind:
                lists.append((f"{tab}: {head}", kind))
                li = xlsx.letters(len(lists))
                col = xlsx.letters(c)
                s.checks.append((f"{col}2:{col}{xlsx.LAST_ROW}", f"Lists!${li}$2:${li}${len(kind) + 1}"))
            for r, row in enumerate((sample or {}).get(tab, []), 2):
                if row.get(name) not in (None, ""):
                    s.put(r, c, typed(row[name], kind), style)
        sheets.append(s)

    st = xlsx.Sheet("Settings")
    st.header_height = True
    for c, h in enumerate(("Rule", "Days", "What it controls"), 1):
        st.put(1, c, h, xlsx.HEAD)
        st.cols[c] = (WIDE.get(h, 10), xlsx.BODY)
    settings = schema.settings_rows(p)
    for r, row in enumerate(settings, 2):
        for c, v in enumerate(row, 1):
            st.put(r, c, v)
    st.put(len(settings) + 3, 1, "Change a number to change the timing, or type off to stop that item. Keep the rule names as they are.", xlsx.NOTE)

    li = xlsx.Sheet("Lists")
    for c, (h, opts) in enumerate(lists, 1):
        li.put(1, c, h, xlsx.HEAD)
        li.cols[c] = (24, xlsx.BODY)
        for r, o in enumerate(opts, 2):
            li.put(r, c, o)

    t = theme.palette(p["brand"])
    xlsx.create(out, [dashboard(p, tabs)] + sheets + [st, li], fill=t["wash"], symbol=p["agency"]["currency_symbol"])
    return out


def dashboard(p, tabs):
    s = xlsx.Sheet("Dashboard")
    s.cols = {1: (40, xlsx.BODY), 2: (14, xlsx.BODY), 3: (14, xlsx.BODY), 4: (14, xlsx.BODY)}

    def rng(tab, col):
        i = [c for c, _ in tabs[tab]].index(col) + 1
        return f"{tab}!${xlsx.letters(i)}$2:${xlsx.letters(i)}${xlsx.LAST_ROW}"

    s.put(1, 1, f"{p['agency']['name']} · Trip Tracker", xlsx.TITLE)
    s.put(2, 1, "Counts update by themselves from the other tabs.", xlsx.NOTE)
    s.put(4, 1, "Trips by step", xlsx.HEAD); s.put(4, 2, "", xlsx.HEAD)
    r = 5
    for name in list(dict.fromkeys(p["process"]["phases"][k] for k in profile.PHASES[:7])):
        s.put(r, 1, name); s.put(r, 2, f"=COUNTIF({rng('Trips', 'Phase')},A{r})")
        r += 1
    s.put(r, 1, "Active trips", xlsx.BOLD); s.put(r, 2, f"=SUM(B5:B{r - 1})", xlsx.BOLD)
    r += 2
    s.put(r, 1, "Coming up", xlsx.HEAD); s.put(r, 2, "", xlsx.HEAD)
    dep, ret, due, paid = (rng("Trips", c) for c in ("Depart date", "Return date", "Final payment due", "Final payment paid date"))
    for label, f in (("Departing in the next 14 days", f'=COUNTIFS({dep},">="&TODAY(),{dep},"<="&TODAY()+14)'),
                     ("Departing in the next 30 days", f'=COUNTIFS({dep},">="&TODAY(),{dep},"<="&TODAY()+30)'),
                     ("Traveling now", f'=COUNTIFS({dep},"<="&TODAY(),{ret},">="&TODAY())'),
                     ("Final payments due in 14 days", f'=COUNTIFS({due},">="&TODAY(),{due},"<="&TODAY()+14,{paid},"")'),
                     ("Final payments overdue", f'=COUNTIFS({due},"<"&TODAY(),{due},">0",{paid},"")')):
        r += 1
        s.put(r, 1, label); s.put(r, 2, f)
    r += 2
    for c, h in enumerate(("Open items by person", "To do", "Drafted", "Flags open"), 1):
        s.put(r, c, h, xlsx.HEAD)
    top = r
    adv, stat, kind = rng("Tasks", "Advisor"), rng("Tasks", "Status"), rng("Tasks", "Kind")
    for a in dict(tabs["Tasks"])["Advisor"]:
        r += 1
        s.put(r, 1, a)
        s.put(r, 2, f"=COUNTIFS({adv},$A{r},{stat},B${top})")
        s.put(r, 3, f"=COUNTIFS({adv},$A{r},{stat},C${top})")
        s.put(r, 4, f'=COUNTIFS({adv},$A{r},{kind},"Flag",{stat},"To do")')
    return s


def typed(v, kind):
    if kind == "date":
        m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(v).strip())
        if not m:
            raise UserError(f"'{v}' should be a date like 2027-03-14")
        return date(*map(int, m.groups()))
    if kind == "money":
        try:
            x = float(re.sub(r"[^\d.\-]", "", str(v)))
        except ValueError:
            raise UserError(f"'{v}' should be an amount like 18750")
        return int(x) if x == int(x) else x
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)


# --- Excel only. Google Sheets agencies go through the connector.

def _file(p):
    if p["tools"]["tracker"]["id"] != "excel":
        raise UserError("This agency's tracker isn't an Excel file. `brief` a playbook to see how to read and write it.")
    f = where(p)
    if not f:
        raise UserError("No tracker yet. Setup creates one.")
    if not os.path.exists(f):
        raise UserError(f"Can't find the tracker at {f}. If it lives in OneDrive, check that OneDrive is running and the folder is synced.")
    return f


def where(p):
    if p["tools"]["tracker"]["id"] == "excel":
        me = profile.path("me.json")
        return profile.read_json(me).get("tracker_path", "") if os.path.exists(me) else ""
    return p["tools"]["tracker"].get("file_id", "")


def use(p, ref, link=""):
    """Remember which tracker is ours: a shared id (and link) for a Google Sheet or tracker page, a path on this computer for Excel."""
    if p["tools"]["tracker"]["id"] == "excel":
        ref = os.path.abspath(os.path.expanduser(ref))
        grids = xlsx.read(ref, ["Trips"]) if os.path.exists(ref) else {}
        if not grids.get("Trips"):
            raise UserError(f"{ref} isn't a trip tracker (it has no Trips tab)")
        me = profile.read_json(profile.path("me.json")) if os.path.exists(profile.path("me.json")) else {}
        profile.write_json(profile.path("me.json"), dict(me, tracker_path=ref))
    else:
        m = re.search(r"/d/([\w-]{20,})", ref)
        ref = m.group(1) if m else ref.strip()
        if p["tools"]["tracker"]["id"] == "claude-page":
            # Its slug and its link are different, and one can't be worked out from the other.
            if not re.fullmatch(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", ref) or not link.startswith("https://claude.ai/"):
                raise UserError('A tracker page needs both: aa tracker use "<slug>" "<link>", as publish_files gave them')
        elif not re.fullmatch(r"[\w-]{20,}", ref):
            raise UserError("That doesn't look like a Google Sheets id or link")
        raw = profile.read_json(profile.path("agency.json"))
        raw.setdefault("tools", {}).setdefault("tracker", {})["file_id"] = ref
        if link:
            raw["tools"]["tracker"]["url"] = link
        profile.save(raw)
    return ref


def read(p):
    return xlsx.read(_file(p), ["Trips", "Bookings", "Tasks", "Settings", "Content"])


def _columns(p, tab, grid):
    if tab not in schema.tabs(p):
        raise UserError(f"No tab called '{tab}'. Choices: {', '.join(schema.tabs(p))}")
    kinds = dict(schema.tabs(p)[tab])
    at = {str(h).strip().lower(): i for i, h in enumerate(grid[0], 1) if str(h).strip()}

    def find(col):
        if col in schema.hidden(p, tab):
            raise UserError(f"'{col}' isn't kept on the team's tracker: amounts go on the owners' page only. Leave it out.")
        i = at.get(schema.heading(p, col).strip().lower())
        if not i:
            raise UserError(f"The {tab} tab has no '{schema.heading(p, col)}' column")
        return i, kinds.get(col)
    return find


def append(p, tab, new):
    added = []

    def plan(grid):
        find = _columns(p, tab, grid)
        key = schema.ID_COLUMN.get(tab, schema.tabs(p)[tab][0][0])
        kc, _ = find(key)
        seen = {str(r[kc - 1]).strip() for r in grid[1:] if len(r) >= kc and str(r[kc - 1]).strip()}
        filled = [i for i, r in enumerate(grid, 1) if any(str(x).strip() for x in r)]
        nxt, out = max(filled) + 1, {}
        for row in new:
            if isinstance(row, list):   # `aa pulse` gives append_rows in column order
                row = dict(zip((c for c, _ in schema.tabs(p)[tab]), row))
            rid = str(row.get(key, "")).strip()
            if not rid:
                raise UserError(f"A new {tab} row needs a {key}")
            if tab != "Activity":
                if rid in seen:
                    raise UserError(f"{key} '{rid}' is already in the tracker, so nothing was added")
                seen.add(rid)
            for col, v in row.items():
                if v not in (None, ""):
                    c, kind = find(col)
                    out[(nxt, c)] = typed(v, kind)
            added.append(rid)
            nxt += 1
        return out
    xlsx.edit(_file(p), tab, plan)
    return added


def set_cells(p, tab, rid, values, replace=False):
    wrote, kept = [], []

    def plan(grid):
        find = _columns(p, tab, grid)
        kc, _ = find(schema.ID_COLUMN[tab])
        hit = [i for i, r in enumerate(grid, 1) if i > 1 and len(r) >= kc and str(r[kc - 1]).strip() == rid]
        if len(hit) != 1:
            raise UserError(f"Found {len(hit)} rows with {schema.ID_COLUMN[tab]} '{rid}' on {tab}")
        r, out = hit[0], {}
        free = schema.FREE.get(tab, set())
        for col, v in values.items():
            c, kind = find(col)
            now = str(grid[r - 1][c - 1]).strip() if len(grid[r - 1]) >= c else ""
            if now and now != str(v) and not replace and col not in free:
                kept.append(f"{col} already says '{now}'")
                continue
            out[(r, c)] = typed(v, kind) if v != "" else ""
            wrote.append(col)
        return out
    if tab not in schema.ID_COLUMN:
        raise UserError(f"Rows on {tab} can't be edited, only added")
    xlsx.edit(_file(p), tab, plan)
    return {"wrote": wrote, "left_alone": kept}
