"""The agency profile: everything that differs from one agency to the next, in one validated file.

agency.json  shared by the whole team (brand, voice, tools, process, timing)
me.json      this computer only (which advisor is using it)
"""
import copy, json, os, re

from . import UserError, home
from . import tools as toolbox

PHASES = ["inquiry", "consult", "curate", "confirm", "connect", "commence", "capture", "future", "closed", "lost"]
PHASE_LABELS = dict(zip(PHASES, ["Inquiry", "Discovery", "Planning", "Booked", "Final prep", "Traveling",
                                 "Welcome home", "Future trips", "Closed", "Lost"]))
# What each step means, so an agency can match its own names to them during setup.
PHASE_MEANING = {
    "inquiry": "someone has asked about a trip; no call yet",
    "consult": "discovery call, client profile, planning fee",
    "curate": "designing and proposing; nothing deposited",
    "confirm": "deposit paid; booking everything",
    "connect": "the last month before departure",
    "commence": "the client is traveling",
    "capture": "home again: thank-you, feedback, commission",
    "future": "an idea for later: nothing to do until the client is ready",
    "closed": "finished", "lost": "cancelled or went elsewhere"}

# rule -> (default days, on by default, what it controls). Days can be changed in the profile or on the tracker's Settings tab.
RULES = {
    "INSURANCE_QUOTE": (2, True, "Days after the deposit to have the travel insurance email out"),
    "INSURANCE_UPDATE": (1, True, "Days after the final payment to bring the travel insurance up to the trip's final cost"),
    "INSURANCE_FORM": (0, True, "When a client declines insurance, draft the email with the form to sign"),
    "FLIGHT_QUESTIONS": (2, True, "Days after the deposit to ask how the client wants to fly, before asking your flight desk"),
    "COMMISSION_LOG": (0, True, "List confirmed bookings that aren't in your commission system yet"),
    "FINAL_PAYMENT_REMINDER": (7, True, "Days before final payment is due to draft the reminder"),
    "PAYMENT_RECEIVED": (7, True, "Draft a payment thank-you for payments recorded in the last this-many days"),
    "ENTRY_CHECK": (45, True, "Days before departure to send entry requirements (visas, ETAs, passports)"),
    "CONCIERGE_INTRO": (30, True, "Days before each hotel stay to draft the concierge introduction"),
    "HOTEL_FOLLOW_UP": (4, True, "Days without an answer to a concierge introduction before drafting a follow-up to the hotel"),
    "VIP_NOTE": (14, True, "Days before each hotel stay to draft the VIP note"),
    "HOTEL_RECONFIRM": (10, True, "Days before each hotel stay to draft the reconfirmation"),
    "PHASE_ADVANCE": (30, True, "Days before departure to suggest moving a booked trip into final prep"),
    "READINESS": (21, True, "Days before departure for the first check for gaps (insurance, flights, transfers, confirmations)"),
    "READINESS_FINAL": (7, True, "Days before departure for the second, final gap check"),
    "UNCONFIRMED_BOOKING": (21, True, "Days before a booking starts to flag it if it's still Requested or Held"),
    "TRANSFER_RECONFIRM": (3, True, "Days before each transfer to draft the reconfirmation to the transfer company"),
    "ITINERARY_QA": (16, True, "Days before departure to check the itinerary for mistakes"),
    "FINAL_ITINERARY": (14, True, "Days before departure to prepare the final itinerary and its email"),
    "FINAL_DOCS_LATE": (10, True, "Days before departure to flag final documents that haven't gone out"),
    "ARRIVAL_CHECKIN": (0, True, "Days after arrival to draft the checking-in note"),
    "WELCOME_HOME": (2, True, "Days after return to draft the welcome-home note"),
    "REBOOK_NUDGE": (270, True, "Days after return to draft a next-trip note"),
    "STALE_TRIP": (10, True, "Days without client contact, while planning, before flagging a trip"),
    "COMMISSION_DUE": (60, True, "Days after a booking ends to flag unpaid commission"),
}

# What a Support person can take over on a shared trip, in plain words. The Advisor keeps everything else.
SHAREABLE = {
    "CONCIERGE_INTRO": "concierge introductions", "HOTEL_FOLLOW_UP": "following up with hotels that haven't answered", "VIP_NOTE": "VIP notes to hotels", "HOTEL_RECONFIRM": "hotel reconfirmations",
    "TRANSFER_RECONFIRM": "transfer reconfirmations", "UNCONFIRMED_BOOKING": "bookings that still need confirming",
    "ITINERARY_QA": "the itinerary check", "COMMISSION_DUE": "unpaid commission", "INSURANCE_QUOTE": "travel insurance emails",
    "INSURANCE_UPDATE": "updating insurance after the final payment", "INSURANCE_FORM": "the form for clients who decline insurance",
    "COMMISSION_LOG": "entering bookings in the commission system", "FLIGHT_QUESTIONS": "asking clients how they'd like to fly",
    "ENTRY_CHECK": "entry requirements emails", "CLIENT_DETAILS_REQUEST": "asking the client for missing details",
    "CONNECT_READINESS": "closing gaps before departure", "FINAL_ITINERARY": "the final itinerary and its email",
    "FINAL_DOCS_LATE": "late final documents"}

DEFAULTS = {
    "schema": 1,
    "agency": {"short_name": "", "tagline": "", "website": "", "home_timezone": "America/New_York",
               "currency": "USD", "currency_symbol": "$", "client_passport": "US", "slash_dates": "month-first", "affiliation": "", "agency_number": "",
               "memberships": [], "instagram": "", "review_request": "", "after_hours_line": "", "focus": ""},
    "team": [],
    "voice": {"summary": "Warm, clear and personal. Write like a trusted advisor, not a booking engine.",
              "greeting": "Hi [client first names],", "signoff": "Warmly,", "closing_line": "",
              "use": [], "avoid": [],
              "new_clients": "", "returning_clients": "",   # how the tone changes, if it does
              "learn_from": "sent-mail",   # or "templates": one approved set of wording for everybody, and nobody's sent mail is read for style
              "examples_from": []},         # with "templates": team ids whose own sent emails the approved set is made from, if the owner chose that
    "brand": {"logo": "", "icon": "", "colors": {"primary": "#3D5A6C", "ink": "#2B2B2B", "background": "#FFFFFF"},
              "fonts": {"heading": "Lora", "body": "Inter"}, "font_files": {}, "corners": "soft"},
    "tools": {},
    "process": {
        "phases": PHASE_LABELS, "planning_fee": True,
        "planning_fee_line": "",      # one sentence a client can read: what the fee is, in the agency's own words
        "insurance": {"handled_by": "agency", "provider": "", "window_days": 14, "urgent_day": 10,
                      "recheck_after_final": False, "decline_form": False},
        "air_options": ["Agency", "Client", "Not needed"], "air_agency_values": ["Agency"],
        "flight_desk": {"name": "", "email": ""},   # an outside team that books flights for the agency
        "hotel_sources": [],          # where they look up hotels and rates, besides the hotel's own site
        "concierge_asks": [],         # what to ask each hotel to recommend, such as restaurants, spa, golf
        "first_reply": "times",       # or "questions": ask first, and offer the call once the client has answered
        "booking_link": "",           # a page where clients pick their own call time
        "trip_types": ["Custom", "Hotel only", "Cruise", "Group"],
        "proposals_in": "page",       # or "itinerary": proposals are built in the itinerary tool
        "passport_check": False, "confirm_to_client": False, "owner_overview": True,
        "programs": [], "client_itinerary": "page", "commissions_tracked": True,
        "amounts": "everyone",        # or "owners": trip totals, payments and commission amounts stay off the shared tracker, on a page only the owners can open
        "proposal_note": "Pricing and availability are subject to change until bookings are confirmed.",
        "budget_floor_note": "", "extra_rules": [],
        # "past-trips": it may put together a sample, only from trips in the agency's own library, for the advisor to rework
        # "advisor": it finds options and checks, and never writes a client's day-by-day plan
        "day_plans_by": "assistant",
        # Teams: who takes website inquiries and trips with no advisor (a team id; empty means the first owner),
        # the shared addresses inquiries arrive at, and what a trip's Support person does.
        "intake": "", "inquiry_addresses": [],
        "intake_assigns": False,      # the intake person decides who leads each new trip, so it starts with no advisor
        "assistant_users": [],        # team ids that have the assistant so far; empty means everyone
        "support_jobs": ["CONCIERGE_INTRO", "HOTEL_FOLLOW_UP", "VIP_NOTE", "HOTEL_RECONFIRM", "TRANSFER_RECONFIRM", "UNCONFIRMED_BOOKING",
                         "ITINERARY_QA", "COMMISSION_DUE"]},
    "rules": {},
    "content": {"on": False, "blog": True, "instagram": True, "blog_day": "Thursday", "blog_time": "09:00",
                "instagram_day": "Tuesday", "instagram_time": "11:00", "audience": "", "themes": [], "banned_words": [],
                "notes_doc": "",      # the shared document where the team pastes voice memos for the blog
                "journal_name": "Journal", "journal_intro": "", "cta_line": "Where would you like to go?", "cta_text": "Plan a trip", "cta_url": ""},
    "schedule": {"daily": "weekdays 07:00", "inbox": "weekdays 09:00, 13:00, 16:30",
                 "owners": "Mondays 07:30", "content_draft": "Mondays 08:00", "content_schedule": "weekdays 10:00, 15:00"},
}
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
ROLES = ("owner", "advisor", "support")


def merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def path(*parts):
    return os.path.join(home(), *parts)


def read_json(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise UserError(f"{p} isn't valid JSON (line {e.lineno}): {e.msg}")


def write_json(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, p)


def problems(p):
    """Every reason this profile can't be used, in words an agency owner understands."""
    out = []
    a = p["agency"]
    if not a.get("name"):
        out.append("agency.name is missing")
    if not p["team"]:
        out.append("team is empty: add at least one advisor")
    ids, names = set(), set()
    users = p["process"]["assistant_users"]
    for i, m in enumerate(p["team"]):
        who = m.get("name") or f"team member {i + 1}"
        for k in ("id", "name", "email"):
            if k == "email" and isinstance(users, list) and users and m.get("id") not in users:
                continue   # a colleague who doesn't have the assistant yet; their email is needed the day they join
            if not m.get(k):
                out.append(f"{who}: {k} is missing")
        if m.get("id") and not re.fullmatch(r"[a-z0-9-]+", m["id"]):
            out.append(f"{who}: id must be lowercase letters, digits or hyphens")
        if m.get("id") in ids:
            out.append(f"{who}: id '{m['id']}' is used twice")
        if m.get("tracker_name") in names:
            out.append(f"{who}: two people are called '{m['tracker_name']}' in the tracker; set a different tracker_name")
        ids.add(m.get("id")); names.add(m.get("tracker_name"))
        if not str(m.get("booking_link") or "https://").startswith("https://"):
            out.append(f"{who}: booking_link should be a web address that starts with https://")
        if m.get("role") not in ROLES:
            out.append(f"{who}: role must be one of {', '.join(ROLES)}")
    if p["team"] and not any(m.get("role") == "owner" for m in p["team"]):
        out.append("nobody on the team has the role 'owner' (the person who approves setup and changes shared settings)")
    if p["process"]["intake"] and p["process"]["intake"] not in ids:
        out.append(f"process.intake: '{p['process']['intake']}' isn't an id on the team list")
    if not isinstance(users, list) or [u for u in users if u not in ids]:
        out.append("process.assistant_users should be a list of ids from the team list, or empty for everyone")
    if p["process"]["proposals_in"] not in ("page", "itinerary"):
        out.append("process.proposals_in must be page or itinerary")
    elif p["process"]["proposals_in"] == "itinerary" and p["tools"].get("itinerary", {}).get("id", "none") == "none":
        out.append("proposals_in is 'itinerary' but no itinerary tool is chosen")
    jobs = p["process"]["support_jobs"]
    if not isinstance(jobs, list) or [j for j in jobs if j not in SHAREABLE]:
        out.append("process.support_jobs must be a list made from: " + ", ".join(SHAREABLE))
    elif ("VIP_NOTE" in jobs) != ("HOTEL_RECONFIRM" in jobs):
        out.append("process.support_jobs: VIP_NOTE and HOTEL_RECONFIRM go together, because the reconfirmation looks for the hotel's answer to the VIP note")
    for k, v in p["brand"]["colors"].items():
        if not HEX.match(str(v)):
            out.append(f"brand.colors.{k}: '{v}' isn't a color like #3D5A6C")
    if a.get("slash_dates") not in ("month-first", "day-first"):
        out.append("agency.slash_dates must be month-first (3/4 is March 4) or day-first")
    missing = [k for k in PHASES if not p["process"]["phases"].get(k)]
    if missing:
        out.append("process.phases has no name for: " + ", ".join(missing))
    if p["process"]["insurance"]["handled_by"] not in ("agency", "partner", "none"):
        out.append("process.insurance.handled_by must be agency, partner or none")
    if p["process"]["client_itinerary"] not in ("page", "tool", "document"):
        out.append("process.client_itinerary must be page, tool or document")
    for k, choices in (("day_plans_by", ("assistant", "past-trips", "advisor")), ("first_reply", ("times", "questions"))):
        if p["process"][k] not in choices:
            out.append(f"process.{k} must be {', '.join(choices[:-1])} or {choices[-1]}")
    if p["process"]["amounts"] not in ("everyone", "owners"):
        out.append("process.amounts must be everyone or owners")
    if p["voice"]["learn_from"] not in ("sent-mail", "templates"):
        out.append("voice.learn_from must be sent-mail or templates")
    if not isinstance(p["voice"]["examples_from"], list) or [i for i in p["voice"]["examples_from"] if i not in ids]:
        out.append("voice.examples_from should be a list of ids from the team list")
    if not str(p["process"]["booking_link"] or "https://").startswith("https://"):
        out.append("process.booking_link should be a web address that starts with https://")
    for k in ("hotel_sources", "concierge_asks", "trip_types"):
        if not isinstance(p["process"][k], list):
            out.append(f"process.{k} should be a list")
    if not isinstance(p["process"]["flight_desk"], dict):
        out.append("process.flight_desk should look like {\"name\": \"…\", \"email\": \"…\"}")
    for r, v in p["rules"].items():
        if r not in RULES:
            out.append(f"rules.{r} isn't a rule the assistant knows")
        elif not isinstance(v, dict) or not isinstance(v.get("days", 0), int) or v.get("days", 0) < 0:
            out.append(f"rules.{r} should look like {{\"on\": true, \"days\": 14}}")
    out += toolbox.problems(p["tools"])
    if p["process"]["client_itinerary"] == "page" and p["tools"].get("page_host", {}).get("id", "none") == "none":
        out.append("client_itinerary is 'page' but no page_host tool is chosen (use netlify, or set client_itinerary to tool or document)")
    if p["process"]["client_itinerary"] == "tool" and p["tools"].get("itinerary", {}).get("id", "none") == "none":
        out.append("client_itinerary is 'tool' but no itinerary tool is chosen")
    if p["content"]["on"] and p["content"]["blog"] and p["tools"].get("website", {}).get("id", "none") == "none":
        out.append("weekly blog is on but no website tool is chosen (turn content.blog off, or choose a website tool)")
    return out


def switched_off(p):
    """Rules that can't apply to how this agency works, whatever its timing says."""
    ins, c = p["process"]["insurance"], p["process"]["commissions_tracked"]
    desk = p["process"]["flight_desk"]
    return [r for r, no in (("INSURANCE_QUOTE", ins["handled_by"] == "none"),
                            ("INSURANCE_UPDATE", ins["handled_by"] != "agency" or not ins["recheck_after_final"]),
                            ("INSURANCE_FORM", ins["handled_by"] == "none" or not ins["decline_form"]),
                            ("FLIGHT_QUESTIONS", not (isinstance(desk, dict) and desk.get("name"))),
                            ("COMMISSION_DUE", not c), ("COMMISSION_LOG", not c or p["tools"].get("commission", {}).get("id", "none") in ("none", ""))) if no]


def fill(raw):
    """Profile + defaults + derived values. Everything downstream reads this shape."""
    p = merge(DEFAULTS, raw)
    a = p["agency"]
    a["short_name"] = a.get("short_name") or a.get("name", "")
    for m in p["team"]:
        m.setdefault("role", "advisor")
        m["first_name"] = m.get("first_name") or (m.get("name") or "").split(" ")[0]
        m["tracker_name"] = m.get("tracker_name") or m["first_name"]
        for k in ("title", "phone", "chat_id", "signoff", "booking_link"):
            m.setdefault(k, "")
    p["tools"] = toolbox.fill(p["tools"])
    rules = {}
    never = switched_off(p)
    for r, (days, on, what) in RULES.items():
        given = raw.get("rules", {}).get(r, {}) if isinstance(raw.get("rules", {}).get(r, {}), dict) else {}
        rules[r] = {"days": given.get("days", days), "on": given.get("on", on), "what": what}
    # Rules that make no sense for how this agency works are switched off here, once, so no playbook has to ask.
    for r in never:
        rules[r]["on"] = False
    if p["tools"]["itinerary"]["id"] == "none" and p["process"]["client_itinerary"] != "page":
        rules["ITINERARY_QA"]["on"] = False
    p["_rules_raw"], p["rules"] = p["rules"], rules
    return p


def load(check=True):
    f = path("agency.json")
    if not os.path.exists(f):
        raise UserError("This computer isn't set up yet. Ask Claude to \"set up my travel assistant\".")
    raw = read_json(f)
    p = fill(raw)
    if check:
        bad = problems(dict(p, rules=raw.get("rules", {})))
        if bad:
            raise UserError("The agency profile needs fixing:\n- " + "\n- ".join(bad))
    me = read_json(path("me.json")) if os.path.exists(path("me.json")) else {}
    p["me"] = next((m for m in p["team"] if m["id"] == me.get("advisor")), None)
    if p["me"] is None and len(p["team"]) == 1:
        p["me"] = p["team"][0]
    if p["me"] is None:
        raise UserError("I don't know which advisor uses this computer. Run: aa.py me <advisor id>. Team: "
                        + ", ".join(m["id"] for m in p["team"]))
    # Jobs that must happen once for the whole agency belong to one named person, however many owners there are.
    first_owner = next((m for m in p["team"] if m["role"] == "owner"), p["team"][0])
    p["intake"] = next((m for m in p["team"] if m["id"] == p["process"]["intake"]), first_owner)
    p["me"] = dict(p["me"], is_owner=p["me"]["role"] == "owner", is_support=p["me"]["role"] == "support",
                   is_intake=p["me"]["id"] == p["intake"]["id"], runs_marketing=p["me"]["id"] == first_owner["id"],
                   signoff=p["me"]["signoff"] or p["voice"]["signoff"])
    if p["me"]["booking_link"]:   # someone with a booking page of their own never sends clients to a colleague's
        p["process"]["booking_link"] = p["me"]["booking_link"]
    p["is_group"] = len(p["team"]) > 1
    return p


def save(raw):
    if not isinstance(raw, dict):
        raise UserError("Not saved. That file doesn't hold a profile: it should be the whole JSON object, as in profile_example.json.")
    p = fill(raw)
    bad = problems(dict(p, rules=raw.get("rules", {})))
    if bad:
        raise UserError("Not saved. The agency profile needs fixing:\n- " + "\n- ".join(bad))
    write_json(path("agency.json"), raw)
    return p


def phase_key(p, label):
    """The agency's own phase name -> our step. Two steps may share a name; the earliest one wins."""
    want = str(label or "").strip().lower()
    for k in PHASES:
        if str(p["process"]["phases"][k]).strip().lower() == want:
            return k
    return None
