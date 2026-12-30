"""Trip tracker layout for one agency. Built from the profile, so dropdowns hold the agency's own words.

Canonical column names are used everywhere in the code. An agency that already has a tracker can map them to its
own headings with tools.tracker.columns, e.g. {"Itinerary link": "Travefy URL"}.
"""
from .profile import PHASES, RULES, switched_off

PROGRAM_EXTRAS = ["DMC", "Direct", "Other"]
TRIGGERS = ["INSURANCE_QUOTE", "INSURANCE_UPDATE", "INSURANCE_FORM", "FLIGHT_QUESTIONS", "COMMISSION_LOG", "FINAL_PAYMENT_REMINDER", "FINAL_PAYMENT_OVERDUE", "PAYMENT_RECEIVED", "ENTRY_CHECK",
            "CONCIERGE_INTRO", "HOTEL_FOLLOW_UP", "VIP_NOTE", "HOTEL_RECONFIRM", "CLIENT_DETAILS_REQUEST", "CONNECT_READINESS",
            "UNCONFIRMED_BOOKING", "TRANSFER_RECONFIRM", "ITINERARY_QA", "FINAL_ITINERARY", "ITINERARY_UPDATE",
            "FINAL_DOCS_LATE", "ARRIVAL_CHECKIN", "WELCOME_HOME", "REBOOK_NUDGE", "STALE_TRIP", "PHASE_ADVANCE",
            "COMMISSION_DUE", "MANUAL"]
ID_COLUMN = {"Trips": "Trip ID", "Bookings": "Booking ID", "Tasks": "Key", "Content": "Key"}
# Cells that move forward as work happens. Everything else is filled once and then left alone.
FREE = {"Trips": {"Waiting on"}, "Tasks": {"Status", "Draft link", "Notes"}, "Content": {"Status", "Notes"}}
# What only the owners see when process.amounts is "owners". It lives on their own page (owners.py), never on the shared tracker.
AMOUNTS = {"Trips": ("Trip total", "Final payment amount"), "Bookings": ("Commission expected",)}
OFF_WORDS = ("off", "no", "never", "none")


def hidden(p, tab):
    return AMOUNTS.get(tab, ()) if p["process"]["amounts"] == "owners" else ()


def tabs(p):
    """tab -> [(column, kind)]; kind is None (text), 'date', 'money' or a list of dropdown choices."""
    advisors = [m["tracker_name"] for m in p["team"] if m["role"] != "support"] or [m["tracker_name"] for m in p["team"]]
    everyone = [m["tracker_name"] for m in p["team"]]
    labels = []
    for k in PHASES:
        if p["process"]["phases"][k] not in labels:
            labels.append(p["process"]["phases"][k])
    programs = list(dict.fromkeys(list(p["process"]["programs"]) + PROGRAM_EXTRAS))
    out = {
        "Trips": [
            ("Trip ID", None), ("Trip", None), ("Clients", None), ("Client email", None), ("Client type", ["New", "Returning"]), ("Advisor", advisors), ("Support", everyone),
            ("Destination", None), ("Destination timezone", None), ("Occasion", None), ("Preferences", None), ("Trip type", list(p["process"]["trip_types"])), ("Phase", labels), ("Waiting on", ["Us", "Client", "Supplier"]),
            ("Inquiry date", "date"), ("Depart date", "date"), ("Return date", "date"),
            ("Trip total", "money"), ("Planning fee paid", ["Yes", "No", "Not charged"]), ("Deposit paid date", "date"),
            ("Final payment due", "date"), ("Final payment amount", "money"), ("Final payment paid date", "date"),
            ("Insurance", ["Not quoted", "Quoted", "Purchased", "Declined"]), ("Insurance updated", "date"), ("Insurance form signed", "date"),
            ("Air booked by", list(p["process"]["air_options"])), ("Entry requirements", None), ("Entry info sent", "date"), ("Passports checked", "date"),
            ("DMC", None), ("Itinerary link", None), ("CRM link", None), ("QA done", "date"),
            ("Mobile itinerary slug", None), ("Mobile itinerary passcode", None), ("Final docs sent", "date"),
            ("Arrival check-in sent", "date"), ("Welcome home sent", "date"), ("Last client touch", "date"), ("Notes", None)],
        "Bookings": [
            ("Booking ID", None), ("Trip ID", None), ("Booking", None),
            ("Type", ["Hotel", "Flight", "Transfer", "Rail", "Tour", "Dining", "Car", "Cruise", "DMC package", "Insurance", "Other"]),
            ("Supplier", None), ("City", None), ("Start date", "date"), ("End date", "date"), ("Confirmation #", None),
            ("Booked via", programs), ("Status", ["Requested", "Held", "Confirmed", "Cancelled"]),
            ("Concierge intro sent", "date"), ("VIP note sent", "date"), ("Reconfirmed", "date"),
            ("Commission logged", "date"), ("Commission expected", "money"), ("Commission received", "date"), ("Notes", None)],
        "Tasks": [
            ("Key", None), ("Trip ID", None), ("Task", None), ("Trigger", TRIGGERS), ("Kind", ["Draft", "Flag"]),
            ("Due", "date"), ("Advisor", everyone), ("Status", ["To do", "Drafted", "Done", "Skipped"]),
            ("Draft link", None), ("Created", "date"), ("Notes", None)],
        "Activity": [("When", None), ("Trip ID", None), ("Actor", None), ("Action", None)],
        "Content": [
            ("Key", None), ("Week of", "date"), ("Channel", ["Blog", "Instagram post", "Instagram stories"]),
            ("Theme", None), ("Title / hook", None),
            ("Status", ["Idea", "Drafted", "Changes requested", "Approved", "Scheduled", "Published", "Skipped"]),
            ("Draft link", None), ("Assets link", None), ("Approval link", None), ("Approved by", advisors),
            ("Approved date", "date"), ("Publish on", "date"), ("Published URL", None), ("Notes", None)],
    }
    return {t: [(c, k) for c, k in cols if c not in hidden(p, t)] for t, cols in out.items()}


def settings_rows(p):
    return [[r, (v["days"] if v["on"] else "off"), v["what"]] for r, v in p["rules"].items()]


def live_rules(p, grid):
    """Profile rules, overridden by whatever the team has typed on the Settings tab: a number of days, or 'off'."""
    out = {r: dict(v) for r, v in p["rules"].items()}
    for row in (grid or [])[1:]:
        if len(row) < 2 or str(row[0]).strip() not in RULES:
            continue
        r, val = str(row[0]).strip(), str(row[1]).strip()
        if val.lower() in OFF_WORDS:
            out[r]["on"] = False
        else:
            try:
                out[r]["days"], out[r]["on"] = max(0, int(float(val))), True
            except ValueError:
                pass
    # A rule the profile rules out entirely stays off whatever the sheet says.
    for r in switched_off(p):
        out[r]["on"] = False
    return out


def column_letter(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def ranges(p):
    t = tabs(p)
    out = [f"{name}!A:{column_letter(len(t[name]))}" for name in ("Trips", "Bookings", "Tasks")]
    return out + ["Settings!A:B"]


def heading(p, col):
    return (p["tools"].get("tracker", {}).get("columns") or {}).get(col, col)


def rows(p, grid, tab):
    """2-D array (header first) -> list of {canonical column: text}, blank rows and blank cells dropped."""
    if not grid:
        return []
    back = {v.strip().lower(): k for k, v in (p["tools"].get("tracker", {}).get("columns") or {}).items()}
    head = [back.get(str(h).strip().lower(), str(h).strip()) for h in grid[0]]
    out = []
    for r in grid[1:]:
        f = {}
        for h, v in zip(head, r):
            v = v.strip() if isinstance(v, str) else v
            if h and v not in ("", None) and h not in hidden(p, tab):
                f[h] = v
        if f.get(ID_COLUMN.get(tab, head[0])):
            out.append(f)
    return out
