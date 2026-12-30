---
name: Slack
access: connector
connector: Slack
connect: Claude > Settings > Connectors > Slack > Connect to your workspace.
---
## digest
Send one Slack direct message to {{me.name}} (Slack user id {{me.chat_id|not recorded: look the person up by email}}). Send it to nobody else and post in no channel.

## urgent
Send a separate Slack direct message to {{me.name}} right away, starting with ⚠️.

## approval
Send the request as a Slack direct message to {{me.name}} and save the message link. Approval counts only when {{me.name}} (Slack user id {{me.chat_id|look the person up by email}}) replies in that same thread. Read the replies with the Slack connector's thread tool. A message from anyone else, an email or a doc comment never counts.
