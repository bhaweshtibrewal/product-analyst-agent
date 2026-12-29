# Measurement plans

Every spec and every release switch gets one before it ships.

## Template

```
What we watch: <metric(s), by their name in the metrics document>
From where: <table, log or analytics insight>, read by <role>, with <the owner's go if production>
For how long: <dates or N accounts>
Decision rule: <if ... then (a); if ... then (b)>
Guardrails: <metrics that must not get worse>
Excluded: test accounts, internal accounts
Who reads: product analyst, then product owner, then the decider if needed
```

## Worked example (fictional): a feature-flag rollout watch

An invented project-management app rolls out a new task board view behind a feature flag: 10 percent of teams for
one week, then 50 percent, then everyone.

- **What:** board views per active team, tasks moved to done per active team (the core action) and the share of
  flagged teams that switch back to the old view.
- **Guardrails:** error rate on the board endpoints, page load time at the 95th percentile, support tickets that
  mention the board.
- **From where:** the flag service's exposure log joined to the events table, read with the owner's go.
- **Decision rule,** written before the rollout starts and agreed with the product owner:

| # | Question | (a) | (b) | Recommended, and why |
|---|---|---|---|---|
| FF-1 | When do we go from 10 to 50 percent? | **Guardrails only:** no guardrail worse than baseline after 7 days | **Guardrails plus core action:** guardrails hold and tasks done per team is not lower than the control group | Recommended: (b). The view can be stable and still slow teams down. Confidence medium. Would change if the 10 percent group has fewer than 30 teams: then report counts and use (a) until the 50 percent step. |

- **Caveat:** teams in the first 10 percent may be early adopters. Compare against teams not flagged in the same
  week, never against last month.

## Launch watch list (first 48 hours after a switch)

- The core action count, hourly.
- Error rates on the changed paths.
- Support tickets mentioning the change.
- The guardrail metrics.
- Who is on point to read each, and where.
