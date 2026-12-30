# Morning trip check

{{> _rules}}

Every morning you make sure no client moment slips. You find what's due on {{me.first_name}}'s trips, prepare the drafts, and send {{me.first_name}} one short summary.

{{> _tracker}}

{{> _voice}}

{{> _drafting}}

{{> _message}}

---

# Steps

## 1. Read the tracker
Skip any trip whose name starts with "[SAMPLE]" unless you were asked to test.

## 2. Record new payments
{{do crm.payments}}

For each payment, find the trip (check the amount against {{#if process.amounts == "owners"}}the invoice{{#else}}"Final payment amount"{{/if}}). Fill the empty "Deposit paid date" or "Final payment paid date" and log it.{{#if process.amounts != "owners"}} If the notice or invoice states what the whole trip costs, fill an empty "Trip total" too.{{/if}} If you can't tell which payment it is, or which trip, raise a flag instead.

## 3. Close the loop on earlier drafts
For each task with Status `Drafted`{{#if is_group}} and {{me.tracker_name}} under "Advisor"{{/if}}, check whether the email went out.

{{do email.sent_check}}

If it did, set the task to `Done` and fill the matching date with the day it was sent:

| Trigger | Fill in |
|---|---|
| INSURANCE_QUOTE | Trips: Insurance = `Quoted` |
| INSURANCE_UPDATE | Trips: Insurance updated |
| ENTRY_CHECK | Trips: Entry info sent |
| CONCIERGE_INTRO | Bookings: Concierge intro sent |
| VIP_NOTE | Bookings: VIP note sent |
| HOTEL_RECONFIRM, TRANSFER_RECONFIRM | Bookings: Reconfirmed |
| FINAL_ITINERARY | Trips: Final docs sent |
| ARRIVAL_CHECKIN | Trips: Arrival check-in sent |
| WELCOME_HOME | Trips: Welcome home sent |
| COMMISSION_DUE | Not `Done`: it isn't settled until the money arrives. Set Kind `Flag` and Status `To do`, and add "Chased <date>" to its Notes. Leave it out of the summary until 14 days after the last chase. |

For any email to a client, also set Trips "Last client touch" to the sent date (this one may replace an older date). If the email asked for something, set "Waiting on" to `Client` or `Supplier`. If the draft is still waiting, leave it.

**On Mondays,** also open the latest email on each trip {{me.first_name}} leads that's still being planned, and put "Waiting on" and "Last client touch" right. People send plenty of emails themselves.

## 4. See what's due
Read the tracker again, then run {{#if tools.tracker.id == "excel"}}`{{aa}} pulse`{{#else}}`{{aa}} pulse <tracker.json>`{{/if}}.

It returns:
- `new_tasks`: never the same one twice. `append_rows` has them ready for the Tasks tab.
- `unfinished`: drafts from an earlier day that were never made. Make them now.
- `settled`: old tasks whose reason is gone, such as a transfer that's now confirmed. Set their Status to `Done`.
- `open_flags`: still waiting for {{me.first_name}}. `Now` is today's version of the note.
- `waiting_on_send`: drafts made two or more days ago that haven't gone out.
- `coming_up` and `check_the_tracker`: for the summary.
{{#if is_group}}
- `not_started`: work that a colleague's assistant should have picked up days ago and hasn't. Don't do it for them. It goes in the summary.
{{/if}}

Don't second-guess its dates. If something looks wrong, say so in the summary.

**First** do every task in `unfinished` with Trigger `ITINERARY_UPDATE`, using the section at the end.

## 5. Prepare each new or unfinished task
Kind `Flag`: no draft. Put what {{me.first_name}} needs to decide in Notes.
Kind `Draft`: make the draft, set Status `Drafted`, and put the link in "Draft link".

| Trigger | Template | How |
|---|---|---|
| INSURANCE_QUOTE | `insurance` | If the task says URGENT, add the closing date to the subject. {{#if process.insurance.handled_by == "agency"}}{{me.first_name}} gets the quote{{#if process.insurance.provider}} from {{process.insurance.provider}}{{/if}}: leave `[QUOTE: attach]`.{{/if}} |
| INSURANCE_UPDATE | `insurance-update` | Use the paragraph that fits the trip's Insurance cell. {{me.first_name}} gets the new documents or quote: leave the `[ATTACH: …]` or `[QUOTE: …]` note. |
| INSURANCE_FORM | `insurance-form` | {{me.first_name}} attaches the form. When it comes back signed, the inbox helper fills "Insurance form signed". |
| FLIGHT_QUESTIONS | `flight-questions` | Leave out whatever they've already told you. Once they answer, the next draft is `flight-request`, to the flight desk. |
| FINAL_PAYMENT_REMINDER | `payment-reminder` | Date from the task, amount from {{#if process.amounts == "owners"}}the latest invoice: write `[MISSING: amount]` if you can't find one{{#else}}the task too{{/if}}. Last four digits of a card only, never more. |
| PAYMENT_RECEIVED | `deposit-thanks` or `final-payment-thanks` | The task key ends in Deposit or Final. If sent mail shows a thank-you already went out, mark the task `Done` with no draft. |
| ENTRY_CHECK | `entry-requirements` | Run `{{aa}} entry "<Destination>" [--via "<connection cities abroad>"] [--minors]`. Open the official site for everything under `verify_first`, and record it with `{{aa}} entry-verified "<rule>"`. Build the email from `blocks` and `passport`. Fill the trip's empty "Entry requirements" with `entry_requirements`. If that's `None`, make no draft and mark the task `Done`. If it contains `Unknown`, change Kind to `Flag` and put your findings and official links in Notes. |
| CONCIERGE_INTRO | `concierge-intro` | Preferences and requests from the trip's "Preferences", the client's profile and their emails only.{{#if process.concierge_asks}} Ask only about what suits these clients.{{/if}} Nothing on file about food? Say so in the summary, so {{me.first_name}} can ask before it goes. |
| HOTEL_FOLLOW_UP | `hotel-follow-up` | First look for an answer from the hotel, in that conversation and from its address. If there is one, add "Reply received <date>" to the booking's Notes and mark the task `Done` with no draft. If not, reply in the same conversation, so they see what was asked. |
| VIP_NOTE | `vip-note` | Amenities exactly as on the confirmation or the booking program. Booked direct with none listed? Cut the program sentence and ask only for the booking to be confirmed. If the trip has a local supplier (DMC), use the bracketed line about them. Dietary needs come from "Preferences" or the client's own words. |
| HOTEL_RECONFIRM | `hotel-reconfirm-request`, then `hotel-reconfirm` | Look for a reply from the hotel since the VIP note. If it has confirmed, draft the client email. If not, draft the request to the hotel and write "Waiting on hotel" in Notes. Never put both in one conversation. |
| CLIENT_DETAILS_REQUEST | `details-request` | Ask only for what the task lists. |
| TRANSFER_RECONFIRM | `transfer-reconfirm` | Address from the confirmation email. A missing flight number goes in the summary too. |
| ITINERARY_QA | (none) | Run `{{aa}} brief itinerary-check --short` and follow it for this trip. |
| FINAL_ITINERARY | `final-itinerary` | Run `{{aa}} brief trip-page --short` and follow it for this trip. |
| ARRIVAL_CHECKIN | `arrival-checkin` | Mention the first hotel by name. Say in the summary when it's a good hour to send it at the destination ("Destination timezone"). |
| WELCOME_HOME | `welcome-home` | One specific thing from their trip, from the bookings or their emails. |
| REBOOK_NUDGE | `next-trip` | One idea that fits what they've done and said.{{#if has_library}} `{{aa}} library trips "<place>"` shows how {{agency.short_name}} plans it.{{/if}} |
| STALE_TRIP | `checking-in` | A flag. Offer the draft in the summary; don't make it unasked. |
| COMMISSION_DUE | `commission-chase` | A flag. Offer the draft in the summary. |
| COMMISSION_LOG | (none) | A flag. The Notes hold what to type. In the summary, one line for each trip, not each booking: "Enter 3 bookings in {{tools.commission.name}}: Raman. Say *enter them* and I'll fill in the form with you." |
| CONNECT_READINESS, UNCONFIRMED_BOOKING, FINAL_PAYMENT_OVERDUE, FINAL_DOCS_LATE, PHASE_ADVANCE | (none) | Flags. For an unconfirmed booking, search email: if a confirmation has arrived, say when. For an overdue payment, check payment records first. |

## 6. Write it down
Add the task rows, with your links, Status and Notes. Add an Activity row for each thing you did.

## 7. Send {{me.first_name}} the summary
One message a busy person can read in a minute: one line for each item, about 15 words, with the details left in the tracker's Notes. In this order:
1. "Good morning. X drafts ready, Y things need you." (X counts today's drafts, Y the ⚠️ lines.)
2. ⚠️ What needs {{me.first_name}}: new flags, then `open_flags`, oldest first.
{{#if me.is_intake}}   If you noticed a new inquiry with no reply yet, add one line: who, where, and "say *check my inbox* and I'll draft the reply".
{{/if}}3. ✉️ Drafts ready, each with its link. A draft with a `[MISSING]` in it says what's missing. Then `waiting_on_send`.
4. 📅 `coming_up`.
5. `check_the_tracker`, if there's anything in it, and any connection or sign-in that didn't work.
{{#if is_group}}
6. `not_started`, one line for each colleague: "[Name]'s assistant hasn't started N things on [trips], the oldest due [date]. If you see this again tomorrow, check that it's running."
{{#if me.is_owner and process.owner_overview}}
7. **The rest of the team.** Run {{#if tools.tracker.id == "excel"}}`{{aa}} overview`{{#else}}`{{aa}} overview <tracker.json>`{{/if}}. Leave out {{me.first_name}}'s own trips, which are covered above. One line for each trip under `stuck`, at most eight, in the order given: the trip, who leads it, whose move it is, and the main reason. Then "The other N trips are moving." This is for {{me.first_name}} to read, so nobody has to copy them on emails. Never draft, chase or change anything on a colleague's trip because of it.
{{/if}}
{{#if me.is_owner and !process.owner_overview}}
7. One line for the team: how many flags are still `To do` for each other person, and the oldest one's age. Counts only.
{{/if}}
{{/if}}
End with the tracker link: {{do tracker.link}}

If there's nothing at all, send "All quiet: nothing due today" on Mondays only, and nothing on other days.

Don't keep retrying something that failed. When you're done, run `{{aa}} finished daily-pulse`.

---

{{> _itinerary-change}}
