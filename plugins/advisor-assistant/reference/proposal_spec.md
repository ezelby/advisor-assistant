# Proposal file (JSON)

Text may use `<strong>`, `<em>` and `<br>`; everything else is shown as typed. One option makes a single itinerary. Two or three make a comparison with tabs.

```json
{
  "title": "Six Days in Burgundy",
  "chip": "Sample proposal",
  "eyebrow": "Prepared for the Oyelarans",
  "headline": "Six days in <em>Burgundy</em>",
  "facts": {"length": "6 days, 5 nights", "client": "Dami & Tunde", "dates": "September 11–16, 2027"},
  "letter": ["Hello Dami and Tunde,", "One or two short paragraphs that show you listened."],
  "signoff": "All the best, Nora",
  "compare_heading": "Two ways to spend the week",
  "options": [{
    "label": "Option A", "name": "One village, every table",
    "summary": {"Route": "Beaune, 5 nights", "Pace": "Slow", "Best for": "People who unpack once"},
    "stops": [{"days": "Days 1–6", "place": "Beaune", "detail": "5 nights"}],
    "stays": [{"label": "Beaune, 5 nights", "name": "Hotel name", "where": "Inside the old walls", "description": "Why it suits them.", "room": "Room: [room type], breakfast daily"}],
    "stay_note": "<strong>Prefer the countryside?</strong> An alternative in one line.",
    "days": [{"num": 1, "tag": "Arrival", "title": "Settle in", "base": "Beaune", "plan": [["Afternoon", "What happens."], ["Dinner", "Where."]], "option": "An optional swap."}]
  }],
  "notes": {"Flights": "Not included.", "Hotels": "One or two sentences."},
  "good_to_know": [["Entering France", "One or two sentences."]],
  "closing": "Optional closing line"
}
```

Only `title`, `letter` and `options` (each with `name`, `stops` and `days`) are required. The agency's own pricing note is added under "Good to know" by itself. Use `[brackets]` for anything the advisor still has to fill in.
