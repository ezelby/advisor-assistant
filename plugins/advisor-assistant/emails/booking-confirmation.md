---
use: Telling a client something is booked
stage: confirm
to: client
subject: Booked: [what]
---

{{voice.greeting}}

[What] is confirmed for [dates].

- Confirmation number: [number]
- [Room, seats or service details]
- Cancellation: [terms, with the last free-cancellation date]

[What happens next, in one sentence.]

{{me.signoff}}
{{me.first_name}}
