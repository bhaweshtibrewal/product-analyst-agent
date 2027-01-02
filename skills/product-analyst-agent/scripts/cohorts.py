#!/usr/bin/env python3
"""First product numbers from two CSV files: activation, weekly retention and a funnel. Python standard library only.

It reads two files and writes nothing. No network. It never prints an id, a name or an address, only counts and line numbers.

    python3 cohorts.py --users users.csv --events events.csv --active task_completed
    python3 cohorts.py --users users.csv --events events.csv --active task_completed \\
        --steps project_created,teammate_invited,task_completed --exclude test-accounts.txt

What it does that a plain query often does not:
  - Week 0 starts at each account's own sign-up. A week counts only for accounts old enough to have finished it.
  - Under 30 accounts you get counts, not percentages.
  - It says which rows it left out and why. An event name that never appears is a finding, not a zero.

It does NOT see: events nobody recorded, one person with two accounts, whether an event name means what you think.
Exit code: 0 done, 1 done but the data has findings, 2 nothing was counted.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WEEK = timedelta(days=7)
SMALL = 30
COLS = {
    "user": ("user_id", "account_id", "distinct_id", "customer_id", "team_id", "id"),
    "signup": ("created_at", "signed_up_at", "signup_date", "created", "created_utc", "sign_up"),
    "event": ("event", "event_name", "name", "type"),
    "time": ("timestamp", "occurred_at", "event_time", "created_at", "time", "created_utc", "date"),
}


class Stop(Exception):
    """Nothing can be counted. The message says what to fix."""


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.strip().lower()).strip("_")


END = "end-of-the-file"  # read as a row of its own, unless a quote before it was never closed


def table(text: str, delim: str, name: str) -> list[tuple[int, list[str]]]:
    """(line, row) for every row that holds something."""
    csv.field_size_limit(2 ** 31 - 1)
    reader = csv.reader([*io.StringIO(text, newline=""), END], delimiter=delim)
    rows, line = [], 1
    try:
        for row in reader:
            rows.append((line, reader.line_num, row))
            line = reader.line_num + 1
    except csv.Error as e:
        raise Stop(f"{name}, line {reader.line_num}: {e}.") from None
    start, _, row = rows.pop()
    if row != [END]:
        raise Stop(f"{name}: a quote is opened in the row at line {start} and never closed, so the rows after it cannot be read.")
    return [(n, [c.strip() for c in r]) for _, n, r in rows if any(c.strip() for c in r)]


def read_rows(path: str) -> tuple[list[str], list[tuple[int, dict]]]:
    p = Path(path)
    if not p.is_file():
        raise Stop(f"File not found: {path}")
    raw = p.read_bytes()
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        text = raw.decode(enc)
    except UnicodeDecodeError:
        raise Stop(f"{p.name} is not UTF-8 text. Save it again as CSV UTF-8.") from None
    if not text.strip():
        raise Stop(f"{p.name} is empty.")
    first = text.lstrip("\r\n").splitlines()[0]
    delim = max(",;\t", key=first.count)
    found = table(text, delim, p.name)
    head = [norm(c) for c in found[0][1]] if found else []
    rows = [(n, dict(zip(head, row))) for n, row in found[1:]]
    if not rows:
        raise Stop(f"{p.name} has a header and no rows.")
    return head, rows


def column(head: list[str], kind: str, asked: str | None, name: str) -> str:
    if asked:
        if norm(asked) in head:
            return norm(asked)
        raise Stop(f'{name} has no column "{asked}". It has: {", ".join(head)}')
    for c in COLS[kind]:
        if c in head:
            return c
    flag = {"user": "--user-col", "signup": "--signup-col", "event": "--event-col", "time": "--time-col"}[kind]
    raise Stop(f'{name}: no {kind} column found. It has: {", ".join(head)}. Name it with {flag}.')


def when(text: str) -> datetime | None:
    """ISO dates only. 03/04/2026 means two different days in two countries, so it is refused, not guessed."""
    t = re.sub(r"\s*(UTC|Z|GMT)$", "+00:00", text.strip())
    t = re.sub(r"([+-]\d\d)(\d\d)?$", lambda m: f"{m[1]}:{m[2] or '00'}", t) if re.search(r":\d\d(\.\d+)?[+-]\d\d(\d\d)?$", t) else t
    t = re.sub(r"\.(\d+)", lambda m: "." + m[1][:6].ljust(6, "0"), t, count=1)  # Python before 3.11 reads 3 or 6 digits only
    if t.isdigit() and len(t) != 8:
        return None  # seconds since 1970, which Python can take for a date in the year 1789
    try:
        d = datetime.fromisoformat(t)
        return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def read_exclude(path: str) -> set[str]:
    """A list that protects the numbers. A list that comes out empty stops the run."""
    p = Path(path)
    if not p.is_file():
        raise Stop(f"Exclude list not found: {path}")
    raw = p.read_bytes()
    text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace")
    first = next((x for x in text.splitlines() if x.strip() and not x.lstrip().startswith("#")), "")
    rows = [r for _, r in table(text, max(",;\t", key=first.count), p.name) if not r[0].startswith("#")]
    col = 0
    if rows:
        head = [norm(c) for c in rows[0]]
        known = [i for i, c in enumerate(head) if c in COLS["user"]]
        if known:
            col, rows = known[0], rows[1:]
        elif len(rows[0]) > 1:
            raise Stop(f"{p.name}: more than one column and none is called user_id, account_id or id.")
    out = {r[col].casefold() for r in rows if len(r) > col and r[col]}
    if not out:
        raise Stop(f"{p.name} holds no ids. Nothing was counted, because test accounts would be in the numbers.")
    return out


def lines(nums: list[int]) -> str:
    return ", ".join(map(str, nums[:8])) + (f" and {len(nums) - 8} more" if len(nums) > 8 else "")


def share(part: int, whole: int) -> str:
    if not whole:
        return "none old enough"
    return f"{part} of {whole}" + (f" ({100 * part / whole:.0f}%)" if whole >= SMALL else "")


def load(a) -> dict:
    """Users with their sign-up, events per user, the end of the data and the findings."""
    found: list[str] = []
    skip = read_exclude(a.exclude) if a.exclude else set()
    head, rows = read_rows(a.users)
    uc, sc = column(head, "user", a.user_col, "users file"), column(head, "signup", a.signup_col, "users file")
    users: dict[str, datetime] = {}
    bad, twice, out = [], [], set()
    for n, r in rows:
        uid = (r.get(uc) or "").casefold()
        d = when(r.get(sc) or "")
        if uid in skip:
            out.add(uid)
        elif not uid or d is None:
            bad.append(n)
        elif uid in users:
            twice.append(n)
            users[uid] = min(users[uid], d)
        else:
            users[uid] = d
    if bad:
        found.append(f"users file: {len(bad)} row(s) left out, no id or no readable sign-up date (use 2026-03-31, with or without a time). Lines {lines(bad)}")
    if twice:
        found.append(f"users file: {len(twice)} id(s) twice, the first sign-up was used. Lines {lines(twice)}")
    if skip - out:
        found.append(f"exclude list: {len(skip - out)} of {len(skip)} id(s) are not in the users file. Check the spelling.")
    if not users:
        raise Stop("No user has both an id and a readable sign-up date. " + (found[0] if found else ""))
    head, rows = read_rows(a.events)
    uc, ec = column(head, "user", a.user_col, "events file"), column(head, "event", a.event_col, "events file")
    tc = column(head, "time", a.time_col, "events file")
    events: dict[str, list[tuple[datetime, str]]] = {}
    bad, strangers, early, late, last, names = [], 0, 0, 0, None, set()
    tomorrow = datetime.now(timezone.utc) + timedelta(days=1)
    for n, r in rows:
        uid, name, d = (r.get(uc) or "").casefold(), (r.get(ec) or ""), when(r.get(tc) or "")
        if d is None or not uid or not name:
            bad.append(n)
            continue
        if d > tomorrow:
            late += 1
            continue
        last = d if last is None else max(last, d)
        if uid in skip:
            continue
        if uid not in users:
            strangers += 1
            continue
        if d < users[uid]:
            early += 1
            continue
        names.add(name)
        events.setdefault(uid, []).append((d, name))
    if bad:
        found.append(f"events file: {len(bad)} row(s) left out, no id, no event name or no readable time. Lines {lines(bad)}")
    if late:
        found.append(f"events file: {late} event(s) dated after today were left out. A device with a wrong clock?")
    if strangers:
        found.append(f"events file: {strangers} event(s) from ids that are not in the users file. Are the ids the same kind in both files?")
    if early:
        found.append(f"events file: {early} event(s) before their own account's sign-up were left out. Two clocks or an import?")
    if last is None:
        raise Stop("No event has a readable time. Nothing was counted.")
    end = last
    if a.until:
        end = when(a.until)
        if end is None:
            raise Stop(f'--until "{a.until}" is not a date like 2026-03-31.')
    for name in dict.fromkeys([a.active, *a.steps]):
        if name not in names:
            found.append(f'event "{name}" never appears for a counted account. That is missing data or a wrong name, not a zero. '
                         f'Names in the file: {", ".join(sorted(names)[:12]) or "none"}')
    return {"users": users, "events": events, "end": end, "found": found, "left_out": len(out), "names": names}


def activation(d: dict, name: str, need: int, days: int) -> tuple[int, int]:
    old = [u for u, s in d["users"].items() if s + timedelta(days=days) <= d["end"]]
    ok = sum(1 for u in old if sum(1 for t, n in d["events"].get(u, []) if n == name and t < d["users"][u] + timedelta(days=days)) >= need)
    return ok, len(old)


def retention(d: dict, name: str, weeks: int) -> list[tuple[int, int, int]]:
    """(week, active, old enough) for weeks 0..n. Old enough means the whole week has passed for that account."""
    out = []
    for w in range(weeks + 1):
        old = [u for u, s in d["users"].items() if s + WEEK * (w + 1) <= d["end"]]
        if not old:
            break
        act = sum(1 for u in old if any(n == name and WEEK * w <= t - d["users"][u] < WEEK * (w + 1) for t, n in d["events"].get(u, [])))
        out.append((w, act, len(old)))
    return out


def funnel(d: dict, steps: list[str], days: int) -> list[int]:
    """How many accounts did each step after the step before, inside the window that starts at sign-up."""
    old = [u for u, s in d["users"].items() if s + timedelta(days=days) <= d["end"]]
    counts = [len(old)] + [0] * len(steps)
    for u in old:
        t0 = d["users"][u]
        t, used, mine = t0, set(), d["events"].get(u, [])
        for i, s in enumerate(steps, 1):
            nxt = [(x, k) for k, (x, n) in enumerate(mine) if n == s and k not in used and x >= t and x < t0 + timedelta(days=days)]
            if not nxt:
                break
            t, k = min(nxt)
            used.add(k)
            counts[i] += 1
    return counts


def report(a, d: dict) -> str:
    n = len(d["users"])
    out = [f"Counted: {n} accounts, {sum(map(len, d['events'].values()))} events. Left out: {d['left_out']} on the exclude list."
           + ("" if a.exclude else " No exclude list given, so your own test accounts may be in here."),
           f"Data ends {d['end'].day} {d['end']:%b %Y, %H:%M} UTC" + ("" if a.until else " (the last event in the file; set --until if you exported later)"), ""]
    missing = a.active not in d["names"]
    if missing:
        out.append(f'ACTIVATION and RETENTION: [DATA_NEEDED], "{a.active}" is not in the data.')
    else:
        ok, old = activation(d, a.active, a.times, a.days)
        out += [f'ACTIVATION  "{a.active}" at least {a.times} time(s) in the first {a.days} days',
                f"  {share(ok, old)} accounts. {n - old} signed up too late to judge.", "",
                f'RETENTION  "{a.active}" in week N after an account\'s own sign-up',
                "  week  active  old enough"]
        r = retention(d, a.active, a.weeks)
        out += [f"  {w:>4}  {act:>6}  {o:>10}" + (f"   {100 * act / o:.0f}%" if o >= SMALL else "   count only") for w, act, o in r]
        if not r:
            out.append("  no account has finished its first week yet")
        elif r[-1][2] < n:
            w, act, o = max(r, key=lambda x: x[1] / x[2] - x[1] / n)
            if act and o < n:
                out.append(f"  Careful: week {w} divided by all {n} accounts says {100 * act / n:.0f}%. Only {o} are old enough, so it is {act} of {o}.")
    if a.steps:
        c = funnel(d, a.steps, a.days)
        out += ["", f"FUNNEL  in this order, within {a.days} days of sign-up", f"  signed up          {c[0]}"]
        for i, s in enumerate(a.steps, 1):
            if any(x not in d["names"] for x in a.steps[:i - 1]) and s in d["names"]:
                out.append(f"  {s:<18} ?   not counted, a step before it has no data")
                continue
            out.append(f"  {s:<18} {c[i]}" + ("   [DATA_NEEDED]" if s not in d["names"] else f"   lost {c[i - 1] - c[i]}"))
        drops = [(c[i - 1] - c[i], a.steps[i - 1]) for i in range(1, len(c)) if a.steps[i - 1] in d["names"]]
        if drops and max(drops)[0]:
            out.append(f"  Biggest loss: {max(drops)[0]} accounts before {max(drops)[1]}. Look there first.")
    out += ["", f"FINDINGS IN THE DATA: {len(d['found']) or 'none'}"] + [f"  - {f}" for f in d["found"]]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--users", required=True, help="CSV with one row per account: an id and a sign-up date")
    ap.add_argument("--events", required=True, help="CSV with one row per event: an id, an event name and a time")
    ap.add_argument("--active", required=True, help="the event that means the product did its job")
    ap.add_argument("--steps", default="", help="funnel steps in order, separated by commas")
    ap.add_argument("--times", type=int, default=1, help="how often within --days counts as activated (default 1)")
    ap.add_argument("--days", type=int, default=14, help="window for activation and the funnel (default 14)")
    ap.add_argument("--weeks", type=int, default=8, help="last week to show (default 8)")
    ap.add_argument("--exclude", help="file with the ids of test and internal accounts")
    ap.add_argument("--until", help="when the export was made, for example 2026-03-31")
    for c in ("user", "signup", "event", "time"):
        ap.add_argument(f"--{c}-col", help=f"name of the {c} column if it is not found")
    a = ap.parse_args(argv)
    a.steps = [s.strip() for s in a.steps.split(",") if s.strip()]
    try:
        if min(a.times, a.days) < 1 or a.weeks < 0:
            raise Stop("--times and --days must be 1 or more, --weeks 0 or more.")
        d = load(a)
    except Stop as e:
        print(f"NOTHING COUNTED. {e}")
        return 2
    print(report(a, d))
    return 1 if d["found"] else 0


if __name__ == "__main__":
    sys.exit(main())
