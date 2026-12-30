---
name: Netlify
access: app
connect: The agency makes one Netlify account (free to start). Setup walks the owner through it, with nothing to install.
watch: Netlify's free plan covers about 20 live publishes a month (previews are free). If it runs out, every client's trip page goes offline until the next month, so an agency that publishes more than about 15 a month should be on the Personal plan ($9 a month).
---
## setup
1. **Account.** The agency owner signs up at netlify.com with the agency's email. They do this themselves.
2. **Access key.** In Netlify: click the avatar > **User settings** > **Applications** > **Personal access tokens** > **New access token**. Description: `Travel assistant`. Choose the longest expiry, click **Generate token**, then **Copy**. They must not paste it into this chat.
3. Straight away run `{{aa}} publish save-token`. It takes the key from the clipboard, checks it, stores it privately on this computer and clears the clipboard. Never print, read or type the key.
4. **Owner only:** run `{{aa}} publish create-site <short-name>-trips`. If the name is taken, try `<short-name>-journeys`. The site id is saved in the agency profile, so teammates publish to the same site.
5. In Netlify: the site > **Project configuration** > **General** > turn off the "Powered by Netlify" badge.
6. **How many trips a month?** Tell the owner, in one sentence, that the free plan covers about 20 live publishes a month and that running out takes every client's page offline. If they upgrade, run `{{aa}} profile set tools.page_host.plan=personal`.
{{#if is_group}}
7. **Teammates.** The owner makes a separate access key for each teammate (step 2, with the teammate's name as the description, so it can be cancelled if they leave) and passes it to them through a password manager, never by email or chat. The teammate copies it and does step 3 on their own computer. A key can change anything in the agency's Netlify account, so use an account that holds only the assistant's pages.
{{/if}}
