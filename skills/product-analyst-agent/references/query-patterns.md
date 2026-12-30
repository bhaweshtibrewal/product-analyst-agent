# Query patterns: cohort retention and ordered funnels

Read-only SQL in Postgres style. Adapt table and column names. Always pass the excluded-accounts list.

## Weekly retention

The query is `scripts/retention.sql`. A test runs it on a real Postgres and compares it with `scripts/cohorts.py`. "Active" is a
named event, never a page view. Three mistakes it avoids. Check any retention query you did not write for them:

| Mistake | What you see | How to spot it |
|---|---|---|
| The size of the group is counted after joining the activity by week | Every week reads 100 percent | Group size changes from week to week |
| Accounts that signed up last week count as lost in week 4 | Retention falls the faster you grow | No condition on `created_at` plus N weeks |
| Weeks in which nobody came back are missing | The curve looks flat and healthy | No row with 0 |

## From other tools

Export two files and give the column names if they are not found (`--user-col`, `--signup-col`, `--event-col`, `--time-col`).

| Tool | Users file | Events file |
|---|---|---|
| Your own database | `select id, created_at from accounts` | `select account_id, name, occurred_at from events` |
| An analytics tool | persons or users with their first-seen date | an events export with id, event name and time |
| A payment tool, no events yet | customers with the created date | payments with the customer id. Add a column `event` with the word `paid` |

Column names in exports change. They were not checked against each vendor, so look at the first line of your file. Anonymous ids
from before sign-up are different accounts to the script. It reports them as ids that are not in the users file.

## Ordered funnel

Each step counts only if it happened after the previous step, by the same account, within the window.

```sql
-- signed up -> created project -> invited teammate -> completed task, within 14 days, in order
with s1 as (
  select id as account_id, created_at as t1 from accounts
  where created_at >= :start and created_at < :end and id <> all(:excluded)
),
s2 as (
  select s1.account_id, s1.t1, min(e.occurred_at) as t2
  from s1 join events e on e.account_id = s1.account_id and e.name = 'project_created'
   and e.occurred_at >= s1.t1 and e.occurred_at < s1.t1 + interval '14 days'
  group by s1.account_id, s1.t1
),
s3 as (
  select s2.account_id, s2.t1, min(e.occurred_at) as t3
  from s2 join events e on e.account_id = s2.account_id and e.name = 'teammate_invited'
   and e.occurred_at >= s2.t2 and e.occurred_at < s2.t1 + interval '14 days'
  group by s2.account_id, s2.t1
),
s4 as (
  select s3.account_id
  from s3 join events e on e.account_id = s3.account_id and e.name = 'task_completed'
   and e.occurred_at >= s3.t3 and e.occurred_at < s3.t1 + interval '14 days'
  group by s3.account_id
)
select (select count(*) from s1) as signed_up,
       (select count(*) from s2) as created_project,
       (select count(*) from s3) as invited_teammate,
       (select count(*) from s4) as completed_task;
```

Checks: each step uses `>=` the previous step's time, the window starts at sign-up and test accounts are excluded at
step one.
