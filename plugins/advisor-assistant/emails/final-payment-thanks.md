---
use: The final payment has arrived
stage: confirm
to: client
subject: All paid: [destination]
---

{{voice.greeting}}

Your final payment of [amount] arrived on [date], so everything is paid. Thank you.

You'll get your final itinerary about two weeks before you leave. [Only if the task notes list things still open: "Before then, I just need …"]

{{me.signoff}}
{{me.first_name}}
