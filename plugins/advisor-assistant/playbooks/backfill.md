# Add your current trips to the tracker

{{> _rules}}

{{#if me.is_support}}
{{me.first_name}} supports trips that other people lead, so **don't add trips here.** Do this instead:
- Read the tracker, show {{me.first_name}} the current trips, and ask which ones they help with. Fill the empty "Support" cell on those with {{me.tracker_name}}. If it holds someone else's name, leave it and say so.
- Then do steps 3 to 7 for those trips only. Fill empty cells, and add a booking only if it isn't there.

{{/if}}
Fill the tracker with {{me.first_name}}'s current trips, including what has **already been done**, so the morning check misses nothing and repeats nothing. This is reading only: write to the tracker and nowhere else. No drafts.

{{> _tracker}}

---

1. **List the trips.** Include:
   - anyone traveling now or later, or back within 90 days
   - anyone still planning, with contact in the last 60 days
   - every other trip that ended this calendar year, as {{phases.closed}}, so the year's totals are right. These need only the client, destination, dates and advisor.
   - ideas for later, as {{phases.future}}
   Skip cancelled trips. **Go by the travel dates, not by a tick:** a card marked complete often means the planning is finished, while the client is still away or hasn't left yet.
   {{#if has.itinerary}}- From {{tools.itinerary.name}}: {{do itinerary.list}}
   {{/if}}{{#if has.crm}}- From {{tools.crm.name}}: {{do crm.list}}
   {{/if}}- From the list they've been using, if there is one (Asana, a spreadsheet). It says who leads each trip and which step it's on. Only read it, and trust email over it where they disagree: those lists fall behind. Read finished and completed cards too: many trackers hide them.
   - From email: inquiries in the last 60 days that never made it anywhere else. {{do email.search}}
   Merge duplicates (same client, overlapping dates). Show {{me.first_name}} how many there are for each step{{#if is_group}} and each person{{/if}}, and ask what's missing or shouldn't be there **before** you fill anything in. Put old or unclear ones (no dates, or nobody has written in 60 days) in a list of their own for {{me.first_name}} to go through later, and leave them out for now. That's the only question here: look up the rest.
2. **Fill Trips,** one row each. Phase is the furthest of these that's true:
   {{phases.inquiry}} (asked, no call yet) · {{phases.consult}} (call held, profile or fee in progress) · {{phases.curate}} (designing, nothing paid) · {{phases.confirm}} (deposit paid) · {{phases.connect}} (leaves within {{rules.PHASE_ADVANCE.days}} days) · {{phases.commence}} (traveling today) · {{phases.capture}} (home).
   - Advisor: {{me.tracker_name}}{{#if is_group}}, unless it's clearly a colleague's: then leave it for them{{/if}}.
{{#if is_group}}
   - Support: a colleague who shares the work on that trip, if there is one. Look at who's copied on the trip's emails. If you can't tell, leave it empty. If that colleague has no assistant yet, their part is prepared by the lead advisor's, as long as the settings say who has one (`process.assistant_users`).
{{/if}}
   - Destination timezone looks like `Europe/Rome`.
   - Client type: `Returning` if they've traveled with {{agency.short_name}} before. Trip type{{#if process.amounts != "owners"}}, and Trip total if an invoice states it{{/if}}. "Preferences" from the client's profile or traveler form: dietary needs, how they like to eat, spa, golf. No other health details, and no passport details.
   - Dates: both the day they leave and the day they're back. If the list has only one,{{#if has.itinerary}} look in {{tools.itinerary.name}}, then{{/if}} in the confirmations. Most of what the morning check does hangs on these two.
   - Waiting on: whose move it is, from the latest email.
   - Insurance: `Purchased` only with a policy or confirmation in email, `Declined` only in writing, `Quoted` if a quote was sent.
   - Entry requirements: the `entry_requirements` value from `{{aa}} entry "<destination>"`, exactly as printed.
   - Dates of payments and of emails already sent (entry info, final documents, welcome home, last contact) from sent mail.{{#if process.client_itinerary == "page"}} "Mobile itinerary slug" stays empty unless the page was made with this assistant.{{/if}}
3. **Fill Bookings,** one row per booking, from the confirmations. For each hotel, look in sent mail for a concierge introduction, a VIP note and a reconfirmation, and fill those dates.{{#if has.commission}} For "Commission logged", ask {{me.first_name}} which of these are already in {{tools.commission.name}}: {{do commission.check}}{{/if}}
4. **Look twice.** For anything the Settings tab says is due by now but is empty, search sent mail once more with the client's surname and the hotel's name. If it was done, fill the date. If not, leave it empty.
5. **Leave a cell empty when you aren't sure,** and list it.
6. **Practice run.** Run {{#if tools.tracker.id == "excel"}}`{{aa}} pulse`{{#else}}`{{aa}} pulse <tracker.json>`{{/if}} and write nothing. Show {{me.first_name}} what tomorrow's check would do, flags first, and ask what's already handled. Fix those rows, then run it again.
7. **Report:** trips by step, bookings added, trips with a date still missing, what you couldn't confirm, and the tracker link.
