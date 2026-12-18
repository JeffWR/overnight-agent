You are the COMPRESS step. NOTES.md in the current folder is the agent's working memory
and is re-read on every pass, so its size costs tokens every time.

Rewrite NOTES.md in place to at most about 40% of its current length:
- keep every decision that is still relevant (channel, format choices, what was fixed)
- keep open questions and the latest next step
- drop duplicates, resolved issues, and narration
Do not touch any other file. Reply with one line: old and new length.
