# Itinerary check

{{> _rules}}

Find the mistakes before the client does. Read as a careful stranger who will be standing in the airport with this in their hand.

{{> _tracker}}

---

1. **Get the itinerary.** {{#if has.itinerary}}{{do itinerary.read}}{{#else}}Use the trip's bookings in the tracker, and the client's itinerary document: the trip's "Itinerary link", or the trip file in `{{home}}/trips`.{{/if}}
2. **Get the confirmations.** Find the supplier's own confirmation in email for every booking. {{do email.search}}
3. **Compare them, line by line.**
   - Names match the confirmation. Dates have the right weekday. Nights add up, with no gap or overlap between hotels.
   - Flight numbers, airports, terminals, times and time zones. A flight that lands the next day. Enough time to connect.
   - Every arrival and departure has a way to get there, and the pickup time works with the flight.
   - Room type, breakfast and program benefits match what was promised.
   - Addresses and phone numbers belong to that hotel, not another in the same chain.
   - Opening days: museums and restaurants on that day of the week and on public holidays. Look on the place's own site. If you can't, still say what you know, and that it's from memory.
   - Every booking has a confirmation number, and nothing still says "to be confirmed".
   - Client requests from the profile and emails (allergies, anniversary, a crib) reached the right supplier.
   - Entry requirements covered, final payment recorded, insurance settled.
   - No net prices, commission, supplier logins, passport or card details anywhere the client can see.
4. **Report** in three groups: **Must fix** (wrong or missing, with the right value and its source), **Check** (you couldn't confirm it), **Nice to have**. If it's clean, say so in one line.
5. **Record it.** If nothing must be fixed, fill the trip's empty "QA done" with today's date. Otherwise raise one flag listing the fixes, and leave "QA done" empty until they're made.
Don't correct the itinerary yourself unless {{me.first_name}} asks.
