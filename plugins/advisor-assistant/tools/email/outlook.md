---
name: Outlook
access: connector
connector: Microsoft 365
connect: Claude > Settings > Connectors > Microsoft 365 > Connect. A work account needs a one-time approval from whoever administers your Microsoft 365. Then open the connector's tool permissions and allow the "create draft" and "create reply draft" tools.
watch: Files can't be attached to Outlook drafts through the connector, so drafts say what to attach.
---
## search
Use the Microsoft 365 connector's `outlook_email_search` (sender, recipient, subject, date range, folder), then `read_resource` to open the whole conversation before judging it.

## draft
Create an Outlook draft from {{me.email}} with `outlook_create_draft`. Set To, Cc and Subject. The connector can't attach files: where an attachment belongs, put a line at the top, `[ATTACH: <file> — delete this line]`, and list it in the digest. Never call a send or forward tool, including "send draft".

## reply
Use `outlook_create_reply_draft` on the latest message in the conversation. Never call a send or forward tool.

## sent_check
Search the Sent Items folder with `outlook_email_search` for the recipient and subject over the last 14 days. Sent mail is the only proof that an email went out; a missing draft may just have been deleted.

## link
Use the web link the connector returns for the draft. If it returns none, say "in Outlook > Drafts" and give the subject.
