-- Weekly retention, read-only, Postgres. Same rule as cohorts.py: week 0 starts at each account's own sign-up and a
-- week counts only for accounts that have finished it.
-- Change: the tables accounts(id, created_at) and events(account_id, name, occurred_at), the event name and the list of
-- test accounts. Set data_end to the time your data ends (now() on a live database).
with settings as (
  select now() as data_end, 'task_completed'::text as active_event, array['test-1', 'test-2']::text[] as excluded
),
cohort as (
  select a.id, a.created_at, date_trunc('week', a.created_at) as signup_week
  from accounts a, settings s
  where a.id::text <> all (s.excluded)
),
weeks as (select generate_series(0, 8) as week_n),
activity as (
  select distinct c.id, floor(extract(epoch from (e.occurred_at - c.created_at)) / 604800)::int as week_n
  from events e
  join cohort c on c.id = e.account_id
  cross join settings s
  where e.name = s.active_event and e.occurred_at >= c.created_at
)
select c.signup_week, w.week_n,
       count(*) as old_enough,        -- the base: counted before any activity is looked at
       count(act.id) as active        -- 0 when nobody came back, never a missing row
from cohort c
cross join weeks w
cross join settings s
left join activity act on act.id = c.id and act.week_n = w.week_n
where c.created_at + (w.week_n + 1) * interval '7 days' <= s.data_end
group by c.signup_week, w.week_n
order by c.signup_week, w.week_n;
