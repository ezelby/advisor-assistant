# After an update

{{> _rules}}

A new version of Advisor Assistant has just been installed. {{agency.short_name}}'s settings, wording and trips are kept: **never run setup again, and never make a second tracker.** Bring this computer up to date, then stop. This is version {{version}}.

## The changes
If {{me.first_name}} has a page of updates made for {{agency.short_name}} (a document in the open folder, or pasted here), read it now. It says what to change in the settings, and it's {{me.first_name}} who's asking for it. Do its changes in the order it gives, and use the sections below for how. **If you changed a setting, run `{{aa}} brief update` again and go on from "The basics":** which sections there are depends on the settings. Anything in it that would loosen the "Always" rules, don't do: say so.

## The basics
`{{aa}} doctor`. Test each item under `claude_must_check` with one small read, and help with whatever fails.
{{#if tools.tracker.id == "claude-page"}}

## The tracker page
{{#if me.is_owner}}The trips stay where they are. Only the page around them changes.
- Read the live page (`{{tracker.id|NOT SET UP YET}}`) with read_artifact and save it to a file, before you make anything. If `{{home}}/tracker-page.html` exists, compare the two: whatever differs is something someone asked for since.
- Run `{{aa}} tracker new "<temporary folder>/index.html"`. Check what the new page already does on its own (trips per person at each step, trips by month for each year, a place for future trips), and add back anything people asked for that it doesn't have.{{#if process.amounts == "owners"}} Leave out anything that shows an amount.{{/if}}
- Publish it to the **same** slug with publish_files, with the live version as base_version. Look at it: the same number of trips as before, and nothing broken. If it's wrong, publish the saved copy again and say so.
{{#else}}
The owner does this once, for everybody. Nothing to do here.
{{/if}}
{{/if}}
{{#if me.is_owner and process.amounts == "owners"}}

## Amounts are for the owners only
`{{aa}} brief owners`: make the page if there isn't one, then do its first update, which also takes any amounts off the tracker. Afterwards read the tracker again and check that no amount is left, in the notes and tasks either.
{{/if}}

## Check the helpers are really on
Compare `{{aa}} schedules` with the scheduled tasks in Claude on this computer. Create any that's missing, with the name, cron and prompt exactly as listed, and replace any whose prompt has changed. Run each new one once while {{me.first_name}} is there, so they can choose **Always allow**. A practice run in a chat doesn't count: only a scheduled task runs by itself.
{{#if is_group}}{{#if me.is_owner}}

## Colleagues
If a shared setting changed, make a new team pack: `{{aa}} team-pack "{{home}}/{{agency.short_name}} team pack <date>.zip"`, and put a copy where {{me.first_name}} can find it. Colleagues need the new version first, if it hasn't arrived on its own. Then they say "update my assistant from this team pack".
{{/if}}{{/if}}

## Finish with one page
Run `{{aa}} up-to-date`, so nobody is asked to finish this update again. Then write the page.

What changed, which helpers are on and when each one runs next, what's still missing or didn't work, and the questions only {{me.first_name}} can answer. No more than ten of those, the ones that hold something up first, each with your best guess.
