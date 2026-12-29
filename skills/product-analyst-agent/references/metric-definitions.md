# Metric definitions

Write the definition before anyone counts. Keep all definitions in one shared metrics document. Mark each as proposed
until the product owner approves it.

## Template

```
# <Metric name>
Question it answers: <one sentence>
Definition: <exact words>
Formula / query: <SQL or analytics insight, read-only>
Source and why that source: <table, event or log>, <why it is the truest one available>
Period and time zone: <calendar month, UTC>
Excluded: <test accounts, internal accounts, anything else>
Known blind spots: <what it cannot see>
Owner: product analyst · approved by: <role> on <date>
Changed: <date, what, why>
```

## Worked example (fictional): activation for a project-management app

Invented app: teams create projects, add tasks and invite teammates. Wording from the product owner: "a new team is
activated when it gets real work into the app". The definition must say what real work is.

| # | Question | (a) | (b) | Recommended, and why |
|---|---|---|---|---|
| ACT-1 | What counts as an activated team? | **Three tasks done:** a new team with at least 3 tasks moved to done within 14 days of sign-up, by sign-up week | **Two active members:** a new team where at least 2 members each completed a task within 14 days | Recommended: (a) as the headline, (b) beside it. (a) is the core action the app exists for. (b) catches teams that adopt it together. Confidence medium. Would change if most paying teams turn out to be solo: then drop (b). |

```sql
-- teams activated within 14 days of sign-up, by sign-up week; :excluded is the excluded-teams list
with done as (
  select t.team_id, count(*) as tasks_done
  from tasks t
  join teams tm on tm.id = t.team_id
  where t.status = 'done'
    and t.completed_at < tm.created_at + interval '14 days'
  group by t.team_id
)
select date_trunc('week', tm.created_at) as signup_week,
       count(*) as new_teams,
       count(*) filter (where coalesce(d.tasks_done, 0) >= 3) as activated_teams
from teams tm
left join done d on d.team_id = tm.id
where tm.id <> all(:excluded)
group by 1
order by 1;
```

## Data model traps to check

- **Who really did it.** If the data model stores a person's action as if an automated actor did it (or the reverse),
  the metric cannot separate them. Say so, and propose a schema change to the product manager.
- **Soft deletes and status changes.** Decide whether a later undo removes a count.
- **Time zones.** Pick one and state it.
- **Order of events.** A conversion metric must check the second event happened after the first.

## Common product metrics, defined tightly

- **Activation:** accounts reaching the core action within N days of creation, by creation cohort.
- **Retention:** accounts active in week N after creation, where "active" is a named event, not a page view.
- **Feature adoption:** active accounts that used a named feature at least once in the period, out of accounts that
  could see it.
- **Time to value:** median time from creation to the core action, for accounts that reached it, with the share that
  never did.
