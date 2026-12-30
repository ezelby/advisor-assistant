---
extends: _browser
name: TravelJoy
url: https://traveljoy.com/users/sign_in
---
## inquiries
1. Search email for notices from TravelJoy that a client submitted a form. These can be switched off in TravelJoy, so finding none doesn't mean there were none.
2. If {{me.first_name}} is signed in to TravelJoy in Chrome, open the dashboard. Every form that's submitted adds a new trip there, with a client card. Look for any added since the last run, and open the form to read the client's answers. Only read: don't assign, archive or answer anything there.
If {{me.first_name}} isn't signed in, say in your report that TravelJoy's dashboard wasn't checked for new inquiries.
