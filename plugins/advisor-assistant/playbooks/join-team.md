# Set up a colleague's computer from a team pack

The agency owner made a **team pack** with the agency's settings, voice, brand and library. This computer needs that, plus the advisor's own sign-ins. Plain words, one step at a time, and never show code or file paths. Nothing here contacts a client.

1. Find the pack (a .zip from the owner). Run `{{aa}} team-join "<file>"`. If it says the file isn't a team pack, stop and ask them to check with the owner. If this computer was already set up for the same agency, this simply updates it: stop after this step and tell them it's up to date. (If they've also installed a new version, use `{{aa}} brief update`.)
2. Ask who they are, and run `{{aa}} me <id>`. If they aren't on the list, the owner has to add them and make a new pack.
3. Run `{{aa}} doctor` and go through what's missing, one tool at a time. They sign in with **their own** accounts. Never type a password or key for them.
   Then ask for two or three touches of their own (how they greet someone they know well, how they sign off, a booking page of their own if they have one) and save them in `{{home}}/my-voice.md`. Don't read their sent mail to learn their style unless `{{aa}} profile show voice.learn_from` says `sent-mail`. If it says `templates`, the owner wants everyone to start from the same approved wording.
4. The tracker is shared. If it's Google Sheets, check you can open it with their account; if not, they ask the owner to share it. If it's a tracker page, the owner gives them Contributor access in its Share menu, and you check it with db_list. If it's Excel, find the synced copy on this computer and run `{{aa}} tracker use "<full path>"`.
5. If clients get trip pages, they need their own publishing key from the owner: `{{aa}} how page_host setup` explains it.
6. Run `{{aa}} brief backfill` for **their** trips only. It explains what to do for someone who supports other people's trips.
7. Create the scheduled helpers from `{{aa}} schedules` on this computer, and run each once while they watch, so they can choose **Always allow**. Then read out each helper's name and its next run, from the list of scheduled tasks.
8. Tell them what's on, when the first morning check arrives, and that nothing goes to a client unless they send it. If they'll be sharing trips, the advisors can now put their name under "Support" in the tracker.
