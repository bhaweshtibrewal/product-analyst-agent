# Event map and privacy

## The event map

One row per data point. Check each row in code before relying on it.

| What | Where it is recorded | Under which promise |
|---|---|---|
| Page views in the app | Product analytics, client side | Privacy policy: "page views in the application" |
| Setup steps reached | Analytics event from the server, plus a milestones table | Privacy policy: "which setup steps an account reached", by id only |
| Derived steps | Nowhere: computed from other tables | Database only |
| Every action in a shared space | An audit log table | The customer's own record, exportable |
| Background job cost and duration | The job platform's dashboard or API | The company's own cost data |
| Site visits | Web analytics on the public site, by consent region | Privacy policy and cookie banner |

Replace these fictional rows with your product's real ones.

## Checks that catch most errors

- Search the code for every tracked event's call site. Defined helpers with no callers send nothing.
- Know whether analytics keeps an id on the device before sign-in. If not, pre-sign-in funnels break on reload.
- Know which regions require consent first. Numbers from those regions are partial or modelled.
- Know which features are pinned off (autocapture, session recording, heatmaps, surveys) and why. Some products turn
  them off because a click can carry one customer's content to another.

## Proposing a new data point

1. Does the database or the audit log already hold it? It usually does. Reading data the product already keeps for its
   own record adds nothing new to collection.
2. Does it fit the privacy promise exactly? If not, it changes legal words. The owner decides and legal drafts.
3. Never propose collection the policy rules out.
4. If approved, record it server side with a short timeout that never throws, ids only. Then add a row to the map.

## Site analytics caveats

- In consent-first regions, analytics may send cookieless pings until a choice and some tools may not load at all.
  Never compare those regions raw with others.
- A pre-launch or teaser site says little about product interest beyond its sign-up form.
- Your own team's visits and test scripts inflate small numbers. Name them until an internal traffic filter exists.
