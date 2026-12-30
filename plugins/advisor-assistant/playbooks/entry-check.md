# Entry requirements

{{> _rules}}

Work out what a client needs to enter each country: visas, travel authorizations, passport validity, papers for children.

{{> _voice}}

---

1. **Run the check.** `{{aa}} entry "<every country or city on the trip>" [--via "<connection cities abroad>"] [--minors] [--passport "<country>"]`
   `--minors` if anyone is under 18. `--via` for connections outside {{agency.client_passport}}. `--passport` only if someone travels on another country's passport.
   {{#if agency.client_passport != "US"}}
   The built-in rules cover US passports only, so for {{agency.short_name}}'s clients this lists the countries and you do the research: steps 2 to 4 on each country's official immigration site, every time.
   {{/if}}
2. **Verify.** Open the official link for everything under `verify_first` and `watch`. If it's right, run `{{aa}} entry-verified "<rule>"`. If a fact changed, record it: `{{aa}} entry-verified "<rule>" "cost=…" "advisor_note=…"`, and tell {{me.first_name}} what changed. Use official government sites only: visa-selling sites copy their look.
3. **Research `unknown`** on the country's official immigration site and the traveler's own government's travel advice. Give the link for each fact and the date you checked.
4. **Answer.** What's needed, who needs it, the cost, when to apply, the official link, and the passport rule for each country. Say plainly what you couldn't confirm.
5. **If they want the email,** use `{{aa}} email entry-requirements` and make the draft:

{{do email.draft}}

6. **If it's for a trip in the tracker,** fill the empty "Entry requirements" cell with `entry_requirements`.

This is guidance from published rules, not legal advice. For anything unusual (dual nationals, past refusals, criminal records, a child traveling with one parent), tell {{me.first_name}} the client should confirm with the embassy.
