# Worked example: activation and a rollout read at Company A

Invented company, invented numbers. Company A makes a project-management app. The product owner asks: "Are new
teams activating, and did the new board view help?"

## 1. Definition first

ACT-1 from `metric-definitions.md` goes to the product owner with two options. Approved on 2026-03-02: (a) three
tasks done in 14 days as the headline, (b) two active members beside it.

## 2. Event map check

`task_completed` is called in `src/tasks/complete.ts` (server side). `board_viewed` is defined in the analytics
helper but has no call site. Finding: board views are not data yet. Brief to engineering, after the owner's go, to
record it server side with ids only.

## 3. Query and dry run

`activation_by_week.sql` dry-run on test data returns 6 rows. Stated in the read: "dry run, not a reading".

## 4. Production read (owner's go on 2026-03-04)

```text
Question: are new teams activating, and did the board flag change it?
Query: reads/activation_by_week.sql   Output: reads/activation_by_week.out.txt, run on 4 March at 10:12 UTC
Period: teams created 2026-01-19 to 2026-02-15, UTC, so each had its 14 days   Excluded: 4 internal teams, 2 test teams
Result: 212 new teams, 71 activated (33 percent). Flag on: 19 of 48 teams. Flag off: 52 of 164 teams.
Caveats: flag group is 48 teams, so counts are shown. board_viewed is not recorded. Pricing page changed on 2026-02-02.
Recommendation: (b) go from 25 to 50 percent. Guardrails held and tasks done per team did not drop. Confidence low to
medium. Would change if the 50 percent step shows a lower core action.
```

## 5. Hand-offs

The read goes to Growth Product Manager Agent for the rollout decision. The weekly dashboard spec (3 tiles from
`dashboard-spec.md`) goes to Data Analyst Agent to build.
