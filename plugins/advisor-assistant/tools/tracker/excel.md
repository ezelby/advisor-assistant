---
name: Excel
access: app
connect: Keep the workbook in a folder that OneDrive syncs to this computer, so the whole team sees the same file.
watch: The assistant can't save while the workbook is open in desktop Excel. It waits and tells you. For a team, Google Sheets is the safer choice: when two computers save through OneDrive at the same moment, it can make a second "conflict" copy.
---
## create
1. Ask {{me.first_name}} which synced folder to keep it in (for a team, a shared OneDrive or SharePoint folder that syncs to each computer).
2. Run `{{aa}} tracker new "<folder>/{{agency.short_name}} Trip Tracker.xlsx"`.
3. Save its location: `{{aa}} tracker use "<full path>"`.

## read
Run `{{aa}} tracker read > <tracker.json>` (a file in the session's temporary folder).

## append
Write the new rows as a JSON list of `{"column name": "value"}` objects, then run `{{aa}} tracker append <Tab> <rows.json>`. It finds the empty row and refuses duplicate ids.

## update
Run `{{aa}} tracker set <Tab> "<row id>" "<column>=<value>" …`. It fills empty cells only. Add `--replace` when a step tells you to change a cell that's already filled, and never otherwise. If it says the workbook is open or was changed by someone else, wait a minute and try once more, then report it.

## link
`{{tracker.id|NOT SET UP YET}}`
