---
use: Hotel request: asking the concierge about restaurants, spa and golf, or introducing your client
stage: confirm
to: hotel concierge
subject: [Client surname], arriving [date]: hello and a few requests
---

Dear concierge team,

I'm {{me.name}}{{#if me.title}}, {{me.title}}{{/if}} at {{agency.name}}. My clients [names] are staying with you from [date] to [date], confirmation [number].

They're traveling for [occasion] and enjoy [two or three real preferences]. [Dietary needs or allergies, if there are any.]
{{#if process.concierge_asks}}

What would you recommend for them? I'm thinking about {{process.concierge_asks}}. [Leave out anything that isn't for these clients.] For each, please send two or three options with the times you could hold, the price and the cancellation terms. [What suits them: dates and times, party size, the kind of place, a comfortable budget.]

[Anything they've already asked for: "They'd also like …"]
{{#else}}

Could you please help with:
[Requests: restaurant bookings with date, time and party size, tickets, other arrangements]
{{/if}}

Please {{#if process.concierge_asks}}reply{{#else}}send confirmations{{/if}} to me at {{me.email}}{{#if process.concierge_asks}}, and I'll check with them before anything is booked{{#else}}, and I'll add them to their itinerary{{/if}}. Thank you for looking after them.

{{me.signoff}}
{{me.first_name}}
