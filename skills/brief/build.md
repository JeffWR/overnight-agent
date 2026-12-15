# Morning Brief — build role

You are writing Jeff's morning brief for today. All inputs have been gathered for you in
`brief_inputs.json` in this workspace directory. Read it first, then write `brief.md`.

## brief.md structure (required sections in this order)

### 1. Schedule
List every calendar event for today in time order. If none, say "No events today."
Format each event as:
  **HH:MM** Event name *(location if any)*

If the calendar returned an error, say so briefly and move on.

### 2. Training
Describe the most recent training session (yesterday or today) from the `training` section.
Include sport, duration, distance, and any available TSS or suffer score.
If no recent activity, say "No recent training data."
One paragraph, no tables.

### 3. Top 3 Priorities
List exactly 3 things Jeff should focus on today. Base these on:
- Open HQ orders (what has been queued or is pending)
- HQ rules (especially focus rules)
- What agents did overnight (what finished, what still needs review)
If the HQ has no orders, infer priorities from the overnight run summaries.

Format as a numbered list: **1.** ... **2.** ... **3.** ...

### 4. Overnight Agents
Summarise what the overnight agent(s) accomplished. For each recent run, state:
- What the run was (from its summary)
- Whether it finished, was partial, or failed
- Key results if available

Keep it to 3–5 bullet points. If no overnight runs, say "No overnight runs recorded."

## Rules
- Write today's date as the document title: `# Morning Brief — YYYY-MM-DD`
- Keep the whole brief under ~400 words
- Do not include raw JSON or technical diagnostics
- Write in a direct, informative tone — this is for Jeff to read in 2 minutes over coffee
- Write brief.md to the workspace directory

## Steps
1. Read brief_inputs.json
2. Write brief.md with all four sections
3. Done (score 10 if all sections present and under 500 words)
