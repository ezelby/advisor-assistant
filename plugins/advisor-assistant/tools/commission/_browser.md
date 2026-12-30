---
name: Browser commission system
access: browser
connect: Sign in to it in Chrome and leave the tab open.
watch: Works only while your computer is awake and you're signed in to it in Chrome. It fills in the form for you to check, and you save it.
---
## log
**In a scheduled run, or with nobody at the computer:** don't open {{tool.name}}. Put what has to be typed in the task's Notes (client, supplier, type of booking, dates, confirmation number, where it was booked, commission if it's stated) and leave the task `To do`.

**When {{me.first_name}} asks you to enter bookings:**
1. In their signed-in Chrome, open {{tool.name}} ({{tool.url}}). If a sign-in page appears, stop and ask {{me.first_name}} to sign in. Never type a password.
2. Search for the confirmation number, then the client's surname. Already there? Don't add it again.
3. Open the form for a new booking and fill in only what the confirmation says. Leave anything you don't know empty and list it. The first time, go through the form with {{me.first_name}} field by field, and save what you agree on (which field takes what) in `{{home}}/commission-form.md`. Read that file first every time after.
4. **Stop before saving.** Show {{me.first_name}} what's filled in. They press Save, or tell you in this chat to.
5. Once it's saved, fill the booking's "Commission logged" with today's date and set its task to `Done`.
Never mark anything as paid, never create or send an invoice, and never change or delete an entry that's already there.

## check
If {{me.first_name}} is signed in to {{tool.name}} ({{tool.url}}) in Chrome, look up the bookings in question by confirmation number and read whether the commission has arrived, when and how much. Only read. If nobody's signed in, say that {{tool.name}} wasn't checked.
