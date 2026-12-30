---
use: Travel insurance, shortly after the deposit
stage: confirm
to: client
subject: Travel insurance for [destination]
---

{{voice.greeting}}

{{#if process.insurance.window_days}}
Now that [destination] is booked, there's one thing with a date on it: travel insurance. Cover for existing medical conditions often depends on buying within {{process.insurance.window_days}} days of your first payment. For you, that means by [weekday and closing date].

It can also cover the things you can't plan for: illness, delays, lost bags, a sudden change at home. The policy itself has the exact terms.
{{#else}}
Now that [destination] is booked, please think about travel insurance. It can cover the things you can't plan for: illness, delays, lost bags, a sudden change at home. The policy itself has the exact terms.
{{/if}}
{{#if process.insurance.handled_by == "agency"}}

I've attached a quote{{#if process.insurance.provider}} from {{process.insurance.provider}}{{/if}}: [QUOTE: attach]. If you'd like it, tell me and I'll arrange it.
{{#else}}

{{#if process.insurance.provider}}You can get a quote from {{process.insurance.provider}} here: [link].{{#else}}For a quote, please contact [MISSING: who to contact].{{/if}} I'm not able to advise on which policy to choose, but they can.
{{/if}}

If you'd rather not have insurance, just reply "no thanks" so I can note it.

{{me.signoff}}
{{me.first_name}}
