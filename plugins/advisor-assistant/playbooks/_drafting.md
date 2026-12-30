## Writing a draft
1. Print the template: `{{aa}} email <template id>`. It's in {{agency.short_name}}'s own wording if they have one. `{{aa}} email` lists them all by step of the trip, with any extra kinds of email {{agency.short_name}} sends: if one of those fits better, use it. If nothing fits, write it from `voice.md` and the closest email they've really sent. Keep the structure and replace every `[bracket]` with a fact from the tracker, the client's email conversation{{#if sources}}, the confirmations, or {{sources}}{{#else}} or the confirmations{{/if}}. Cut lines that don't apply, and any sentence that then points at nothing. If the wording comes in several versions ("When: returning client", "When: cruise"), start from the one for this client, then apply what's different for this kind of trip.
2. Check that it wasn't already done. Look in sent mail and drafts for anything to the same person about the same booking or subject in the last 45 days, whatever its subject line. {{#if is_group}}On a shared trip, that includes anything the other person sent with {{me.first_name}} in Cc. {{/if}}If one already did the main job (the hotel knows who's coming and why it matters, the client has the date), don't write another, unless {{me.first_name}} asked for this one in the chat: mark the task `Done`, fill the date it was sent, and note which email it was. If something important was left out, draft only that, as a reply to it. Its date is filled in once it's really sent.
3. **Who it goes to.** Take the address from an earlier email with them. A hotel or supplier you've never written to: use the address on its own website, and say in your report that it came from there. Can't find one? Leave "To" empty. Never guess an address.
4. Make the draft. **A new email:**

{{do email.draft}}

**An answer in an existing conversation:**

{{do email.reply}}

5. Read it back once as the client. Names spelled as they spell them, dates with the weekday right, nothing left in brackets except real `[MISSING: …]`, `[ATTACH: …]` or `[LINK: …]` notes.

6. **When {{me.first_name}} corrects a draft,** fix it, then ask once: "Just this email, or every time?" If it's every time, save it so nobody has to say it twice. A habit of {{me.first_name}}'s own goes in `{{home}}/my-voice.md`. {{#if is_group}}{{#if me.is_owner}}Wording for the whole team goes in `{{home}}/emails/<template id>.md` or `{{home}}/voice.md`, and colleagues get it with the next team pack.{{#else}}Wording for the whole team is the owner's to change: write {{me.first_name}} a one-line suggestion to pass on.{{/if}}{{#else}}Wording goes in `{{home}}/emails/<template id>.md`, and anything about tone in `{{home}}/voice.md`.{{/if}}

Linking to a draft: {{do email.link}}
