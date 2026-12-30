---
name: Gmail
access: connector
connector: Gmail
connect: Claude > Settings > Connectors > Gmail > Connect, signed in with your work address.
---
## search
Use the Gmail connector's thread search with Gmail operators (`from:`, `to:`, `subject:`, `newer_than:3d`, `in:sent`), then open the whole thread before judging it.

## draft
Create a Gmail draft from {{me.email}} with the connector's create-draft tool. Set To, Cc and Subject. Never call a send, reply or forward tool: those go out immediately.

## reply
Create a draft inside the existing thread (pass the thread or message id to the create-draft tool) so the conversation stays together. Never use a reply or forward tool: those go out immediately.

## sent_check
Search `in:sent to:<address> newer_than:14d` and match the subject. Sent mail is the only proof that an email went out; a missing draft may just have been deleted.

## link
`https://mail.google.com/mail/u/?authuser={{me.email}}#drafts` opens Drafts. If the connector returns a thread or message id, link `https://mail.google.com/mail/u/?authuser={{me.email}}#all/<id>`.
