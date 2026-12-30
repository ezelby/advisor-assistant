---
use: First reply to a new inquiry
stage: inquiry
to: client
subject: [Destination] in [month]{{#if process.first_reply == "times"}}: let's talk{{/if}}
---

{{voice.greeting}}

Thank you for writing about [destination]. [One sentence that shows you read their note: the occasion, who's going, or the thing they said they want.]

{{#if process.first_reply == "questions"}}
Before we talk, a few questions, so the call is about your trip and not the basics:

[Only what they haven't already said: dates and how flexible, who's traveling and children's ages, a comfortable budget, how they like to travel, a trip they loved.]

[How {{agency.short_name}} works, in two or three sentences: who'll look after them, and what happens after the call.]
{{#else}}
The best next step is a short call, so I can hear what a good trip looks like for you. Would any of these work?

[Three call times, in their time zone if you know it, otherwise yours. Name the zone.]

Before we talk, it would help to know: [only what they haven't already said: dates and how flexible, who's traveling and children's ages, a comfortable budget, a trip they loved].
{{/if}}
{{#if process.planning_fee}}

{{#if process.planning_fee_line}}{{process.planning_fee_line}}{{#else}}I charge a planning fee for the design work. I'll explain it on the call, before anything starts.{{/if}}
{{/if}}
{{#if process.first_reply == "questions"}}

Once I have your answers, we'll find a time to talk.
{{/if}}

{{me.signoff}}
{{me.first_name}}
