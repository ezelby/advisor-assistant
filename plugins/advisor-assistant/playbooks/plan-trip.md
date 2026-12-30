# Plan a trip: hotels, restaurants, supplier requests and proposals

{{> _rules}}

{{me.first_name}} is designing a trip. Do the part they asked for.

{{> _voice}}

---

# Start here
Read the client's profile, the trip in the tracker, and their emails. {{do files.find}}
If something you need is missing (dates, budget, number of travelers), ask {{me.first_name}} once, with all your questions together.
{{#if has_library}}

**Use what {{agency.short_name}} really books.** Before any web search:
- `{{aa}} library trips "<place>"` shows the routes and nights from past trips.
- `{{aa}} library places "<place>" --category Hotel` (or Dining, Tour, Spa …) shows what's been booked, and how often.
Prefer these, and say "we've sent clients here N times" to {{me.first_name}} (never to the client).
{{#else}}
There's no past-trips library yet. Offer to build one (`{{aa}} brief library`): proposals get much closer to how {{agency.short_name}} plans.
{{/if}}

# Hotels
1. Shortlist 3 to 5 that fit this client, not the most famous ones. **What the client gets comes first,** then the rate, then what {{agency.short_name}} earns. A partner program is a reason to look somewhere first, never a reason to leave out a better hotel. If one that isn't in any program fits best, include it and say so.
2. For each: name, area, why it fits them, the room to ask for, a rough nightly rate for their dates, the booking program{{#if process.programs}} ({{process.programs}}){{/if}} and its benefits, and one honest drawback.
3. {{#if process.hotel_sources}}Look in these, in this order: {{process.hotel_sources}} (in {{me.first_name}}'s signed-in Chrome where it needs a login), then check{{#else}}Check{{/if}} rates, opening dates and program membership on the hotel's or the program's own site, today. Say where each fact came from and when you checked. A rate you couldn't check is "[rate to confirm]".
4. **Compare the rate they'd book with the hotel's public one** for the same nights and the same room, taxes included. If a client could find it cheaper on the hotel's site, put that first in your report: they will look. If the benefits make up for it, say by how much.
5. If they'd usually book this place through a local supplier, say which one, and who {{agency.short_name}} used there last time (the library, or confirmations in email).
6. End with your pick and the reason. Commission goes in your report to {{me.first_name}} only: never in anything a client could read.

{{#if process.flight_desk.name}}
# Flights
{{process.flight_desk.name}} books the flights. Draft `flight-questions` to the client if you don't know how they want to fly, then `flight-request` to {{process.flight_desk.name}}.

{{/if}}
# Restaurants
Match them to the client's food preferences and the evening's plan. For each: name, area, style, price level, days closed, how far ahead to book and how, and whether it's a 10-minute walk or a drive from the hotel. Check it's open on their dates.

# Asking a supplier for a proposal
Use the `supplier-request` template: `{{aa}} email supplier-request`. Leave out client surnames and contact details until {{me.first_name}} chooses the supplier. If you're writing to more than one, make a separate draft for each.

{{do email.draft}}

Log it in the tracker's Activity tab.

When proposals come back, compare them side by side: route, what's included, what isn't, total price in {{agency.currency}}, commission, payment and cancellation terms. Point out anything one includes and another doesn't.

# A client proposal
{{#if process.day_plans_by == "advisor"}}
**{{me.first_name}} writes the day-by-day plan. You don't**, even if asked for a quick first version. Offer hotels, restaurants, guides, travel times and opening days for them to choose from.
1. Ask for {{me.first_name}}'s plan: notes, a document or a list of days. Without one, stop after the options. With one, keep their days, order and places exactly. Put any problem or idea in your report, not on the page.
{{/if}}
{{#if process.day_plans_by == "past-trips"}}
**{{me.first_name}} designs the trip. You may put together a sample for them to rework, from {{agency.short_name}}'s own past trips and nothing else.**
{{#if has_library}}
1. Find the past trips that come closest (`{{aa}} library trips "<place>"`), and the hotels, guides and restaurants used most there (`{{aa}} library places "<place>"`). Build the sample from those. **Every hotel, restaurant, guide and route has to be in the library.** Where it has nothing, leave `[GAP: evening in Siena]`. Never fill a gap from the web or from what you know: offer ideas for it in your report instead. Say there which past trip each day came from, and keep "Sample" in the title until {{me.first_name}} says the plan is theirs.
{{#else}}
1. There's no library yet, so there's nothing to build a sample from. Ask for {{me.first_name}}'s own plan, or stop after the options and offer to build the library. With a plan, keep their days, order and places exactly.
{{/if}}
{{/if}}
{{#if process.day_plans_by == "assistant"}}
1. Decide the shape: one itinerary, or two or three real alternatives (different routes or paces, not the same trip twice). Give each day one anchor and some air.
{{/if}}
{{#if process.proposals_in == "itinerary"}}
2. {{agency.short_name}} presents proposals in {{tools.itinerary.name}}. Write the plan as a document, one heading for each day, in the style of the entries already in {{tools.itinerary.name}}. Real places only. Anything you haven't confirmed is a suggestion, not a booking. No prices unless {{me.first_name}} gives them. Check travel times on a map and opening days against their dates. For entry rules, run `{{aa}} entry "<destination>"` and use one or two sentences.
3. Save it to the shared files. {{do files.save}}
4. Offer to type it into {{tools.itinerary.name}} once {{me.first_name}} has read it: as a new trip that isn't shared with anyone. Never share it from there.
5. Draft the email with the `proposal` template (`{{aa}} email proposal`), with `[LINK: from {{tools.itinerary.name}}]` where the link goes.
{{#else}}
2. Write it as JSON. Read `{{home}}/app/reference/proposal_spec.md` first.
   - The letter shows you listened: use what they said on the call.
   - Real places only. Anything you haven't confirmed is available goes in as a suggestion, not a booking.
   - No prices unless {{me.first_name}} gives them.
   - Check travel times between stops on a map, and opening days against their dates.
   - For entry rules, run `{{aa}} entry "<destination>"` and use one or two sentences.
3. Save it as `{{home}}/proposals/<surname>-<place>.json`, then build the page: `{{aa}} proposal <file.json> {{home}}/proposals/<surname>-<place>.html`. For a PDF to attach: `{{aa}} pdf <page.html> <file.pdf>`.
4. Open it and look at it, on a phone-sized window too. Fix anything cramped or wrong.
5. Save it to the shared files. {{do files.save}}
6. Draft the email with the `proposal` template (`{{aa}} email proposal`).
{{/if}}

# Report
Links to what you made, what still needs {{me.first_name}} (every `[bracket]`), what you checked and where, and anything you weren't sure about.
