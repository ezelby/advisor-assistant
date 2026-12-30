---
use: Asking your flight desk for options
stage: confirm
to: {{process.flight_desk.email|the flight desk}}
subject: Flight request: [client surname], [from] to [to], [dates]
---

Hello{{#if process.flight_desk.name}} {{process.flight_desk.name}}{{/if}},

Could you please send options for these travelers?

- Travelers: [number of adults, and children's ages]
- Out: [from] to [to], [date], arriving by [time]
- Back: [from] to [to], [date], leaving after [time]
- Cabin and budget: [cabin, amount per person]
- Preferences: [airlines, connections, times, seats]

Please send [two or three] options with the fare, the change and cancellation rules, and how long you can hold them. I'll confirm with the client before you ticket anything, and send full names then.

{{me.signoff}}
{{me.first_name}}
{{agency.name}}
