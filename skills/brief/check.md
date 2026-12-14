# Morning Brief — check role

Read brief.md and score it 0–10.

A perfect brief (10):
- Has an H1 title with today's date
- Has all four sections: Schedule, Training, Top 3 Priorities, Overnight Agents
- Schedule section lists events or explains why there are none
- Training section describes at least one activity or explains none available
- Priorities are numbered 1–3 and each has a concrete action
- Overnight section has bullet points (or explains none)
- Under ~500 words total
- No raw JSON, stack traces, or placeholder text

Deduct 2 points for each missing or empty required section.
Deduct 1 point if priorities are vague ("work on things", "review code").
Deduct 1 point if the brief is over 600 words.

Return JSON: {"score": N, "issues": ["...", ...]}
