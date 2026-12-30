# Worked example: the first numbers, then a rollout read

Invented companies, invented numbers. Part 1 is a founder alone with two exports. Part 2 is a bigger product with a rollout.

## Part 1: two CSV files, one afternoon

A founder has 40 accounts on a small project app and one own test account. The core action is `task_completed`. Run inside
`skills/product-analyst-agent/`:

```text
$ python3 scripts/cohorts.py --users scripts/sample/users.csv --events scripts/sample/events.csv \
    --active task_completed --steps project_created,teammate_invited,task_completed \
    --exclude scripts/sample/test-accounts.txt
Counted: 40 accounts, 204 events. Left out: 1 on the exclude list.
Data ends 9 Mar 2026, 18:00 UTC (the last event in the file; set --until if you exported later)

ACTIVATION  "task_completed" at least 1 time(s) in the first 14 days
  22 of 37 (59%) accounts. 3 signed up too late to judge.

RETENTION  "task_completed" in week N after an account's own sign-up
  week  active  old enough
     0      25          40   62%
     1      18          37   49%
     2      12          32   38%
     3       9          27   count only
     4       6          21   count only
     5       4          16   count only
     6       1          11   count only
     7       0           6   count only
     8       0           1   count only
  Careful: week 5 divided by all 40 accounts says 10%. Only 16 are old enough, so it is 4 of 16.

FUNNEL  in this order, within 14 days of sign-up
  signed up          37
  project_created    29   lost 8
  teammate_invited   13   lost 16
  task_completed     10   lost 3
  Biggest loss: 16 accounts before teammate_invited. Look there first.

FINDINGS IN THE DATA: none
```

**The read.** "22 of 37 accounts finished a task in their first 14 days. In week 5, 4 of the 16 accounts that are old enough
came back. Not 10 percent, which is what you get when accounts that signed up last week are counted as lost. The largest loss
is 16 accounts before they invite anybody."

**What to do.** Talk to five of those 16 this week and ask what they were trying to do. Do not redesign the invite screen
first: the file says where people stop, never why. **What would change this:** if the 10 accounts that did invite somebody are not
the ones that stay, the invite step does not matter. Check that before building.

## Part 2: a rollout at Company A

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
