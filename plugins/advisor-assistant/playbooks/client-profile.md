# Client profile from a call

{{> _rules}}

Turn a call into a profile the whole trip can lean on, and a recap for the client.

{{> _tracker}}

{{> _voice}}

{{> _drafting}}

---

# Steps

1. **Get the notes.** {{do notes.find}}
   Check you have the right client and the right call before going on.
2. **Write the profile.** One page, under these headings. Use their own words where you can, and write "Not discussed" rather than filling a gap.
   - Who's traveling (names, ages of children, who decides)
   - The trip (where, when, how flexible, how long, the occasion)
   - What they want to feel, and the two or three things that matter most
   - What they don't want
   - Hotels, food, pace and activities they like, with examples they gave
   - Past trips: what they loved and what went wrong
   - Budget, exactly as stated
   - Practical: mobility, allergies, dietary needs, fears, loyalty programs (names only, no numbers)
   - What you promised them, with dates
   - Questions still open
   Leave out health details that don't affect the trip, and anything said in confidence.
3. **Save it.** {{do files.save}}
   {{#if has.crm}}Then update {{tools.crm.name}}: {{do crm.profile}}{{/if}}
4. **Update the tracker.** Find or create the trip. Fill the empty cells the call answered (dates, destination, occasion). If the trip was {{phases.inquiry}}, {{me.first_name}} can have it moved to {{phases.consult}}: ask in your report.
5. **Draft the recap** with the `discovery-recap` template.
6. **Draft the request to the local supplier,** if one will plan this trip, with the `supplier-request` template. It says the same things as the recap, so {{me.first_name}} doesn't write them twice. Leave out surnames and contact details. If you can't tell which supplier, look at who was used for that destination before{{#if has_library}} (`{{aa}} library places "<place>"`){{/if}} and suggest one. {{#if process.planning_fee}}Say in your report that it should wait until the fee is settled.{{/if}}
7. **Report:** link to the profile, links to the drafts, the promises with their dates, and the questions still open.
