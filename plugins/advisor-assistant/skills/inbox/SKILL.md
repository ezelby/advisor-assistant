---
name: inbox
description: "Go through a travel advisor's new client and supplier emails: draft replies, log new inquiries, record booking confirmations and changes, and flag decisions. Use for \"check my inbox\", \"draft replies to my clients\", \"log these confirmations\", or the scheduled inbox run."
---

Print the instructions for this job, written for this agency's own tools, process and voice:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/engine/aa.py" brief inbox
```

Then follow what it prints, from top to bottom. If it says this computer isn't set up yet, offer to do that first.

If the command doesn't run:
- **Path not found:** use `~/AdvisorAssistant/aa brief inbox`.
- **No Python:** on a Mac, a pop-up offers Apple's command line tools: ask them to click **Install**, wait, and try again. On Windows try `py -3` in place of `python3`; if that fails, ask them to install Python from the Microsoft Store. Don't install it yourself.
- **No access to this computer's files** (Claude on the web or a phone): say that this needs the Claude desktop app's **Code** tab on the computer where it was set up.
- **Any other message:** it's written for the advisor. Pass it on in plain words.
