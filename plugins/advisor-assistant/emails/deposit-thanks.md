---
use: A deposit has arrived
stage: confirm
to: client
subject: Deposit received for [destination]
---

{{voice.greeting}}

Your deposit of [amount] arrived on [date]. Thank you. That means [destination] is officially happening.

What's next: I'll confirm your bookings and send each one as it comes in. Your final payment of [amount] is due on [date], and I'll remind you a week or so before.
{{#if process.insurance.handled_by != "none"}}

I'll also write separately about travel insurance. It's worth reading soon, because some cover depends on buying it shortly after your first payment.
{{/if}}

{{me.signoff}}
{{me.first_name}}
