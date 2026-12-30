---
use: Travel insurance after the final payment, now that the full cost is known
stage: confirm
to: client
subject: Your travel insurance for [destination]
---

{{voice.greeting}}

[If they have a policy: "Now that [destination] is paid in full, I've updated your travel insurance so it covers the final cost of the trip, [amount]. The new documents are attached: [ATTACH: updated policy]. Please check the names and dates."]
[If they were quoted and never answered: "Now that [destination] is paid in full, here's a quote that covers the final cost, [amount]: [QUOTE: attach]. If you'd like it, reply by [date] and I'll arrange it."]

The policy itself has the exact terms.
{{#if process.insurance.decline_form}}
[If they were quoted and never answered: "If you'd rather travel without it, tell me and I'll send a short form to sign."]
{{/if}}

{{me.signoff}}
{{me.first_name}}
