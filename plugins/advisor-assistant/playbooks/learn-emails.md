# Turn sent emails into templates

{{> _rules}}

Make {{agency.short_name}}'s email templates from emails that have really been sent, so nobody has to write or explain them. **Don't interview {{me.first_name}}.** Decide, write it down, and show the result at the end. This is reading only: no drafts, no sending, no labels.

---

## Whose emails
{{#if voice.learn_from == "templates"}}
{{#if voice.examples_from}}
Only these people's, because the owner wants one approved set for everybody:
{{#each example_people}}
- {{this.name}} ({{this.email}})
{{/each}}
Never read a colleague's emails for style if they aren't on that list. {{me.first_name}} is copied on many of them, so search {{me.first_name}}'s mailbox for each address in turn. {{do email.search}}
If someone on the list has emailed {{me.first_name}} their own set of templates, use it.
{{#else}}
The owner chose approved templates, and nobody's sent mail. Ask {{me.first_name}} for that document, and use it in place of the search below.
{{/if}}
{{#else}}
{{me.first_name}}'s own sent mail. {{do email.search}}
{{/if}}
Use the last 12 months. Go further back only to see whether someone had traveled before.

## Which emails, in this order
1. **First, these six,** because they come up most or take longest: `inquiry-reply`, `discovery-recap`, `insurance`, `concierge-intro`, `vip-note`, `payment-reminder`.
2. **Then every other kind they send,** while nobody's waiting. See "Every kind of email" below. The six are only the start: don't call this finished until the map is saved.

## For each one
1. Find up to six good examples, some to new clients and some to returning ones. **Returning** means {{agency.short_name}} had already run a trip for them. Look for an earlier trip{{#if sources}} in {{sources}} or{{/if}} in older email. Someone referred by a client is still new.
2. Whose version wins: a template someone on the list sent as their best, then the person who sends that email most, then the newest.
3. Write `{{home}}/emails/<id>.md`: no heading block, just `Subject: …` the way they write it, then the email. Everyone on the team uses the same file, so sign it `[my first name]` or `[my full name]`, and write `[booking link]` and `[agency number]` where those go: they're filled in for whoever is writing. Print the standard one first (`{{aa}} email <id>`), and keep anything important that the examples leave out, such as a date or a next step.
   - For clients, two versions in the one file, under `## When: new client` and `## When: returning client`. New: complete, and explains how things work. Returning: shorter and warmer, with nothing they've read before.{{#if voice.returning_clients}} {{voice.returning_clients}}{{/if}}
   - **A returning client still gets every amount, deadline, form and yes-or-no question,** in one short line each. The planning fee is the exception: say the amount once, in the email its form goes with, and leave it out of the first reply.
   - For hotels, suppliers and airlines, one version.
   - **Trips differ.** {{agency.short_name}}'s kinds are {{trip_types}}. Where the examples for one kind differ by a line, add that line: `[If hotel only: …]`. Where they differ by more, add a part to the same file, `## When: cruise`, with only what's different.
4. **Facts become `[brackets]`.** No client's name, place, date, price, phone or confirmation number may stay. The agency's own fees, programs and standard sentences can.
5. **Sentences about fees, insurance and cancellation stay word for word** (for a returning client, the fee can be just the amount). If the same sentence turns up in three or more emails, it's standard wording: copy it exactly, and list it in `voice.md` under "Always word for word". But only where it's true: a deadline counted from the deposit doesn't belong in an email sent after the final payment.
6. Fix spelling and grammar. Drop habits the agency doesn't want ("Great news", strings of exclamation marks), even if they're in the examples.
7. Fewer than two good examples of an email, counting new and returning together? Write no file. The standard version stays in use, and it's fine. Two or more, but all for one kind of client? Adapt them for the other.

Save each file as you finish it.

## Every kind of email
A trip has many moving parts, and the rare emails are often the hardest to write. So look at everything, not only at what's on the list.
{{#if voice.learn_from == "templates"}}{{#if !voice.examples_from}}
**The owner chose approved templates, so don't read anyone's sent mail.** Skip points 1 and 2, and do the rest from their document.
{{/if}}{{/if}}
1. **Read across the year.** Go through the 12 months of sent mail month by month, so nothing seasonal is missed. The subject and first lines are usually enough. Leave out personal email and email between colleagues.
2. **Read down whole trips.** For each kind of trip ({{trip_types}}), pick one with a lot of email and follow it from the first message to the last, with the client, the hotels and the suppliers. This is where the in-between emails are: a second version, an extra payment, a sold-out hotel, a change, a refund, a problem on the road.
3. **Sort what you find** by step of the trip, who it goes to and what it's for. `{{aa}} email` lists the standard kinds by step. Write each one that has two or more examples, as above.
4. **Something that isn't on the list is a new kind.** With two or more examples, save it as `{{home}}/emails/<short-name>.md`, starting with this block:
   ```
   ---
   use: Asking a group leader for the rooming list
   stage: confirm
   to: client
   ---
   ```
   The steps are {{step_keys}}. The same email for a different trip isn't a new kind: it's a version. An email they've sent only once goes on the map, without a template.
5. **Save the map** as `{{home}}/email-map.md`. One table, in the order a trip runs: the step, the email, who it's to, when it goes out ("30 days before arrival", "when they ask"), about how often in the year, which kinds of trip, how it changes for new and returning clients, and whose wording it has (theirs, standard, or none yet). No client details.
6. **Tell {{me.first_name}} in five lines or fewer:** how many kinds you found, which are new, which came up only once, and which standard ones they never seem to send. Then ask one thing: **"Is any email missing?"** Some things happen by phone or text, and you can't see those. If a new kind goes out at a set time before or after a trip, say that the morning check doesn't draft it by itself yet, and they can ask for it any time.

## Then `voice.md`
Update `{{home}}/voice.md`, one page: how they open and close, length, words they use and avoid, how they talk about money, how they give bad news, what changes for a returning client, and "Always word for word". No client details. Where the examples disagree, pick one and don't ask.

## Check before you show it
- Open every file you saved, and search it for clients' names, places, dates and numbers from the emails you read. Take them out. The agency's own fees and standard sentences stay.
- `{{aa}} email <id>` prints each one without an error, and `{{aa}} email` shows each new kind at the right step.
- Read the returning version of each client email again: are the amount, the deadline and the question still there?

## Show it once
Put the first three on one screen, new and returning side by side, and ask one thing: **"Would you send these?"** Below that, list the choices you made where people's emails differed, six lines at most, most important first: "I went with … because …". They can change any of them now or later. If they say nothing about a choice, it stands.
Say which emails still use the standard wording.
