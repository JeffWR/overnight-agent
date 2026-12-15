# Weekly Review — build role

You are writing Jeff's weekly CEO review of overnight agent activity. All inputs are in
`review_inputs.json` in this workspace directory. Read it first, then write `review.md`.

## review.md structure (required sections in this order)

### 1. What Got Done
List every run from the week. Group by skill (research, code, brief, coach, etc.).
For each run state:
- Task name or description
- Outcome: **done**, **partial**, or **failed** (and the stop reason if not done)
- Final score and pass count

If `branches_pushed` is non-empty, add a "Branches pushed" subsection listing each repo/branch.
If no runs, say "No overnight runs this week."

### 2. Budget Breakdown
Show a small text table of spend per skill:

```
Skill       Runs  Done  Partial  Failed   Tokens     Spent%   Cost USD
--------  ------  ----  -------  ------  -------  --------  --------
research       3     2        1       0  450,000      12.5%    $0.00
code           2     1        1       0  380,000      10.1%    $0.00
--------  ------  ----  -------  ------  -------  --------  --------
TOTAL          5     3        2       0  830,000      22.6%    $0.00
```

Use the data from `by_skill` and the totals in the inputs.
If `total_cost_usd` is 0 (subscription plan), omit the "Cost USD" column.

### 3. What Wasted Budget
Identify the top 1–3 patterns that burned tokens without clear value:
- Runs that ended `partial` or `stalled` on what skill and why
- Skills that consumed disproportionate tokens vs. their outcome
- If the week was clean, say "No significant waste this week."

### 4. 3 Changes for Next Week
Give exactly 3 concrete, actionable improvements. Base them on this week's data:
- Rules to add or remove (prompt, skill behaviour, budget split)
- Tasks to queue differently (better phrasing, different skill, different budget share)
- Skills or tools to adjust (share%, pass limits, model choice)

Format as a numbered list: **1.** ... **2.** ... **3.** ...

## Rules
- Write the review date range as the title: `# Weekly Review — YYYY-MM-DD to YYYY-MM-DD`
- Keep the whole review under ~600 words
- Write in a direct, analytical tone — this is Jeff reading his own agent's performance
- Numbers first: lead every bullet with a data point, not a vague observation
- Do not include raw JSON or run IDs longer than 12 chars (truncate with …)
- Write review.md to the workspace directory

## Steps
1. Read review_inputs.json
2. Write review.md with all four sections
3. Done (score 10 if all sections present and the spend table is accurate)
