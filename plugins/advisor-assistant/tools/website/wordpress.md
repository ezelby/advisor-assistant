---
extends: _browser
name: WordPress
url: https://wordpress.com/home
connect: Sites on WordPress.com can use the WordPress connector (Claude > Settings > Connectors). For any other WordPress site, sign in to its dashboard in Chrome and leave the tab open.
---
## schedule
If the WordPress connector is available and lists this site, create the post with it as **scheduled** for the approved date and time ({{agency.home_timezone}}), then read it back and check the status is scheduled, not published. Otherwise do the same in the advisor's signed-in Chrome: Posts > Add new, paste the approved document, set the image, category, tags and SEO fields, click the publish date, choose the approved date and time, and press **Schedule**. Never press Publish.
