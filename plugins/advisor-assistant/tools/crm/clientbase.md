---
extends: _browser
name: ClientBase
url: 
watch: Use its CSV exports: ask for a fresh export when the client list or invoices are needed.
---
## list
Ask {{me.first_name}} for a ClientBase export (profiles and reservations as CSV) and read that file.

## inquiries
Search email for notices that someone filled in the website's form.

## payments
Search email for payment receipts in the last 3 days. If there's a recent ClientBase export, compare it with the tracker. Read the amount, date and payer name only.

## profile
Write the finished profile as text that {{me.first_name}} can paste into ClientBase. Don't type into ClientBase yourself.
