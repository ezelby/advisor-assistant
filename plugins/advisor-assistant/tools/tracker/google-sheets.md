---
name: Google Sheets
access: connector
connector: Google Sheets
connect: Claude > Settings > Connectors > Google Sheets and Google Drive > Connect, signed in with your work address.
---
## create
1. Run `{{aa}} tracker new "<temporary folder>/{{agency.short_name}} Trip Tracker.xlsx"`.
2. Upload that file with the Google Drive connector's create-file tool (content type `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`) so Drive turns it into a Google Sheet.
3. Open it once with the Sheets connector to check that all the tabs are there.
4. Save its id: `{{aa}} tracker use <file id>`.
{{#if is_group}}
5. Ask {{me.first_name}} to share the sheet with the team in Google Drive (edit access). Don't change sharing yourself.
{{/if}}

## read
With the Google Sheets connector, call get_values on spreadsheet `{{tracker.id|NOT SET UP YET}}` for these ranges: {{tracker.ranges}}. Save the results as one JSON file, `{"Trips": [[…]], "Bookings": [[…]], "Tasks": [[…]], "Settings": [[…]]}` with the header row first, in the session's temporary folder. That file is `<tracker.json>` below.

## append
Find the first empty row in column A, write the row there with update_values, then read it back. If another advisor's row landed there first, use the next empty row (up to three tries).

## update
Read the row again right before writing (get_values for that row), then write only the named cells with update_values.

## link
`https://docs.google.com/spreadsheets/d/{{tracker.id|NOT SET UP YET}}/edit`
