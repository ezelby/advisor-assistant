---
use: The final itinerary, about two weeks before departure
stage: connect
to: client
subject: Your [destination] itinerary
---

{{voice.greeting}}

[Destination] is nearly here, and everything is ready.

{{#if process.client_itinerary == "page"}}
Your itinerary lives here:
[LINK]
Passcode: [passcode]

Open it on your phone, then add it to your home screen: on iPhone tap Share and "Add to Home Screen", on Android tap the menu and "Install app". It works without a signal once you've opened it, and it updates by itself if anything changes.
{{/if}}
{{#if process.client_itinerary == "tool"}}
Your itinerary is here: [LINK]
{{/if}}
{{#if process.client_itinerary == "document"}}
Your itinerary is attached: [ATTACH: final itinerary]
{{/if}}

Before you go:
[Two to four things that matter for this trip: check-in, entry documents, first pickup]

While you're away, reach me at {{me.phone|[your mobile number]}}.{{#if agency.after_hours_line}} For urgent help outside my hours, call {{agency.after_hours_line}}.{{/if}}

{{voice.closing_line|Have a wonderful trip.}}

{{me.signoff}}
{{me.first_name}}
