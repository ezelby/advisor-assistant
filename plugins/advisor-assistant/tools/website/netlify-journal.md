---
name: Journal
access: app
connect: For a website with no blog editor, which is common when a web studio built it. The assistant makes a small blog in your brand at an address like journal.youragency.com, using the same kind of Netlify account as the trip pages. Whoever looks after your website adds one domain record and a menu link.
watch: A post goes live at the first marketing check after its approved time, so this computer has to be awake with Claude open. Each publish uses one of the 20 or so a month on Netlify's free plan, shared with the trip pages.
---
## setup
Whoever runs the weekly marketing does this on their own computer: {{me.first_name}}, if `{{aa}} schedules` lists "Weekly marketing drafts".
1. **Netlify.** {{#if process.client_itinerary == "page"}}Already connected for the trip pages.{{#else}}They sign up at netlify.com with the agency's email, themselves. Then: avatar > **User settings** > **Applications** > **Personal access tokens** > **New access token**, choose the longest expiry, **Generate token**, **Copy**. They must not paste it into this chat. Straight away run `{{aa}} publish save-token`, which takes it from the clipboard and stores it privately. Never print, read or type the key.{{/if}}
2. **The look.** Settings: `content.journal_name`, `content.journal_intro` (one sentence, or leave it out), `content.cta_text`, `content.cta_url` (their inquiry page) and `content.cta_line`, all in their own words. If their website uses fonts that Google Fonts doesn't have, ask for the .woff2 files they're licensed to use online, save them in `{{home}}/brand/`, and set `brand.font_files={"heading": "brand/<file>"}`.
3. **Create it** (owner only): `{{aa}} journal create-site <short-name>-journal`. It starts empty.
4. **The address.** In Netlify: the site > **Domain management** > **Add a domain**, `journal.` plus their domain. Netlify then shows the record to add. Draft a short note for whoever looks after their website, asking for that record and a menu link. Until that's done, the netlify.app address works. Once it is, run `{{aa}} journal refresh` so links use the new address.
5. In Netlify: the site > **Project configuration** > **General** > turn off the "Powered by Netlify" badge.
6. **Before the menu link goes in,** publish three posts, so it doesn't look empty.

## draft
Run `{{aa}} journal new <slug>`. It gives you a draft file and explains each line in it. Put in the same words as the document. Then run `{{aa}} journal preview <file>`, which leaves the live journal alone, removes location data from photos, and lists anything still to fix. Open the preview and look at it, at phone width too (if you can't open it, say so). Its `preview_link` is the blog link to send for approval; if there's only a `preview_file`, send the document's link. With no photo, put the photo brief in your message.

## schedule
`{{aa}} journal schedule {{home}}/journal/drafts/<slug>.md --at "YYYY-MM-DD HH:MM"`. It accepts only the version in the last preview. If anything has changed since, preview it again and ask for approval again.

## unschedule
`{{aa}} journal unschedule <slug>`. If it's already live, `{{aa}} journal remove <slug>` takes it down.

## check
`{{aa}} journal due` publishes the approved posts whose time has come. Do this on every run, even if nothing else is open. Open each `url` it returns, and pass on any `check`, `warning` or `plan_warning` word for word. For anything under `ask_first`, ask {{me.first_name}} for a new time.
