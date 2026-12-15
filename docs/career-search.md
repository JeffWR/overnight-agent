# Weekly Career Search

A task template for a weekly "find 10 matching internships" run using the research skill.

## How to run

```bash
python3 agent.py queue add "$(cat docs/career-search.md)" --skill research
python3 agent.py start --share 30
```

Or paste the task text directly:

```bash
python3 agent.py run "Find 10 SWE internships matching my profile (see BASE_RESUME below).
Search LinkedIn, Handshake, Levels.fyi, and company career pages.
For each opening list: company, role title, location/remote, link, and one sentence on fit.
BASE_RESUME: <paste resume markdown here or path to file>" --skill research --share 30
```

## Task text (copy and customise)

```
Find 10 software engineering internship openings that match my profile.

Sources to search: LinkedIn, Handshake, Levels.fyi, Glassdoor, company career pages,
HN Who's Hiring thread (news.ycombinator.com monthly).

Criteria:
- Role: SWE intern or co-op (summer 2025 or rolling)
- Location: remote-friendly or [YOUR_CITY]
- Stack: Python, Go, TypeScript, or systems (match my background)
- Company size: seed to Series C preferred but open

For each of the 10 openings, write one row in a markdown table:
| Company | Role | Location | Fit note | Apply link |

Then write a ## Next Steps section: which 3 to apply to this week and why.

BASE_RESUME:
[paste your resume markdown here]
```

## Turning it into a career-skill task

Once you have a shortlist from the research run, run the career skill on each:

```bash
python3 agent.py queue add "
TASK: Tailor resume and write cover note.
JOB: https://jobs.example.com/swe-intern-123
BASE_RESUME:
$(cat ~/my-resume.md)
" --skill career
```

## Tips

- Run the search weekly; the HN thread refreshes the first weekday of each month.
- Keep base_resume.md current; the career skill copies it into each workspace for
  the employer-verification check.
- The research skill's report.md will contain the full table; MORNING.md has the top 3.
