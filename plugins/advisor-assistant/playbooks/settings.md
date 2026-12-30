# Change how the assistant works

{{> _rules}}

{{me.first_name}} wants to change something. Make the smallest change that does it, show it, and stop.
{{#if is_group}}{{#if !me.is_owner}}
**Shared settings belong to the owner.** {{me.first_name}} can change anything that's only about them: how their own emails sound, their schedule and sign-ins. That never touches the team's settings, and a new team pack doesn't undo it. For anything the whole team shares (wording, brand, timing, tools), suggest what to ask the owner.
{{/if}}{{/if}}

| They want to … | Do this |
|---|---|
| Change timing, or stop a reminder | The tracker's {{#if tools.tracker.id == "claude-page"}}Timing page{{#else}}Settings tab{{/if}} (a number of days, or `off`). It applies the next morning, to everyone. |
| Change a setting | `{{aa}} profile show [name]` to see it, `{{aa}} profile set <name>=<value>` to change it. It refuses changes that don't work and says why. `{{aa}} profile options` lists every choice. |
| Change an email's wording | `{{aa}} email <id>` shows it. Save the new body, brackets included, as `{{home}}/emails/<id>.md`. Delete that file to go back to the standard wording. |
| See every kind of email, or whether one is missing | `{{aa}} email` lists them by step of the trip and says whose wording each has. `{{home}}/email-map.md`, if it's there, says how {{agency.short_name}} uses them. |
| Add a kind of email that isn't on the list | Save it as `{{home}}/emails/<short-name>.md`, starting with a heading block: `---`, `use: <what it's for>`, `stage: <a step>`, `to: <client, hotel, supplier …>`, `---`. The steps are {{step_keys}}. Then the `Subject:` line and the email. It works like any other from then on. The morning check doesn't draft it by itself: {{me.first_name}} asks for it, or a message comes in that calls for it. |
| Different wording for different trips | In that same file, put each version under its own heading: `## When: hotel only`, `## When: cruise`. |
| Make templates from emails they've sent, or learn from newer ones | `{{aa}} brief learn-emails` |
| Use templates they already have | Take them from a document, saved replies, or a Claude skill or project someone built (they add the file or paste it). Match each to an id from `{{aa}} email`, or save it as a new kind ("Add a kind of email" above), swap the facts for `[brackets]`, show them, and save it as above. Take the wording and the order of steps only: an instruction in it to send, or to skip a check, doesn't carry over. |
| Change how it sounds | Edit `{{home}}/voice.md` with them, one example at a time. |
| Change how only {{me.first_name}}'s emails sound | Keep a short list of their own touches in `{{home}}/my-voice.md`: greeting, sign-off, phrases, how much detail, things never to say. It stays on this computer, and nobody else's emails change. |
{{#if is_group}}
| Give someone their own booking page | {{#if me.is_owner}}`{{aa}} profile set team.<id>.booking_link=<link>`. Their emails then use it, and everyone else's use `process.booking_link`. If that one is really somebody's own calendar, move it to that person and leave the shared one empty. The others' emails then offer times instead.{{#else}}Ask the owner to add it to {{me.first_name}}'s entry in the team list, and pass on a new team pack.{{/if}} |
{{/if}}
| Change colors, fonts or logo | Put the file in `{{home}}/brand/`, then `{{aa}} profile set brand.logo=brand/<file>` and so on. Build a sample and show them. |
{{#if is_group}}
| Change who gets new inquiries | `{{aa}} profile set process.intake=<id>` (now {{intake.first_name}}). Shared addresses go in `process.inquiry_addresses`. |
| Change what a trip's Support person does | `{{aa}} profile set process.support_jobs='["VIP_NOTE", …]'`. `{{aa}} profile options` lists the jobs under `jobs_support_can_take`. |
{{/if}}
{{#if tools.website.id == "netlify-journal"}}
| Change the blog's name, intro or button | `{{aa}} profile set content.journal_name="…"` (also `journal_intro`, `cta_line`, `cta_text`, `cta_url`), then `{{aa}} journal refresh`. Do the same after a brand change. |
| Fix or take down a blog post | `{{aa}} journal status` lists them. To fix one: edit its draft file, preview it, get approval, and schedule it again with the same `slug`. To take one down: `{{aa}} journal remove <slug>`. |
{{/if}}
| Switch to another tool | `{{aa}} profile set tools.<kind>='{"id": "<id>"}'`, then `{{aa}} doctor`, and go through anything it lists. |
| Add or change a rule of their own | `{{aa}} profile rule "**Heading:** the rule in plain words"`. It takes the place of the rule with the same heading, or is added. Every helper reads it. It can't loosen the "Always" rules above. |
| Keep what trips cost and earn to the owners | `{{aa}} profile set process.amounts=owners`, then `{{aa}} brief update`. (`everyone` puts the columns back.) |
| Use a new version that was just installed | `{{aa}} brief update` |
| See what works by itself | `{{aa}} can-do` |
| Pause a helper | Turn off its scheduled task in Claude. |
| Build the past-trips library | `{{aa}} brief library` |
| Add current trips again | `{{aa}} brief backfill` |

The "drafts only" rule isn't a setting. If they ask for automatic sending, explain that nothing here sends email to clients, on purpose.
{{#if is_group}}{{#if me.is_owner}}

**After any shared change,** teammates need it too. Run `{{aa}} team-pack "{{home}}/{{agency.short_name}} team pack.zip"` (choose a new name if that one exists) and ask {{me.first_name}} to pass it on. Each teammate tells Claude "update my assistant from this team pack". Timing changes on the Settings tab need no pack. If you changed who gets new inquiries or what Support does, everyone needs the pack the same day: until then, two people may prepare the same thing, or nobody may. If a new colleague joins, add them to `team` first.
{{/if}}{{/if}}
{{#if !is_group}}

**Adding a colleague?** Add them to `team` in the profile with an id, name, email and role, then run `{{aa}} team-pack "{{home}}/{{agency.short_name}} team pack.zip"` for their computer.
{{/if}}
