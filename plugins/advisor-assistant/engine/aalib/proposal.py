"""A client proposal page in the agency's brand, from a JSON spec. See reference/proposal_spec.md."""
import html, json, os

from . import ROOT, UserError, profile, theme


def e(s):
    return html.escape(html.unescape(str(s or "")), quote=True)


def rich(s):
    out = html.escape(html.unescape(str(s or "")), quote=False)
    for t in ("strong", "em", "b", "i", "br"):
        out = out.replace(f"&lt;{t}&gt;", f"<{t}>").replace(f"&lt;/{t}&gt;", f"</{t}>").replace(f"&lt;{t}/&gt;", f"<{t}/>")
    return out


def check(s):
    bad = [f"'{k}' is missing" for k in ("title", "letter", "options") if not s.get(k)]
    for i, o in enumerate(s.get("options") or [], 1):
        who = o.get("name") or f"option {i}"
        bad += [f"{who}: '{k}' is missing" for k in ("name", "stops", "days") if not o.get(k)]
        for j, d in enumerate(o.get("days") or [], 1):
            if not d.get("title"):
                bad.append(f"{who}, day {j}: no title")
            if any(not isinstance(x, (list, tuple)) or len(x) != 2 for x in d.get("plan", [])):
                bad.append(f"{who}, day {j}: each plan line must be [\"When\", \"What\"]")
    if len(s.get("options") or []) > 3:
        bad.append("three options at most: more than that is hard for a client to choose between")
    if bad:
        raise UserError("The proposal needs fixing:\n- " + "\n- ".join(bad))


def option(o, multi, label):
    out = []
    stops = "".join(f'<li><span>{e(x.get("days"))}</span><strong>{e(x.get("place"))}</strong><span>{rich(x.get("detail"))}</span></li>' for x in o["stops"])
    if len(o["stops"]) > 1:  # one place needs no route
        out.append(f'<section><h2>{e(label) + " at a glance" if multi else "Your trip at a glance"}</h2><ol class="stops">{stops}</ol></section>')
    if o.get("stays"):
        cards = "".join(f'<article class="stay"><span class="small">{e(x.get("label"))}</span><h3>{e(x.get("name"))}</h3>'
                        f'<span class="small">{e(x.get("where"))}</span><p>{rich(x.get("description"))}</p>'
                        + (f'<span class="small">{e(x["room"])}</span>' if x.get("room") else "") + "</article>" for x in o["stays"])
        note = f'<div class="opt" style="margin-top:20px">{rich(o["stay_note"])}</div>' if o.get("stay_note") else ""
        out.append(f"<section><h2>Where you'll stay</h2><div class=\"stays\">{cards}</div>{note}</section>")
    days = ""
    for n, d in enumerate(o["days"], 1):
        plan = "".join(f'<li><span class="t">{e(t)}</span><span>{rich(x)}</span></li>' for t, x in d.get("plan", []))
        swap = f'<div class="opt">{rich(d["option"])}</div>' if d.get("option") else ""
        days += (f'<article class="day"><div class="dnum"><b>{e(d.get("num", n))}</b>{e(d.get("tag"))}</div><div class="dbody"><div><h3>{e(d["title"])}</h3>'
                 f'<span class="small">{e(d.get("base"))}</span></div><ul class="plan">{plan}</ul>{swap}</div></article>')
    out.append(f"<section><h2>Day by day</h2>{days}</section>")
    return "".join(out)


def build(p, spec_file, out_file):
    s = profile.read_json(spec_file)
    check(s)
    a, opts, m = p["agency"], s["options"], s.get("facts", {})
    multi = len(opts) > 1
    light, _ = theme.css_vars(p["brand"])
    with open(os.path.join(ROOT, "templates", "proposal.css"), encoding="utf-8") as f:
        css = f.read()
    label = lambda i, o: o.get("label") or f"Option {'ABC'[i]}"
    h = [f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         f'<meta name="robots" content="noindex,nofollow"><title>{e(s["title"])} · {e(a["name"])}</title>\n{theme.fonts_link(p["brand"])}\n'
         f'<style>:root{{color-scheme:light;{light}}}\n{css}</style></head><body><main class="page">',
         f'<div class="mast">{theme.logo_html(p)}<span class="chip">{e(s.get("chip", "Sample proposal"))}</span></div>']
    facts = "".join(f"<span>{e(k)}{' ' if k else ''}<b>{e(v)}</b></span>" for k, v in
                    (("", m.get("length")), ("Prepared for", m.get("client")), ("Travel dates", m.get("dates"))) if v)
    h.append(f'<header class="hero"><div class="eyebrow">{e(s.get("eyebrow"))}</div><h1>{rich(s.get("headline") or s["title"])}</h1><div class="facts">{facts}</div></header>')
    h.append('<section class="letter" aria-label="A note from your advisor">' + "".join(f"<p>{rich(x)}</p>" for x in s["letter"])
             + f'<p class="sig">{e(s.get("signoff") or p["me"]["signoff"] + " " + p["me"]["first_name"])}</p></section>')
    if multi:
        cards = "".join(f'<article class="opt-card"><span class="small">{e(label(i, o))}</span><h3>{e(o["name"])}</h3><dl>'
                        + "".join(f"<div><dt>{e(k)}</dt><dd>{rich(v)}</dd></div>" for k, v in o.get("summary", {}).items())
                        + f'</dl><button type="button" data-go="{i}">See {e(label(i, o))}</button></article>' for i, o in enumerate(opts))
        h.append(f'<section><h2>{e(s.get("compare_heading", "Ways to spend the trip"))}</h2><div class="compare">{cards}</div></section>')
        h.append('<div><div class="toggle" role="tablist" aria-label="Choose an itinerary">' + "".join(
            f'<button type="button" role="tab" id="t{i}" aria-controls="p{i}" aria-selected="{"false" if i else "true"}">{e(label(i, o))}: {e(o["name"])}</button>'
            for i, o in enumerate(opts)) + "</div></div>")
    for i, o in enumerate(opts):
        attrs = f' id="p{i}" role="tabpanel" aria-labelledby="t{i}"{" hidden" if i else ""}' if multi else ""
        h.append(f'<div class="panel"{attrs}>{option(o, multi, label(i, o))}</div>')
    if s.get("notes"):
        h.append('<section><h2>A few notes for you</h2><div class="notes">' + "".join(
            f"<div><h3>{e(k)}</h3><p>{rich(v)}</p></div>" for k, v in s["notes"].items()) + "</div></section>")
    know = list(s.get("good_to_know", []))
    if p["process"]["proposal_note"] and not any(p["process"]["proposal_note"] in str(v) for _, v in know):
        know.append(["Pricing", p["process"]["proposal_note"]])
    if know:
        h.append('<section class="fine"><h2>Good to know</h2>' + "".join(f"<p><strong>{e(k)}.</strong> {rich(v)}</p>" for k, v in know) + "</section>")
    web = a["website"] if str(a["website"]).startswith(("http://", "https://")) else ""
    mail = f'mailto:{p["me"]["email"]}'
    small = " · ".join(e(x) for x in (a["name"], a["tagline"], a["affiliation"], a["instagram"]) if x)
    h.append(f'<footer><div class="close">{rich(s.get("closing") or p["voice"]["closing_line"] or "We look forward to planning this with you.")}</div>'
             f'<a class="cta" href="{e(mail)}">Reply to {e(p["me"]["first_name"])}</a><div class="small">{small}'
             + (f'<br><a href="{e(web)}">{e(web.split("//")[1].strip("/"))}</a>' if web else "") + "</div></footer></main>")
    if multi:
        h.append("<script>(function(){var n=" + json.dumps(len(opts)) + ";function show(k,go){for(var i=0;i<n;i++){"
                 "document.getElementById('t'+i).setAttribute('aria-selected',i==k);document.getElementById('p'+i).hidden=i!=k}"
                 "if(go)document.getElementById('t'+k).scrollIntoView({behavior:'smooth',block:'start'})}"
                 "for(let i=0;i<n;i++)document.getElementById('t'+i).onclick=function(){show(i)};"
                 "document.querySelectorAll('[data-go]').forEach(function(b){b.onclick=function(){show(+b.dataset.go,true)}})})();</script>")
    h.append("</body></html>")
    os.makedirs(os.path.dirname(os.path.abspath(out_file)), exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        f.write("\n".join(h))
    return os.path.abspath(out_file)
