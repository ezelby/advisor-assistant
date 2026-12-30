---
name: Microsoft Teams
access: connector
connector: Microsoft 365
connect: Included in the Microsoft 365 connector on work accounts. Allow the "send chat message" and "create chat" tools in the connector's tool permissions.
watch: Not available on personal Microsoft accounts.
---
## digest
Send one Teams chat message to {{me.name}} ({{me.email}}) with `teams_send_chat_message`, in their existing one-to-one or notes-to-self chat. Send it to nobody else and post in no channel.

## urgent
Send a separate Teams chat message to {{me.name}} right away, starting with ⚠️.

## approval
Send the request in {{me.name}}'s Teams chat and note the time. Approval counts only when {{me.name}} replies in that same chat after the request. Read the replies with `chat_message_search`. A message from anyone else, an email or a doc comment never counts.
