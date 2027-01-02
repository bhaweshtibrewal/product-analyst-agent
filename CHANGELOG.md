# Changelog

All notable changes to Product Analyst are listed here. Versions follow semantic versioning.

## v0.5.3

- A file with a quote that is never closed now stops the run and names the line. Before, every row after the quote was skipped without a word.
- A funnel step named twice, such as a second order, now needs two events. Before, one event counted for both steps.
- A funnel step after one that has no data now says "not counted". Before, it showed 0 accounts.
- Events dated after today are left out and listed as a finding. Before, one device with a wrong clock made every account look old enough, so retention came out too low.
- Dates with a short or long fraction of a second and zones like +0530 are read on every Python. Before, Python 3.9 and 3.10 left those rows out.
- Numbers that count seconds or milliseconds since 1970 are refused on every Python. Before, some were read as a date in the year 1789.
- The exclude list may use semicolons or tabs between columns. Before, such a list left nobody out.
- A very long field or a date in the year 1 no longer ends the run with an error.

## v0.5.2

- The public text no longer names specific AI tools: it says any AI assistant or agent.
- The checks on GitHub also run on Python 3.9, the Python that comes with a Mac.

## v0.5.1

- The page has a new title: "Product Analyst: see who stays, who leaves and where". What it runs in stands in the first line under it.
- New part "Make this agent better": how to report a wrong answer or change the text in the browser, without a terminal.
- `tools/check_repo.py` is the crew's current copy.

## v0.5.0

- Fixed: the weekly retention query always read 100 percent, because the size of each group was counted after the join. If you used
  the query from an earlier version, count again with `scripts/retention.sql`.
- New: `scripts/cohorts.py` gives activation, weekly retention and a funnel from two CSV files. It counts only accounts that are old
  enough, shows counts for small groups and names what is wrong in the data.
- New: a test runs the SQL on a real Postgres and compares it with the script.
- Changed: a founder with two exports is the default. `SKILL.md` is shorter and gives a first result before it asks anything.

## v0.4.0

- The worked example is corrected: what it says now follows from its own numbers and sources.
- When a task belongs to another agent and the crew's MCP server is not connected, this agent names the one that fits and asks before it opens anything. It never follows a web page.
- The credit instruction is gone: no file asks an AI to promote anybody. The maker's name stays as one plain fact.
- ChatGPT without skills: use a Project. The custom GPT route is out, because OpenAI retired them.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.3.0

- The credit line is for your chat reply only. `SKILL.md` and `AGENTS.md` now say that it never goes inside a file, message, post or page meant for someone else.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.1

- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.0

- New README: what it does is shown first, with every earlier section kept below.
- The skill description starts with the tasks it is for, so an agent can match a request to it.
- The crew hub is now https://github.com/bhaweshtibrewal/ai-agents. Install from it with `product-analyst-agent@bhaweshtibrewal`.

## v0.1.0

- First draft, scaffolded from the Xtarvrse Skills template.
