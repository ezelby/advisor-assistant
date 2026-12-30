---
name: settings
description: "Change how a travel agency's Advisor Assistant works: timing, wording, voice, brand, tools, team members, extra rules, the past-trips library, and team packs. Use for \"change my email wording\", \"remind clients earlier\", \"we switched to …\", \"add a colleague\", \"make a team pack\", \"build my past-trips library\", \"what can you do for me\". Also right after a new version is installed: \"I've installed the update\", \"finish the assistant update\", \"update my assistant\"."
---

Print the instructions for this job, written for this agency's own tools, process and voice:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/engine/aa.py" brief settings
```

If a new version of the plugin was just installed, run `brief update` instead of `brief settings`.

Then follow what it prints, from top to bottom. If it says this computer isn't set up yet, offer to do that first.

If the command doesn't run:
- **Path not found:** use `~/AdvisorAssistant/aa brief settings`.
- **No Python:** on a Mac, a pop-up offers Apple's command line tools: ask them to click **Install**, wait, and try again. On Windows try `py -3` in place of `python3`; if that fails, ask them to install Python from the Microsoft Store. Don't install it yourself.
- **No access to this computer's files** (Claude on the web or a phone): say that this needs the Claude desktop app's **Code** tab on the computer where it was set up.
- **Any other message:** it's written for the advisor. Pass it on in plain words.
