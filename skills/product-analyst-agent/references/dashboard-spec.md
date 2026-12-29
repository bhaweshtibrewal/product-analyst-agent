# Dashboard spec template

Write this before anyone builds a dashboard. Every tile answers one question with one metric from the shared metrics
document. Data Analyst Agent (`data-analyst-agent`) builds and refreshes it. You own the spec.

```text
Dashboard: <name>
Audience and decision it supports: <who looks, what they decide>
Owner: <role>   Review date: <yyyy-mm-dd>   Refresh: <daily | weekly>

| # | Question the tile answers | Metric (name in metrics document) | Period and time zone | Breakdown | Exclusions | Chart | Caveat shown on tile |
|---|---|---|---|---|---|---|---|
| 1 | Are new teams getting to real work? | Activation (ACT-1 a) | weekly, UTC | sign-up week | test and internal teams | bar | counts under 30 |
| 2 | Do they come back? | Week-4 retention | weekly cohorts, UTC | cohort | test and internal teams | cohort table | recent cohorts partial |
| 3 | Is the new board helping? | Tasks done per active team | daily, UTC | flag on or off | test teams | line | not a cause |
```

Rules:

- No tile without a named metric. No metric without an approved definition.
- At most 8 tiles. A dashboard nobody acts on gets retired at its review date.
- Every tile shows its caveat in the tile, not in a footnote.
