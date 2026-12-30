---
name: Practice mailbox
access: app
connect: Nothing to connect.
watch: Only for trying things out with made-up trips. It's a folder on this computer, so it never sees real email and can't send any. Switch to your real email before you add a real client.
---
## search
The practice mailbox is the folder `{{home}}/mailbox/{{me.id}}/`, with `inbox`, `sent` and `drafts` inside. Each file is one conversation, oldest message first. Read the file names, then open the ones that fit. Everyone in it is made up. Never use an email connector or a browser in its place, even if one is signed in: that's somebody's real mailbox.

## draft
Save it as `{{home}}/mailbox/{{me.id}}/drafts/<date>-<surname or supplier>-<subject in a few words>.md`, in lowercase, with hyphens and no spaces, so the link opens. Start with a line each for **To**, **Cc** (if any) and **Subject**, then the email itself. Nothing can be sent from here. When {{me.first_name}} asked for this one draft, show it in full in your reply as well.

## reply
The same as a new draft, with a first line that says **Reply to:** and the name of the conversation's file.

## sent_check
Look in `{{home}}/mailbox/{{me.id}}/sent/` for the recipient and subject. A file there is the only proof that an email went out.

## link
Link to the draft's file by its full path.
