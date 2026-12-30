---
use: A couple of days after they return
stage: capture
to: client
subject: Welcome home
---

{{voice.greeting}}

Welcome home! I hope [one specific thing from their trip] was as good as it sounded.

I'd love to hear two things: what you'd do again tomorrow, and anything that wasn't right.
{{#if agency.review_request}}

And if you have two minutes, it would mean a lot if you'd leave {{agency.review_request}}.
{{/if}}

{{me.signoff}}
{{me.first_name}}
