---
use: Asking a hotel or supplier for unpaid commission
stage: capture
to: supplier accounts or commissions department
subject: Commission outstanding: [guest surname], [dates], confirmation [number]
---

Hello,

I don't have a record of commission for this completed stay:

- Guest: [surname]
- Dates: [check-in] to [check-out]
- Confirmation: [number]
- Commission expected: [amount, or percentage of the room rate]
- Agency: {{agency.name}}{{#if agency.affiliation}}, {{agency.affiliation}}{{/if}}{{#if agency.agency_number}}, {{agency.agency_number}}{{#else}} [IATA or CLIA number]{{/if}}

Could you tell me whether it's been paid, and if so the date and method? If not, please let me know when to expect it.

Thank you,
{{me.name}}
