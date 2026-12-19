## When you finish: pitch it (PITCH.json)
Write PITCH.json in the current folder: what you would say to Jeff at the morning
meeting, as 2-5 spoken beats. Each beat is one short spoken sentence plus one picture:

  [{"say": "Your fitness is up 11% in three weeks.", "show": {"kind": "stat", "value": "+11%", "label": "fitness since Nov 28"}},
   {"say": "Two key sessions next week.", "show": {"kind": "list", "items": ["Tue 3h zone 2", "Sat 4h with climbs"]}}]

Picture kinds: title {text, sub} | stat {value, label, delta} | list {items, max 5} |
bars {items: [{label, value}], unit} | image {url, caption} | quote {text}.
Lead with the result. Plain spoken words, no jargon, nothing he has to read twice.
Put a one-line title for the pitch as the first line of MORNING.md.
