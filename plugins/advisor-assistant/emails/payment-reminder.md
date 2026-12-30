---
use: Final payment is coming up
stage: confirm
to: client
subject: Final payment for [destination], due [date]
---

{{voice.greeting}}

A quick heads-up: the final payment for [destination] is due on [date].

- Amount: [amount]
- How it's paid: [card on file ending in the last four digits, or the payment link]

You don't need to do anything if that's right. If you'd like to use another card or have a question, reply before [date].

{{me.signoff}}
{{me.first_name}}
