# Trip file (JSON) for a client's trip page

All text is plain text. Leave a field out when you don't have it: never invent a time, phone number or confirmation number.

| Field | Needed | Notes |
|---|---|---|
| `trip_id` | yes | Stable id, e.g. `raman-sicily-2027`. Never change it after the first send: the client's saved notes depend on it. |
| `title`, `subtitle` | title | "Sicily, slowly" / "Celebrating 15 years" |
| `travelers` | no | List of names as the client likes to see them |
| `start`, `end` | yes | `YYYY-MM-DD`, first and last day of the trip |
| `timezone` | yes | The destination's zone, e.g. `Europe/Rome`. It decides what "today" is. |
| `home_timezone` | no | Used for the outbound flight's calendar entry |
| `updated` | no | Date of this version |
| `changes` | no | `[{"date": "YYYY-MM-DD", "text": "Your boat pickup is now 10:30 (was 9:30)."}]`. Shown as "What's new" for 14 days. |
| `advisor` | yes, in practice | `{"name", "title", "email", "phone"}` |
| `welcome`, `signoff` | no | Short letter shown before the trip: a list of paragraphs, and the sign-off |
| `days` | yes | One per calendar day: `{"date", "title", "base", "items": []}` |
| `days[].items[]` | | `{"type", "time", "end_time", "title", "provider", "details", "confirmation", "address", "map_query", "phone", "url", "changed", "flight"}` |
| item `type` | | `flight`, `transfer`, `car`, `rail`, `hotel`, `tour`, `dining`, `cruise` or `note` |
| item `time` | | `9:15am`, `09:15`, or a word such as `Evening`. Only clock times go into the client's calendar. |
| item `flight` | | `{"number", "from", "to", "depart", "arrive", "terminal", "seats", "record_locator"}` |
| item `url` | | "Check in" on flights, "Website" on everything else |
| `stays` | no | `{"name", "city", "check_in", "check_out", "check_in_time", "check_out_time", "room", "confirmation", "address", "phone", "booked_via", "perks": [], "note"}` |
| `contacts` | no | `{"group", "name", "role", "phone", "whatsapp", "email", "note"}`, shown by group |
| `documents` | no | `{"title", "url", "note"}`: entry rules, insurance, airline check-in |
| `good_to_know` | no | `[["Title", "Text"], …]` |
| `closing` | no | Replaces the agency's usual closing line |

A complete example is in `trip_page_example.json`. It's made up: copy its shape and none of its facts. A page that still has the word EXAMPLE in it can't be built for a client.
