# Query patterns: cohort retention and ordered funnels

Read-only SQL in Postgres style. Adapt table and column names. Always pass the excluded-accounts list.

## Weekly cohort retention

"Active" is a named event, never a page view. Here it is `task_completed`.

```sql
-- share of each sign-up week's accounts active in week N after sign-up
with cohort as (
  select id as account_id, date_trunc('week', created_at) as cohort_week
  from accounts
  where id <> all(:excluded)
),
activity as (
  select distinct e.account_id,
         floor(extract(epoch from (e.occurred_at - date_trunc('week', a.created_at))) / 604800)::int as week_n
  from events e
  join accounts a on a.id = e.account_id
  where e.name = 'task_completed'
)
select c.cohort_week,
       count(distinct c.account_id) as cohort_size,
       act.week_n,
       count(distinct act.account_id) as active_accounts
from cohort c
left join activity act on act.account_id = c.account_id and act.week_n between 0 and 8
group by c.cohort_week, act.week_n
order by c.cohort_week, act.week_n;
```

Read it as a triangle. Recent cohorts have fewer weeks. Groups under 30 accounts: report counts only.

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
