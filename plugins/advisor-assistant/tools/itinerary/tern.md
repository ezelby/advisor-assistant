---
name: Tern
access: connector
connector: Tern
url: https://app.tern.travel/session/new
connect: Tern offers its own Claude connector on paid plans. Follow Tern's help page "Connect your AI assistant to Tern", then add it in Claude > Settings > Connectors > Add custom connector. Each advisor connects their own login.
---
## list
Use the Tern connector to list trips that are current, upcoming or recently finished, with client, dates and owner.

## read
Use the Tern connector to open the trip and read its itinerary, bookings and documents.

## record
Use the Tern connector to add the confirmed booking to the matching trip: supplier, dates and times, confirmation number, room or service details, cancellation terms. Read it back to check. Only record what a supplier has confirmed. Never delete anything and never share the trip with the client. The connector can't upload documents: list those for {{me.first_name}}.

## share
Use the trip's client link from Tern in the draft. If the connector doesn't return one, write `[LINK: copy from Tern]`.
