# Advisor Assistant

The all-inclusive AI assistant for travel advisors: it takes on the busywork so you have more time for the human work.

For small travel agencies. It checks every trip each weekday morning, prepares the emails that are due as drafts, watches the inbox, and builds proposals and client trip pages, all in the agency's own voice, brand and tools. It never sends anything to a client.

**To start:** install the plugin, open the Code tab in the Claude desktop app, and say "set up my travel assistant".

**After a new version:** start a new conversation and say "finish the assistant update". Settings and trips are kept.

| Ask for | Skill |
|---|---|
| Set up, or join a colleague's setup | `setup` |
| The morning check | `morning-check` |
| Replies to clients and suppliers | `inbox` |
| Anything about one trip | `trip-desk` |
| A client profile from a call | `client-profile` |
| Hotels, restaurants, supplier requests, proposals | `plan-trip` |
| Visas and entry rules | `entry-check` |
| The client's trip page or final itinerary | `trip-page` |
| A check before the itinerary goes out | `itinerary-check` |
| Unpaid commission | `commissions` |
| Weekly blog and Instagram posts | `content` |
| Changing how it works | `settings` |

Settings live in `~/AdvisorAssistant` on each advisor's computer. Client information stays in the agency's own accounts and on that computer. Needs Python 3.9 or later (on a Mac, Apple's command line tools include it).
