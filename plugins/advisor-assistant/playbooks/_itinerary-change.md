## When a confirmed change affects a client who already has their itinerary
Do this only when all three are true: the **supplier confirmed** the change (a client asking for one isn't enough); the trip's "Final docs sent" is filled; and the trip hasn't ended.

**Now or later?** If the client is traveling or leaves within 3 days, do it now. Otherwise add a Tasks row for tomorrow's morning check: Key `ITINERARY_UPDATE|<Trip ID>|<YYYYMMDD>|<words>`, Trigger `ITINERARY_UPDATE`, Kind `Draft`, Status `To do`, Due today, Notes with old → new and a link to the confirmation.

**Doing it:**
{{#if process.client_itinerary == "page"}}
1. Open `{{home}}/trips/<Trip ID>.json`. If it isn't on this computer, rebuild it from the tracker, the confirmations{{#if has.itinerary}} and {{tools.itinerary.name}}{{/if}} (see `{{home}}/app/reference/trip_page_spec.md`) and save it there.
2. Change the item and set `"changed": true` on it. Add one line to `changes` with today's date, written for the client: "Your boat pickup is now 10:30 (was 9:30)." Update `updated`. For a cancellation, remove the item and say so in `changes`.
3. Rebuild with the **same** link and passcode from the trip's row: `{{aa}} trip build <file> --slug <slug> --passcode <passcode>`.
4. `{{aa}} publish stage <slug>` gives a private preview. Never publish it yourself.
5. Draft the client note with the `itinerary-update` template. If the build or preview failed, leave out the sentence about the trip page.
6. Tell {{me.first_name}} right away if the client is traveling or leaves within 3 days: what changed, the preview link, the passcode, the draft, and "say *publish the <surname> itinerary* to make it live, then send the note".
{{#else}}
{{#if process.client_itinerary == "tool"}}
1. Make sure the change is in {{tools.itinerary.name}}. {{do itinerary.record}}
2. Draft the client note with the `itinerary-update` template.
3. Tell {{me.first_name}} right away if the client is traveling or leaves within 3 days: what changed, where you updated it, and the draft.
{{#else}}
1. Draft the client note with the `itinerary-update` template, and note that the itinerary document needs the same change.
2. Tell {{me.first_name}} right away if the client is traveling or leaves within 3 days.
{{/if}}
{{/if}}
Then update the tracker: the ITINERARY_UPDATE task (or a new one) to Status `Drafted` with the draft link, and an Activity row.
