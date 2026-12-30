# Commission follow-up

{{> _rules}}

{{> _tracker}}

{{> _drafting}}

---

{{#if is_group}}{{#if me.is_owner}}Commissions are the one exception to "stay in your lane": as an owner, {{me.first_name}} sees everyone's.

{{/if}}{{/if}}1. **Find what's owed.** In Bookings, look for stays that ended at least {{rules.COMMISSION_DUE.days}} days ago, aren't cancelled, {{#if process.amounts == "owners"}}are confirmed, pay commission (hotels, cruises, tours, supplier packages) and have no "Commission received"{{#else}}have "Commission expected" and no "Commission received"{{/if}}{{#if is_group}}{{#if me.is_owner}}, on everyone's trips (only {{me.first_name}}'s own if that's what they ask for){{#else}}, on {{me.first_name}}'s trips{{/if}}{{/if}}. {{#if process.amounts == "owners"}}{{#if has.commission}}Put the ones with no "Commission logged" in a list of their own: they may never have been entered in {{tools.commission.name}}.{{#else}}The amount to expect is on the confirmation email.{{/if}}{{#else}}Also list finished hotel and cruise bookings with no expected commission recorded: they may have been missed.{{/if}}
2. **Check it wasn't paid.** Search email for remittances and commission statements with the confirmation number, the client's surname or the supplier's name. If you find it, fill "Commission received" with the payment date and say so. **Paid short?** Leave "Commission received" empty, so the rest keeps showing. {{#if process.amounts == "owners"}}Add this to the booking's Notes, with no amounts: `Part paid on <YYYY-MM-DD>, the rest is still owed.`{{#else}}Add what arrived to the booking's Notes in exactly this form, so the tracker can count it: `Part paid {{agency.currency_symbol}}<amount> on <YYYY-MM-DD>, {{agency.currency_symbol}}<amount> still owed.`{{/if}}

{{do email.search}}
{{#if has.commission}}

   Then look in {{tools.commission.name}}. {{do commission.check}} If it disagrees with the tracker, say so and let {{me.first_name}} decide which is right.
{{/if}}

3. **Draft a chase** for each one still open, with the `commission-chase` template, to the supplier's accounts or commissions address (from past emails or their site). If you've already chased, reply in that conversation. Group several stays at one supplier into one email.
   If {{me.first_name}} only asked what's outstanding, don't draft yet: report first, then offer.
   Record each chase so nobody else sends one: a Tasks row with Key `COMMISSION_DUE|<Trip ID>|<Booking ID>`, Trigger `COMMISSION_DUE`, Kind `Draft`, Advisor {{me.tracker_name}}, Status `Drafted`, and the draft's link. If that row is already there, update its Status and link instead{{#if is_group}}, and if it has a colleague's name on it, tell {{me.first_name}} before you draft{{/if}}.
{{#if is_group}}
{{#if me.is_owner}}
   For a colleague's trip, ask {{me.first_name}} whether to draft it here or leave it to them, so the supplier isn't asked twice.
{{/if}}
{{/if}}
4. **Report** as a table: supplier, stay,{{#if is_group}}{{#if me.is_owner}} advisor,{{/if}}{{/if}} amount in {{agency.currency}}{{#if process.amounts == "owners"}} (from the confirmation{{#if has.commission}} or {{tools.commission.name}}{{/if}}, in this report only){{/if}}, days since checkout, last contact, and the draft's link if there is one. Total at the end. Point out anything over 120 days, and any amount paid that's less than expected.
