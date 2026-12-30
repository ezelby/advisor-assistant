# Past-trips library

{{> _rules}}

Build {{agency.short_name}}'s own library of what it has booked before: which hotels, tours, restaurants and routes, and how often. It makes proposals sound like {{agency.short_name}} instead of a search engine. It holds **no client information at all**.

1. **Agree on the scope** with {{me.first_name}}: how many years back, and which trips to leave out (celebrities, private or sensitive trips).
2. **Read past itineraries,** newest first, in batches of about 10. This can take hours, so do it in a conversation of its own: {{me.first_name}} can keep working in another. After each batch, add the trips you've finished to `{{home}}/library-progress.txt` (the tool's own trip numbers or links, no names), and skip those if you're asked to carry on later. {{#if has.itinerary}}{{do itinerary.list}} Then for each: {{do itinerary.read}}{{#else}}Ask where they're kept (a folder of PDFs, past emails).{{/if}}
3. **Write one CSV row per item** with these columns: `trip,day,country,city,category,name,details,nights`
   - `trip`: any label that isn't a name, such as `trip-014`. It's replaced with a number.
   - `day`: day of the trip (1, 2, 3 …), never a date.
   - `category`: Hotel, Dining, Tour, Spa, Golf, Cruise, Transfer, Rail, Flight or Other. `nights` for hotels.
   - `details`: the room type or what the tour covers. Leave out names, dates, prices, phone numbers, emails and confirmation numbers.
4. **Import it.** `{{aa}} library add <file.csv> --client-names "<surnames from this batch, comma-separated>"`. It refuses any row that looks personal and says why. Fix the row; never work around it. Then delete the CSV.
5. **Check it.** `{{aa}} library summary`, and `{{aa}} library trips "<a place they know well>"`. Ask {{me.first_name}} whether the routes look right.
{{#if is_group}}
6. The library is part of the team pack. When it has grown, the owner makes a new pack (`{{aa}} brief settings`).
{{/if}}
