---
name: content
description: "Write a travel agency's weekly blog post and Instagram post (branded slides, caption, stories) and ask the advisor to approve them; schedule approved pieces. Use for \"this week's marketing\", \"write a blog post about …\", \"make an Instagram carousel\", or \"approve this week's blog\"."
---

Print the instructions for this job, written for this agency's own tools, process and voice:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/engine/aa.py" brief content
```

Then follow what it prints, from top to bottom. If the advisor is approving, changing or pulling a piece that's already drafted, run `brief content-schedule` instead. If it says this computer isn't set up yet, offer to do that first.

If the command doesn't run:
- **Path not found:** use `~/AdvisorAssistant/aa brief content`.
- **No Python:** on a Mac, a pop-up offers Apple's command line tools: ask them to click **Install**, wait, and try again. On Windows try `py -3` in place of `python3`; if that fails, ask them to install Python from the Microsoft Store. Don't install it yourself.
- **No access to this computer's files** (Claude on the web or a phone): say that this needs the Claude desktop app's **Code** tab on the computer where it was set up.
- **Any other message:** it's written for the advisor. Pass it on in plain words.
