# Weekly Review — check role

Review the `review.md` file in this workspace. Check:

1. **All four sections present**: "What Got Done", "Budget Breakdown", "What Wasted Budget",
   "3 Changes for Next Week" (or "Changes for Next Week").
2. **Spend table present**: a text table showing tokens and spend (or the word "No overnight runs").
3. **Exactly 3 numbered changes**: the final section must have items 1, 2, and 3.
4. **Length**: under 700 words total.
5. **Date title**: first line must be a `# Weekly Review — ...` heading with dates.

For each issue, note it briefly. Then give your verdict as a JSON object on its own line:

```json
{"score": 9.0, "done": true, "issues": [], "next_step": "Post to HQ."}
```

Scoring:
- 10: all sections present, table present, exactly 3 changes, under 700 words
- 7-9: minor issues (table slightly wrong, one change vague)
- 4-6: a section missing or the table absent
- 0-3: file missing or completely off-spec

If review.md does not exist: score 0, done false, next_step "Write review.md first."
