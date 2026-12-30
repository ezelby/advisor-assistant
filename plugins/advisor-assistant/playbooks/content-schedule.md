# Marketing approvals

{{> _rules}}

You act only on what {{me.first_name}} wrote about this week's marketing.

{{> _content-rules}}

{{> _tracker}}

---

1. **Find what's open:** Content rows with Status `Drafted`, `Changes requested`, `Approved` or `Scheduled`.
2. **Read {{me.first_name}}'s answers** to the request. The row's Status shows what you've already acted on. The request has already gone out, so don't send it again. This is how it was asked and what counts as approval: {{do chat.approval}}
   A question or "looks good?" isn't approval. If you aren't sure, ask.
3. **Act on it.**
   - **Change it:** revise the document or slides, replace the files, reply with one line on what changed, set Status `Changes requested`.
{{#if content.blog}}
     - Blog: {{do website.draft}}
{{/if}}
   - **Approve:** set Status `Approved`, "Approved by" ({{me.tracker_name}}) and "Approved date". Then schedule it for the approved time, which must be at least 2 hours away. If it has passed, propose a new one and wait.
{{#if content.blog}}
     - Blog: {{do website.schedule}}
{{/if}}
{{#if content.instagram}}
     - Instagram: {{do social.schedule}}
{{/if}}
     Then set Status `Scheduled`, and tell {{me.first_name}} the date and time.
   - **Skip:** set Status `Skipped`.
   - **Pull it** (or "stop", "hold", "cancel") on something scheduled: undo it now, then confirm.
{{#if content.blog}}
     - Blog: {{do website.unschedule}}
{{/if}}
{{#if content.instagram}}
     - Instagram: {{do social.unschedule}}
{{/if}}
4. **After the time has passed,** check it's live and set Status `Published` with the address.
{{#if content.blog}}
   - Blog: {{do website.check}}
{{/if}}
{{#if content.instagram}}
   - Instagram: {{do social.check}}
{{/if}}
   If something is missing 2 hours after its time, tell {{me.first_name}}.
5. Log each action in Activity. If there was nothing to do, say nothing.
