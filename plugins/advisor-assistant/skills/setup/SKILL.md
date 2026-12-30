---
name: setup
description: "Set up the travel agency assistant for a new agency or a colleague, or continue an unfinished setup. Use for \"set up my travel assistant\", \"continue setting up\", \"join my team's assistant\", \"set up my travel assistant from this starter file\", \"update my assistant from this team pack\", or when any other Advisor Assistant skill says this computer isn't set up yet."
---

**First, is this computer ready?** Setting up on a Mac without these can lose an hour, so look before anything else, without explaining the commands:
- **A folder is open.** If none is, ask them to choose one for this, such as a new folder in Documents, and start there.
- **Apple's command line tools:** `xcode-select -p`. If that gives an error they aren't installed, and the next command would open Apple's installer. Check the space first.
- **Free space:** `df -h ~`. They need about 10 GB free: the tools take about 2 GB, and a Mac that's nearly full stops partway. Too little? Say how much is missing, suggest emptying the Trash and Downloads (they do it, not you), and wait.
- Then tell them a window from Apple is about to open, that they click **Install** and agree to Apple's terms themselves, and that it takes 10 to 40 minutes. They can carry on with their day: when it says it's finished, they say "continue setting up".

If everything's there, say nothing about it and go on. Print the instructions for this job, written for this agency's own tools, process and voice:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/engine/aa.py" brief setup
```

Then follow what it prints, from top to bottom. If they have a team pack (a .zip from the agency owner), run `brief join-team` instead of `brief setup`.

If the command doesn't run:
- **Path not found:** use `~/AdvisorAssistant/aa brief setup`.
- **No Python:** on a Mac, a pop-up offers Apple's command line tools: ask them to click **Install**, wait, and try again. On Windows try `py -3` in place of `python3`; if that fails, ask them to install Python from the Microsoft Store. Don't install it yourself.
- **No access to this computer's files** (Claude on the web or a phone): say that this needs the Claude desktop app's **Code** tab on the computer where it was set up.
- **Any other message:** it's written for the advisor. Pass it on in plain words.
