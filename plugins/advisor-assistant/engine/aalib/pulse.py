"""What's due today. Pure logic: tracker in, tasks out. It writes nothing and contacts nobody.

A task is proposed only if no task with the same Key exists, so running it every day (or twice) never repeats work.
In a team, every task belongs to exactly one person. A trip's Advisor has all of it, unless the trip also has a Support
person, who takes the jobs in process.support_jobs. Trips with no advisor go to the one person who takes new inquiries.
"""
import re
from datetime import date, datetime, timedelta

from . import schema
from .profile import phase_key

ACTIVE = ("inquiry", "consult", "curate", "confirm", "connect", "commence", "capture")
LATE_WELCOME = 30      # a welcome-home note weeks late reads worse than none
REBOOK_WINDOW = 120    # don't nudge about a trip from years ago after a first import
OLD_COMMISSION = 365   # on a closed trip, older ones come up when someone asks, not every first import
PAYS_COMMISSION = ("Hotel", "Cruise", "DMC package", "Tour", "Transfer", "Car", "Rail")
QUIET = 3              # days a decision or an unsent draft can sit before the team overview calls the trip stuck
NOT_STARTED = 3        # days before we say a colleague's assistant hasn't picked something up (covers a weekend)


def day(v, slashes="month-first"):
    """A date from any reasonable cell value, or None. 3/4/2027 is read the way the agency writes it (agency.slash_dates)."""
    s = str(v or "").strip()
    if not s:
        return None
    m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    try:
        if m:
            return date(*map(int, m.groups()))
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
        if m:
            a, b, y = map(int, m.groups())
            return date(y, a, b) if slashes == "month-first" else date(y, b, a)
        return datetime.strptime(s, "%b %d, %Y").date()
    except ValueError:
        return None


def readiness(p, f, bookings, hotels, entry_drafted=False):
    """Gaps before departure: what to ask the client, and what the advisor has to sort out."""
    client, team = [], []
    types = {b.get("Type") for b in bookings}
    if p["process"]["insurance"]["handled_by"] != "none" and f.get("Insurance", "Not quoted") in ("Not quoted", "Quoted"):
        client.append("travel insurance (not purchased or declined yet)")
    if f.get("Air booked by") == "Client" and "Flight" not in types:
        client.append("their flight details (needed for transfers and hotel arrival times)")
    if p["process"]["flight_desk"].get("name") and f.get("Air booked by") in p["process"]["air_agency_values"] and "Flight" not in types:
        team.append("no flights in the tracker")
    if not types & {"Transfer", "Car", "Rail", "DMC package", "Cruise"} and f.get("Air booked by") != "Not needed":
        client.append("arrival and departure transfers")
    ent = [x.strip() for x in str(f.get("Entry requirements", "")).split(",") if x.strip()]
    if not ent:
        team.append("entry requirements not set for this trip")
    elif ent != ["None"] and not f.get("Entry info sent"):
        team.append(f"entry info ({', '.join(ent)}) " + ("drafted but not sent" if entry_drafted else "not sent"))
    for b in bookings:
        if b.get("Status") == "Confirmed" and not b.get("Confirmation #") and b.get("Type") != "Insurance":
            team.append(f"no confirmation # for {b.get('Supplier') or b.get('Booking')}")
    if not hotels and not types & {"Cruise", "DMC package"}:
        team.append("no confirmed place to stay on the trip")
    if p["process"]["passport_check"] and not f.get("Passports checked"):
        team.append("passport expiry dates not checked")
    if p["process"]["insurance"]["decline_form"] and f.get("Insurance") == "Declined" and not f.get("Insurance form signed"):
        team.append("no signed form for declined insurance")
    if not f.get("Client email"):
        team.append("client email missing")
    return client, team


def pays(b):
    """A confirmed booking that a supplier pays commission on. What a DMC books is covered by the DMC's own package."""
    return b.get("Status") == "Confirmed" and b.get("Type") in PAYS_COMMISSION and not (b.get("Booked via") == "DMC" and b["Type"] != "DMC package")


def running(p):
    """Who has an assistant so far. Nobody should be chased for work that no assistant was there to do."""
    users = p["process"]["assistant_users"]
    return {m["tracker_name"] for m in p["team"] if not users or m["id"] in users}


def run(p, data, today, everyone=False):
    def read_day(v):
        return day(v, p["agency"]["slash_dates"])

    R = schema.live_rules(p, data.get("Settings"))
    trips = schema.rows(p, data.get("Trips"), "Trips")
    bookings = schema.rows(p, data.get("Bookings"), "Bookings")
    tasks = schema.rows(p, data.get("Tasks"), "Tasks")
    existing = {t["Key"] for t in tasks}
    known = {m["tracker_name"] for m in p["team"]}
    me, intake = p["me"]["tracker_name"], p["intake"]["tracker_name"]

    def crew(f):
        """(who leads the trip, who supports it or None). Until a support person has an assistant, the lead's does their part."""
        lead = f.get("Advisor") if f.get("Advisor") in known else intake
        support = f.get("Support") if f.get("Support") in known and f.get("Support") != lead else None
        return lead, None if lead in has_assistant and support not in has_assistant else support
    has_assistant = running(p)
    leads = {f["Trip ID"]: crew(f)[0] for f in trips}
    money = p["agency"]["currency_symbol"]
    private = p["process"]["amounts"] == "owners"   # no amounts on this tracker, so whoever writes the email looks them up

    def expects(b):
        """Is commission still to come on this booking?"""
        if b.get("Commission received"):
            return False
        if not private:
            return bool(b.get("Commission expected"))
        if p["tools"]["commission"]["id"] not in ("none", ""):
            return bool(b.get("Commission logged"))
        return pays(b)

    def owed(b, end):
        # A part payment is written in the booking's Notes, so whoever chases it needs to see them.
        return (f"Stay ended {end}." if private else f"Expected {money}{b['Commission expected']}, stay ended {end}.") + (f" Booking notes: {b['Notes']}" if b.get("Notes") else "")
    by_trip = {}
    for b in bookings:
        by_trip.setdefault(b.get("Trip ID"), []).append(b)
    out, warnings, coming, not_started, closed_owing = [], [], [], [], []
    true_now = {}   # keys whose reason still holds -> today's wording
    unsure = {t.get("Trip ID") for t in tasks} - {f["Trip ID"] for f in trips}   # trips we can't judge, so their flags stay

    for f in trips:
        tid, name = f["Trip ID"], f.get("Trip") or f["Trip ID"]
        adv = f.get("Advisor", "")
        lead, support = crew(f)

        def warn(text):
            if everyone or lead == me:   # one person fixes the row, not everyone on the trip
                warnings.append(f"{name}: {text}")

        if adv not in known:
            warn(f"advisor '{adv}' isn't on the team list" if adv else "no advisor is set")
        if f.get("Support") and f["Support"] not in known:
            warn(f"support '{f['Support']}' isn't on the team list, so all of it stays with {lead}")
        for who in sorted({t.get("Advisor") for t in tasks if t.get("Trip ID") == tid and t.get("Status") == "To do"}
                          & known - {lead, support}):
            warn(f"open tasks are still with {who}, who isn't on this trip")
        phase = phase_key(p, f.get("Phase"))
        if phase is None:
            unsure.add(tid)
            warn(f"step '{f['Phase']}' isn't one of ours, so it's being skipped" if f.get("Phase")
                 else "no step is set, so it's being skipped")
            continue
        if phase not in ACTIVE:
            if phase == "closed":   # closing a trip doesn't settle a commission that was never paid
                for b in by_trip.get(tid, []):
                    if expects(b) and b.get("Status") != "Cancelled":
                        true_now[f"COMMISSION_DUE|{tid}|{b['Booking ID']}"] = None
                        closed_owing.append((f, b))
            continue

        def when(row, col, label=None):
            d = read_day(row.get(col))
            if row.get(col) and d is None:
                unsure.add(tid)
                warn(f"can't read {label or col} '{row[col]}' (use YYYY-MM-DD)")
            return d

        dep, ret = when(f, "Depart date"), when(f, "Return date")
        if dep and ret and ret < dep:
            warn("the return date is before the departure date, so it's being skipped")
            unsure.add(tid)
            continue
        until = (dep - today).days if dep else None
        since = (today - ret).days if ret else None
        bks = [b for b in by_trip.get(tid, []) if b.get("Status") != "Cancelled"]
        hotels = [b for b in bks if b.get("Type") == "Hotel" and b.get("Status") == "Confirmed"]

        def add(trigger, kind, due, title, note="", booking=None, suffix=None, since=None):
            key = "|".join([trigger, tid] + ([booking["Booking ID"]] if booking else []) + ([suffix] if suffix else []))
            true_now[key] = (f"{title} · {name}", note)
            if key in existing:
                return
            existing.add(key)
            who = support if support and trigger in p["process"]["support_jobs"] else lead
            if everyone or who == me:
                out.append({"Key": key, "Trip ID": tid, "Task": f"{title} · {name}", "Trigger": trigger, "Kind": kind,
                            "Due": due.isoformat(), "Advisor": who, "Status": "To do", "Draft link": "",
                            "Created": today.isoformat(), "Notes": note})
            elif who in has_assistant and (lead == me or p["me"]["is_owner"]) and (today - (since or due)).days > NOT_STARTED:
                # It should be in the tracker by now. Their assistant may be off, and nobody else would notice.
                not_started.append({"With": who, "Trip ID": tid, "Task": f"{title} · {name}", "Due since": (since or due).isoformat()})

        def on(rule):
            return R[rule]["on"]

        def days(rule):
            return R[rule]["days"]

        label = p["process"]["phases"]

        # --- keep the steps honest
        if on("PHASE_ADVANCE") and dep and ret:
            want = "commence" if dep <= today <= ret else "capture" if today > ret else None
            if want and phase != want and label[want] != label[phase]:
                add("PHASE_ADVANCE", "Flag", today, f"Move from {label[phase]} to {label[want]}",
                    "By its dates, the trip has " + ("started." if want == "commence" else "ended."), suffix=want)
            elif phase == "confirm" and 0 <= until <= days("PHASE_ADVANCE") and label["connect"] != label["confirm"]:
                add("PHASE_ADVANCE", "Flag", today, f"Move from {label['confirm']} to {label['connect']}",
                    f"Departs in {until} days, so final preparations start now.", suffix="connect")

        # --- money and insurance
        deposit, due, paid = when(f, "Deposit paid date"), when(f, "Final payment due"), when(f, "Final payment paid date")
        ins = p["process"]["insurance"]
        if on("INSURANCE_QUOTE") and deposit and deposit <= today and (until is None or until > 0) \
                and f.get("Insurance", "Not quoted") == "Not quoted":
            age, closes = (today - deposit).days, deposit + timedelta(days=ins["window_days"])
            note = f"Deposit paid {deposit}."
            if ins["window_days"]:
                note += (f" The early-purchase window for pre-existing conditions closes {closes}." if closes >= today
                         else f" The early-purchase window for pre-existing conditions closed {closes}: don't promise that cover.")
            urgent = ins["window_days"] and ins["urgent_day"] <= age <= ins["window_days"]
            add("INSURANCE_QUOTE", "Draft", deposit + timedelta(days=days("INSURANCE_QUOTE")),
                "Travel insurance" + (" (URGENT)" if urgent else ""), note)

        if on("INSURANCE_UPDATE") and paid and paid <= today and (until is None or until > 0) \
                and f.get("Insurance") != "Declined" and not f.get("Insurance updated"):
            total = f.get("Trip total")
            add("INSURANCE_UPDATE", "Draft", paid + timedelta(days=days("INSURANCE_UPDATE")), "Travel insurance: bring it up to the final cost",
                f"Final payment received {paid}. " + ("They have a policy." if f.get("Insurance") == "Purchased" else "No policy yet, so this is the last good moment to offer one.")
                + (f" Trip total: {money}{total}." if total else " Take the trip's total from the final invoice." if private else " The trip total isn't in the tracker."))
        if on("INSURANCE_FORM") and f.get("Insurance") == "Declined" and not f.get("Insurance form signed") and (until is None or until > 0):
            add("INSURANCE_FORM", "Draft", today, "Form for declined insurance", "The client said no to insurance. Ask them to sign the form that says so.")
        if on("FLIGHT_QUESTIONS") and deposit and deposit <= today and (until is None or until > days("READINESS")) and not any(b.get("Type") == "Flight" for b in bks) \
                and f.get("Air booked by") in [None] + list(p["process"]["air_agency_values"]):
            add("FLIGHT_QUESTIONS", "Draft", deposit + timedelta(days=days("FLIGHT_QUESTIONS")), "Flights: ask how they'd like to fly",
                f"Deposit paid {deposit}. {p['process']['flight_desk']['name']} books the flights once the client has answered.")
        if on("COMMISSION_LOG"):
            for b in bks:
                if pays(b) and not b.get("Commission logged") and not b.get("Commission received"):
                    add("COMMISSION_LOG", "Flag", today, f"Enter in {p['tools']['commission']['name']}: {b.get('Supplier') or b.get('Booking')}",
                        "; ".join(f"{c}: {b[c]}" for c in ("Type", "Start date", "End date", "Confirmation #", "Booked via", "Commission expected") if b.get(c)), booking=b)

        amount = f.get("Final payment amount")
        if amount and re.fullmatch(r"\d+(\.\d+)?", str(amount)):
            amount = f"{money}{float(amount):,.2f}".replace(".00", "")
        if on("PAYMENT_RECEIVED"):
            for which, got in (("Deposit", deposit), ("Final", paid)):
                if got and 0 <= (today - got).days <= days("PAYMENT_RECEIVED"):
                    if which == "Deposit":
                        note = f"Deposit received {got}. " + (
                            (f"Final payment is due {due}. Take both amounts from the invoice or the payment notice." if private else f"Final payment of {amount or '[amount]'} is due {due}.") if due and not paid
                            else "" if paid else "No final payment date set: [MISSING: final payment due date].")
                    else:
                        gaps, _ = readiness(p, f, bks, hotels)
                        note = f"Final payment received {got}." + (
                            " Still open with the client: " + "; ".join(gaps) + "." if gaps else "")
                    add("PAYMENT_RECEIVED", "Draft", got, f"{which} payment thank-you", note.strip(), suffix=which)
        if on("FINAL_PAYMENT_REMINDER") and due and not paid:
            if today > due:
                add("FINAL_PAYMENT_OVERDUE", "Flag", today, "Final payment overdue",
                    f"Was due {due}. Check your payment records before contacting the client.")
            elif (due - today).days <= days("FINAL_PAYMENT_REMINDER"):
                add("FINAL_PAYMENT_REMINDER", "Draft", due - timedelta(days=days("FINAL_PAYMENT_REMINDER")),
                    "Final payment reminder", f"Due {due}. Take the amount from the invoice or the client's own emails." if private else f"{amount or '[MISSING: amount]'} due {due}.")
        mine = everyone or me in (lead, support)
        if mine and due and not paid and 0 <= (due - today).days <= 14:
            coming.append((due.isoformat(), f"{name}: final payment due"))

        # --- before departure
        if until is not None and until >= 0:
            if mine and until <= 14:
                coming.append((dep.isoformat(), f"{name}: departs"))
            ent = [x.strip() for x in str(f.get("Entry requirements", "")).split(",") if x.strip()]
            if on("ENTRY_CHECK") and until <= days("ENTRY_CHECK") and not f.get("Entry info sent") and ent != ["None"]:
                unknown = "Unknown" in ent
                add("ENTRY_CHECK", "Flag" if unknown else "Draft", dep - timedelta(days=days("ENTRY_CHECK")), "Entry requirements",
                    (f"Requirements: {', '.join(ent)}." if ent else "Not worked out yet.")
                    + (" Check the unknown part on its official site first." if unknown else ""))
            for h in hotels:
                hs = when(h, "Start date", f"{h.get('Supplier') or 'hotel'} start date")
                if not hs or hs < today:
                    continue
                left, hotel = (hs - today).days, h.get("Supplier") or h.get("Booking")
                if on("CONCIERGE_INTRO") and left <= days("CONCIERGE_INTRO") and not h.get("Concierge intro sent"):
                    add("CONCIERGE_INTRO", "Draft", hs - timedelta(days=days("CONCIERGE_INTRO")),
                        f"Concierge introduction: {hotel}", booking=h)
                asked = when(h, "Concierge intro sent", f"{hotel} 'Concierge intro sent'")
                if on("HOTEL_FOLLOW_UP") and asked and (today - asked).days >= days("HOTEL_FOLLOW_UP") and "reply received" not in str(h.get("Notes", "")).lower():
                    add("HOTEL_FOLLOW_UP", "Draft", asked + timedelta(days=days("HOTEL_FOLLOW_UP")), f"No answer yet: {hotel}",
                        f"Asked {asked}, stay starts {hs}.", booking=h)
                if on("VIP_NOTE") and left <= days("VIP_NOTE") and not h.get("VIP note sent"):
                    add("VIP_NOTE", "Draft", hs - timedelta(days=days("VIP_NOTE")), f"VIP note: {hotel}",
                        f"A DMC is involved: {f['DMC']}." if f.get("DMC") else "No DMC on this trip.", booking=h)
                if on("HOTEL_RECONFIRM") and left <= days("HOTEL_RECONFIRM") and not h.get("Reconfirmed"):
                    add("HOTEL_RECONFIRM", "Draft", hs - timedelta(days=days("HOTEL_RECONFIRM")),
                        f"Hotel reconfirmation: {hotel}", booking=h)
            for rule, stage in (("READINESS_FINAL", "final"), ("READINESS", "first")):
                if on(rule) and until <= days(rule):
                    ask, fix = readiness(p, f, bks, hotels, f"ENTRY_CHECK|{tid}" in existing)
                    if ask and not f.get("Final docs sent"):
                        add("CLIENT_DETAILS_REQUEST", "Draft", dep - timedelta(days=days(rule)),
                            "Details to confirm with the client", "Ask about: " + "; ".join(ask), suffix=stage)
                    if fix:
                        add("CONNECT_READINESS", "Flag", today, f"Gaps to close ({len(fix)}), departs in {until} days",
                            "; ".join(fix), suffix=stage, since=dep - timedelta(days=days(rule)))
                    break
            for b in bks:
                bs = when(b, "Start date", f"{b.get('Supplier') or 'booking'} start date") if b.get("Type") != "Hotel" else read_day(b.get("Start date"))
                if not bs or bs < today:
                    continue
                left, what = (bs - today).days, b.get("Supplier") or b.get("Booking")
                if on("UNCONFIRMED_BOOKING") and left <= days("UNCONFIRMED_BOOKING") and b.get("Status") in ("Requested", "Held"):
                    add("UNCONFIRMED_BOOKING", "Flag", today, f"{b.get('Type', 'Booking')} still {b['Status'].lower()}: {what}",
                        f"Starts {bs} ({left} days). Confirm it with the supplier or release it.", booking=b,
                        since=bs - timedelta(days=days("UNCONFIRMED_BOOKING")))
                if on("TRANSFER_RECONFIRM") and b.get("Type") == "Transfer" and b.get("Status") == "Confirmed" \
                        and left <= days("TRANSFER_RECONFIRM") and not b.get("Reconfirmed"):
                    add("TRANSFER_RECONFIRM", "Draft", bs - timedelta(days=days("TRANSFER_RECONFIRM")),
                        f"Transfer reconfirmation: {what}", "Include flight number, arrival time, passengers and luggage.", booking=b)
            if on("ITINERARY_QA") and until <= days("ITINERARY_QA") and not f.get("QA done"):
                add("ITINERARY_QA", "Draft", dep - timedelta(days=days("ITINERARY_QA")), "Itinerary check",
                    f.get("Itinerary link", "No itinerary link in the tracker."))
            if on("FINAL_ITINERARY") and until <= days("FINAL_ITINERARY") and not f.get("Final docs sent") \
                    and (f.get("QA done") or not on("ITINERARY_QA")):
                note = ""
                if p["process"]["client_itinerary"] == "page":
                    note = "Rebuild with the existing link and passcode." if f.get("Mobile itinerary slug") \
                        else "First build: record the link name and passcode."
                add("FINAL_ITINERARY", "Draft", dep - timedelta(days=days("FINAL_ITINERARY")), "Final itinerary and email", note)
            if on("FINAL_DOCS_LATE") and until <= days("FINAL_DOCS_LATE") and not f.get("Final docs sent"):
                add("FINAL_DOCS_LATE", "Flag", today, "Final documents not sent yet", f"Departs in {until} days.")

        # --- traveling
        if on("ARRIVAL_CHECKIN") and dep and ret and dep <= today <= ret and not f.get("Arrival check-in sent"):
            starts = [d for d in (read_day(h.get("Start date")) for h in hotels) if d]
            first = min(starts or [dep]) + timedelta(days=days("ARRIVAL_CHECKIN"))
            if today >= first:
                add("ARRIVAL_CHECKIN", "Draft", first, "Arrival check-in")

        # --- home again
        if since is not None and since >= 0:
            if on("WELCOME_HOME") and days("WELCOME_HOME") <= since <= max(LATE_WELCOME, days("WELCOME_HOME")) \
                    and not f.get("Welcome home sent"):
                add("WELCOME_HOME", "Draft", ret + timedelta(days=days("WELCOME_HOME")), "Welcome home")
            if on("REBOOK_NUDGE") and days("REBOOK_NUDGE") <= since <= days("REBOOK_NUDGE") + REBOOK_WINDOW:
                add("REBOOK_NUDGE", "Draft", ret + timedelta(days=days("REBOOK_NUDGE")), "Next-trip note")
        if on("COMMISSION_DUE"):
            for b in bks:
                be = read_day(b.get("End date") or b.get("Start date"))
                if expects(b) and be \
                        and (today - be).days >= days("COMMISSION_DUE"):
                    add("COMMISSION_DUE", "Flag", be + timedelta(days=days("COMMISSION_DUE")),
                        f"Commission outstanding: {b.get('Supplier') or b.get('Booking')}",
                        owed(b, be), booking=b)

        # --- gone quiet
        if on("STALE_TRIP") and phase in ("consult", "curate"):
            last = read_day(f.get("Last client touch")) or read_day(f.get("Inquiry date"))
            if last and (today - last).days >= days("STALE_TRIP"):
                # one flag per quiet spell: a new contact date starts a new one
                add("STALE_TRIP", "Flag", today, f"No client contact in {(today - last).days} days", suffix=last.isoformat())

    # Many agencies archive a trip long before its commission is due, so closed trips are checked for that one thing.
    for f, b in closed_owing:
        tid, end = f["Trip ID"], read_day(b.get("End date") or b.get("Start date"))
        key, wait = f"COMMISSION_DUE|{tid}|{b['Booking ID']}", R["COMMISSION_DUE"]
        if not wait["on"] or key in existing or not end or not wait["days"] <= (today - end).days <= OLD_COMMISSION:
            continue
        lead, support = crew(f)
        who = support if support and "COMMISSION_DUE" in p["process"]["support_jobs"] else lead
        if everyone or who == me:
            existing.add(key)
            out.append({"Key": key, "Trip ID": tid, "Task": f"Commission outstanding: {b.get('Supplier') or b.get('Booking')} · {f.get('Trip') or tid}",
                        "Trigger": "COMMISSION_DUE", "Kind": "Flag", "Due": (end + timedelta(days=wait["days"])).isoformat(), "Advisor": who,
                        "Status": "To do", "Draft link": "", "Created": today.isoformat(), "Notes": owed(b, end) + " The trip is closed."})

    # A task stays with the person named on it: the draft is in their mailbox. No name, or someone who left: the trip's lead.
    yours = [t for t in tasks if everyone or me == (t.get("Advisor") if t.get("Advisor") in known else leads.get(t.get("Trip ID"), intake))]
    open_flags, unfinished, settled = [], [], []
    for t in yours:
        if t.get("Status") != "To do":
            continue
        by_hand = t.get("Trigger") not in schema.TRIGGERS or t.get("Trigger") in ("MANUAL", "ITINERARY_UPDATE")
        if not by_hand and t["Key"] not in true_now and t.get("Trip ID") not in unsure:
            settled.append(t)       # the reason is gone: paid, confirmed, moved on
        elif t.get("Kind") == "Draft":
            unfinished.append(t)
        else:
            if true_now.get(t["Key"]):   # "departs in 12 days", not the count from the day it was raised
                t = dict(t, Task=true_now[t["Key"]][0], Now=true_now[t["Key"]][1])
            open_flags.append(t)
    waiting = []
    for t in yours:
        made = read_day(t.get("Created"))
        if t.get("Status") == "Drafted" and (made is None or (today - made).days >= 2):
            waiting.append(t)
    cols = [c for c, _ in schema.tabs(p)["Tasks"]]
    out.sort(key=lambda t: (t["Kind"] != "Flag", t["Due"]))
    return {"today": today.isoformat(), "advisor": "everyone" if everyone else me,
            "new_tasks": out, "append_rows": [[t[c] for c in cols] for t in out],
            "unfinished": unfinished, "open_flags": open_flags, "settled": settled, "waiting_on_send": waiting,
            "not_started": not_started,
            "coming_up": [x for _, x in sorted(set((d, f"{d}  {x}") for d, x in coming))],
            "check_the_tracker": list(dict.fromkeys(warnings))}


def overview(p, data, today):
    """Every open trip at a glance, for whoever runs the agency: who leads it, whose move it is, and what's stuck. Look only."""
    r = run(p, data, today, everyone=True)
    trips = [f for f in schema.rows(p, data.get("Trips"), "Trips")]
    known, label = {m["tracker_name"] for m in p["team"]}, p["process"]["phases"]

    def read(v):
        return day(v, p["agency"]["slash_dates"])

    def age(v):
        d = read(v)
        return (today - d).days if d else None
    why = {}

    def stuck(tid, text, days=0):
        why.setdefault(tid, []).append((days or 0, text))
    for t in r["new_tasks"]:
        late = (today - read(t["Due"])).days
        if t["Trigger"] in ("STALE_TRIP", "FINAL_PAYMENT_OVERDUE", "FINAL_DOCS_LATE", "UNCONFIRMED_BOOKING", "CONNECT_READINESS"):
            stuck(t["Trip ID"], t["Task"].split(" · ")[0], late)
        elif t["Kind"] == "Draft" and late > NOT_STARTED and t["Advisor"] in running(p):
            stuck(t["Trip ID"], f"{t['Task'].split(' · ')[0]} (due {t['Due']}, not started)", late)
    for t in r["open_flags"]:
        n = age(t.get("Created"))
        if n is None or n >= QUIET:
            stuck(t.get("Trip ID"), f"waiting for a decision{f' for {n} days' if n else ''}: {str(t.get('Task', '')).split(' · ')[0]}", n)
    for t in r["waiting_on_send"]:
        n = age(t.get("Created"))
        if n is None or n >= QUIET:
            stuck(t.get("Trip ID"), f"draft not sent{f' for {n} days' if n else ''}: {str(t.get('Task', '')).split(' · ')[0]}", n)
    rows, people, months = [], {}, {}
    for f in trips:
        phase, dep, lead = phase_key(p, f.get("Phase")), read(f.get("Depart date")), f.get("Advisor") if f.get("Advisor") in known else ""
        if phase in ("confirm", "connect", "commence", "capture", "closed") and dep:
            m = months.setdefault(dep.strftime("%Y-%m"), {})
            m[lead or "No advisor"] = m.get(lead or "No advisor", 0) + 1
        if phase not in ACTIVE:
            continue
        tid, quiet = f["Trip ID"], age(f.get("Last client touch") or f.get("Inquiry date"))
        if not lead:
            stuck(tid, "nobody leads it yet", quiet)
        reasons = [t for _, t in sorted(why.get(tid, []), key=lambda x: -x[0])]
        side = {"Us": lead or p["intake"]["tracker_name"], "Client": "the client", "Supplier": "a supplier"}.get(f.get("Waiting on"), "")
        rows.append({"Trip ID": tid, "trip": f.get("Trip") or tid, "step": label[phase], "lead": lead, "next_move": side or (lead if reasons else ""),
                     "leaves": dep.isoformat() if dep else "", "days_since_contact": quiet, "stuck": reasons})
        who = people.setdefault(lead or "No advisor", {"planning": 0, "booked": 0, "traveling": 0, "home": 0, "stuck": 0})
        who["planning" if phase in ("inquiry", "consult", "curate") else "traveling" if phase == "commence" else "home" if phase == "capture" else "booked"] += 1
        who["stuck"] += bool(reasons)
    worst = {tid: max(n for n, _ in v) for tid, v in why.items()}
    held = sorted((x for x in rows if x["stuck"]), key=lambda x: -worst.get(x["Trip ID"], 0))
    return {"today": today.isoformat(), "stuck": held, "moving": [x for x in rows if not x["stuck"]], "people": people,
            "booked_trips_by_departure_month": dict(sorted(months.items()))}
