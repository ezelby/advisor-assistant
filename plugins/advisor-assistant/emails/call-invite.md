---
use: Inviting a new client to a call, once they've answered your first questions
stage: inquiry
to: client
subject: Let's talk about [destination]
---

{{voice.greeting}}

Thank you for those answers. [One sentence that shows you read them: the thing that will shape the trip most.]

[If a colleague will lead the trip: "I'd like you to meet [name], who'll join us on the call and look after your trip. [One true sentence about why they're right for it.]"]

{{#if process.booking_link}}
Please choose a time that suits you here: {{process.booking_link}}
{{#else}}
Would any of these work? [Three call times, in their time zone if you know it, otherwise yours. Name the zone.]
{{/if}}

{{me.signoff}}
{{me.first_name}}
