# Advisor Assistant

The AI assistant for small travel agencies. Add it once and new versions come from here.

## Add it, with automatic updates

In the Claude desktop app, open the **Code** tab, start a new session and paste this:

> Add the plugin marketplace https://github.com/ezelby/advisor-assistant.git to my user settings, turn on autoUpdate for it, and install the advisor-assistant plugin from it. Don't change anything else.

Say yes when Claude asks to make the change. Then start a new session and say "set up my travel assistant".

New versions install themselves within about 10 minutes of the first message in a new session. Sessions you start after that use the new version.

<details>
<summary>The same thing by hand</summary>

1. In a terminal, run `claude plugin marketplace add https://github.com/ezelby/advisor-assistant.git`
2. Then run `claude plugin install advisor-assistant@advisor-assistant`
3. In `~/.claude/settings.json`, under `extraKnownMarketplaces` and then `advisor-assistant`, add `"autoUpdate": true` next to `source`.

</details>

## If you installed it another way before

Delete that copy first, so you don't have two. Your settings and trips stay on your computer.
