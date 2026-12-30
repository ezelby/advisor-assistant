# This week's marketing

{{> _rules}}

{{#if !content.on}}
Weekly marketing is switched off in {{agency.short_name}}'s settings, so do this only because {{me.first_name}} asked.
{{/if}}
Prepare {{#if content.blog}}one blog post{{/if}}{{#if content.blog and content.instagram}} and {{/if}}{{#if content.instagram}}one Instagram post{{/if}} for the week, and ask {{me.first_name}} to approve.{{#if content.audience}} The readers are {{content.audience}}.{{/if}}

{{> _content-rules}}

{{> _voice}}

{{> _tracker}}

---

# Steps

1. **Is it already done?** If this week has rows on the Content tab with a Status other than `Idea`, stop.
2. **Choose the topic.** Read the last 8 weeks of the Content tab so nothing repeats.{{#if content.notes_doc}}
   **The team's own stories come first.** They paste voice memos into "{{content.notes_doc}}". {{do files.find}} Take the newest one that no Content row mentions. Keep that person's facts, opinions and best phrases, tidy up the rest, and put their name on it as the author. If a memo gives details that identify a client, leave those out. Write "From <name>'s memo, <date>" in the row's Notes. If there's no unused memo, say so in the approval message, so somebody records one.
   Otherwise:{{/if}} Think about what people should be planning now: 6 to 10 months ahead for peak-season trips, 2 to 4 for quieter seasons. Good sources: a question clients asked this month (made anonymous), a trip marked `#content`,{{#if has_library}} what the agency books most (`{{aa}} library summary`),{{/if}}{{#if content.themes}} and the agency's themes: {{content.themes}}{{#else}} and what the agency is best at{{/if}}.
{{#if content.blog}}
3. **Write the blog post.** 600 to 1,000 words. From a voice memo, stop when the story does, even at 250: never pad it. Open with a moment, not a definition. Three to five headed sections, each with one concrete detail, either from the team or checked at its source. A short "How we'd plan it" outline. A soft invitation to talk at the end. Two links to pages on {{agency.website|the agency's site}}. Start the document with a table: SEO title (60 characters at most), description (155 at most), web address, category, tags, cover photo and credit, proposed date, and "Check before posting".
   Save it. {{do files.save}}
   {{do website.draft}}
{{/if}}
{{#if content.instagram}}
4. **Write the Instagram post.** Usually the same topic from another angle. A cover with 10 words at most, then 3 to 7 slides with one idea each, and a last slide with one thing to do. Every other week, make it a list worth saving. Caption: 80 to 180 words, the hook first, ending with a question or a word to comment. Three to six specific hashtags. Two to four story frames.
   Write the slides as JSON (`{"format": "post", "slides": [{"type": "cover", "kicker": "", "title": "", "subtitle": "", "image": "optional photo file"}, {"type": "point", "number": 1, "title": "", "body": ""}, {"type": "cta", "title": "", "body": ""}]}`), then run `{{aa}} slides <file.json> <folder>`. Use `"format": "story"` for story frames. **Look at every image.** Fix text that's cramped, cut off or hard to read.
   Save the images, `caption.txt` and `stories.txt` in the same shared folder.
{{/if}}
5. **Record it.** One Content row per piece: Key `<year>-W<week>|BLOG` or `<year>-W<week>|IG`, Week of, Channel, Theme, Title / hook, Status `Drafted`, Draft link, Assets link, Publish on ({{#if content.blog}}blog: {{content.blog_day}} {{content.blog_time}}{{/if}}{{#if content.blog and content.instagram}}, {{/if}}{{#if content.instagram}}Instagram: {{content.instagram_day}} {{content.instagram_time}}{{/if}}), Notes with the things to check.
6. **Ask for approval.** {{do chat.approval}}
   > **This week's marketing is ready.**
   {{#if content.blog}}> Blog: "title", link, proposed date and time
   {{/if}}{{#if content.instagram}}> Instagram: "hook", link, proposed date and time
   {{/if}}> Check before posting: each claim, or "nothing"
   > Reply "approve blog", "approve instagram" or "approve both", or tell me what to change.
   Put the link to that message in "Approval link" on each row.
