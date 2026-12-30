---
use: Something confirmed has changed
stage: any
to: client
subject: Itinerary update: [what changed]
---

{{voice.greeting}}

A quick update: [the change in one or two sentences, with the new time or place and any confirmation number].
{{#if process.client_itinerary == "page"}}

Your trip page shows it too. Open it as usual and look under "What's new".
{{/if}}

{{me.signoff}}
{{me.first_name}}
