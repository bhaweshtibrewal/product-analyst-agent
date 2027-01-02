import contextlib
import importlib.util
import io
import os
import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1] / "skills/product-analyst-agent"
SAMPLE = ROOT / "scripts/sample"
spec = importlib.util.spec_from_file_location("cohorts", ROOT / "scripts/cohorts.py")
co = importlib.util.module_from_spec(spec)
spec.loader.exec_module(co)

USERS = "account_id,created_at\na,2026-01-01\nb,2026-01-01\nc,2026-01-20\n"
EVENTS = "account_id,event,timestamp\na,done,2026-01-02\nb,done,2026-01-02\na,done,2026-01-09\nc,done,2026-01-21\nc,seen,2026-01-29\n"


def run(users, events, *more, raw=False):
    with tempfile.TemporaryDirectory() as t:
        u, e = pathlib.Path(t, "u.csv"), pathlib.Path(t, "e.csv")
        u.write_bytes(users if isinstance(users, bytes) else users.encode())
        e.write_bytes(events if isinstance(events, bytes) else events.encode())
        more = [str(pathlib.Path(t, "x")) if m == "XFILE" else m for m in more]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = co.main(["--users", str(u), "--events", str(e), "--active", "done", *more])
        return code, buf.getvalue()


def data(users=USERS, events=EVENTS, active="done"):
    with tempfile.TemporaryDirectory() as t:
        u, e = pathlib.Path(t, "u.csv"), pathlib.Path(t, "e.csv")
        u.write_text(users), e.write_text(events)

        class A:
            exclude = until = user_col = signup_col = event_col = time_col = None
            steps = []
        A.users, A.events, A.active = str(u), str(e), active
        return co.load(A)


def test_retention_is_not_always_100_percent():
    r = co.retention(data(), "done", 8)
    assert r[0] == (0, 3, 3)
    assert r[1] == (1, 1, 2), r  # a came back, b did not, c has not finished week 1
    assert r[2] == (2, 0, 2), r  # a week nobody came back in is shown as 0, not left out


def test_a_week_that_is_not_over_does_not_count():
    assert len(co.retention(data(), "done", 8)) == 4  # data ends 29 Jan, weeks 0 to 3 are over for a and b


def test_activation_leaves_out_accounts_that_are_too_new():
    assert co.activation(data(), "done", 2, 14) == (1, 2)


def test_funnel_needs_the_right_order():
    ev = "account_id,event,timestamp\na,done,2026-01-02\na,seen,2026-01-03\nb,seen,2026-01-02\nb,done,2026-01-03\nb,seen,2026-02-20\n"
    assert co.funnel(data(events=ev), ["seen", "done"], 14) == [3, 2, 1]


def test_wrong_event_name_is_a_finding_not_a_zero():
    code, out = run(USERS, EVENTS.replace("done", "Done"))
    assert code == 1 and "never appears" in out and "[DATA_NEEDED]" in out


def test_empty_header_only_and_missing_column_stop():
    for u, e in (("", EVENTS), ("account_id,created_at\n", EVENTS), ("who,created_at\na,2026-01-01\n", EVENTS), (USERS, "account_id,timestamp\na,2026-01-02\n")):
        code, out = run(u, e)
        assert code == 2 and "NOTHING COUNTED" in out, out


def test_one_row_quotes_and_commas():
    code, out = run('account_id,company,created_at\n"a","Smith, ""Bo"" Ltd",2026-01-01\n', EVENTS)
    assert "Counted: 1 accounts" in out and "Smith" not in out


def test_day_first_dates_are_refused_and_named_by_line():
    code, out = run("account_id,created_at\na,2026-01-01\nb,03/04/2026\n", EVENTS)
    assert code == 1 and "Lines 3" in out and "03/04" not in out


def test_dates_with_zone_and_utc_suffix():
    assert len({co.when("2026-03-02" + s) for s in (" 10:00:00 UTC", "T15:30:00+05:30", " 10:00:00+00")}) == 1


def test_excel_utf16_and_semicolons():
    code, out = run(USERS.replace(",", ";").encode("utf-16"), EVENTS)
    assert "Counted: 3 accounts" in out


def test_exclude_list_in_any_shape_and_never_empty():
    with tempfile.TemporaryDirectory() as t:
        x = pathlib.Path(t, "x.csv")
        for body in ("A\n", " a \n", "﻿account_id\nA\n", "name,account_id\nBo,a\n"):
            x.write_text(body, encoding="utf-8")
            assert "Counted: 2 accounts" in run(USERS, EVENTS, "--exclude", str(x))[1], body
        for body in ("", "account_id\n", "note,when\nBo,today\n"):
            x.write_text(body)
            assert run(USERS, EVENTS, "--exclude", str(x))[0] == 2, body
        assert run(USERS, EVENTS, "--exclude", str(x) + "none")[0] == 2


def test_no_id_is_ever_printed():
    code, out = run("account_id,created_at\nana(at)mail,x\nbo(at)mail,2026-01-01\n", EVENTS)
    assert "(at)mail" not in out


def test_worked_example_shows_what_the_script_prints():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = co.main(["--users", str(SAMPLE / "users.csv"), "--events", str(SAMPLE / "events.csv"), "--active", "task_completed",
                        "--steps", "project_created,teammate_invited,task_completed", "--exclude", str(SAMPLE / "test-accounts.txt")])
    assert code == 0
    shown = (ROOT / "references/worked-example.md").read_text()
    assert buf.getvalue().strip() in shown


def test_the_sql_gives_the_same_numbers_on_a_real_postgres():
    """Runs on an empty Postgres made for this test and removed after it. Without Postgres on the machine it says so."""
    found = [shutil.which("initdb"), *map(str, sorted(pathlib.Path("/usr/lib/postgresql").glob("*/bin/initdb"), reverse=True))]
    initdb = next((f for f in found if f), None)
    if not initdb or (hasattr(os, "geteuid") and os.geteuid() == 0):
        print("NOT RUN: retention.sql against Postgres (no initdb here)")
        return
    b = pathlib.Path(initdb).resolve().parent
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
    with tempfile.TemporaryDirectory(dir=None if len(tempfile.gettempdir()) < 60 else "/tmp") as t:  # a socket path has to be short
        def sh(*c):
            p = subprocess.run([str(x) for x in c], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)
            assert p.returncode == 0, p.stderr[:600]
            return p.stdout
        p = subprocess.run([str(b / "initdb"), "-D", f"{t}/d", "-U", "t", "-A", "trust", "-E", "UTF8", "--locale=C"], capture_output=True, text=True, env=env)
        if "shared memory segment: Operation not permitted" in p.stderr:
            print("NOT RUN: retention.sql against Postgres (a sandbox refuses it shared memory)")
            return
        assert p.returncode == 0, p.stderr[-600:]
        subprocess.run([str(b / "pg_ctl"), "-D", f"{t}/d", "-w", "-l", f"{t}/log", "-o", f"-k {t} -c listen_addresses=''", "start"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        try:
            db = [b / "psql", "-X", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-h", t, "-U", "t", "-d", "postgres"]
            sql = ["set timezone='UTC'; create table accounts(id text, created_at timestamptz); create table events(account_id text, name text, occurred_at timestamptz);"]
            for f, table in (("users.csv", "accounts"), ("events.csv", "events")):
                rows = (SAMPLE / f).read_text().splitlines()[1:]
                sql.append(f"insert into {table} values " + ",".join("('" + "','".join(r.split(",")) + "')" for r in rows) + ";")
            pathlib.Path(t, "seed.sql").write_text("\n".join(sql))
            sh(*db, "-f", f"{t}/seed.sql")
            q = (ROOT / "scripts/retention.sql").read_text().replace("now() as data_end", "timestamptz '2026-03-09' + interval '18 hours' as data_end")
            pathlib.Path(t, "q.sql").write_text("set timezone='UTC';\n" + q)
            got = {}
            for line in sh(*db, "-f", f"{t}/q.sql").splitlines():
                p = line.split("|")
                if len(p) == 4:
                    o, act = got.get(int(p[1]), (0, 0))
                    got[int(p[1])] = (o + int(p[2]), act + int(p[3]))
        finally:
            subprocess.run([str(b / "pg_ctl"), "-D", f"{t}/d", "-m", "immediate", "stop"], stdout=subprocess.DEVNULL, env=env)

    class A:
        exclude = str(SAMPLE / "test-accounts.txt")
        users, events, active = str(SAMPLE / "users.csv"), str(SAMPLE / "events.csv"), "task_completed"
        until = user_col = signup_col = event_col = time_col = None
        steps = []
    want = {w: (o, act) for w, act, o in co.retention(co.load(A), "task_completed", 8)}
    assert got == want, (got, want)


def test_a_quote_that_is_never_closed_stops_the_run():
    ev = 'account_id,event,timestamp,note\na,done,2026-01-02,"broken\nb,done,2026-01-02,x\nc,done,2026-01-21,x\n'
    code, out = run(USERS, ev)
    assert code == 2 and "quote" in out and "line 2" in out, out
    code, out = run(USERS + '"d,2026-01-02\n', EVENTS)
    assert code == 2 and "quote" in out, out
    with tempfile.TemporaryDirectory() as t:
        x = pathlib.Path(t, "x.csv")
        x.write_text('a\n"b\nc\n')
        assert run(USERS, EVENTS, "--exclude", str(x))[0] == 2
    code, out = run(USERS, ev.replace('"broken', '"not\nbroken"').rstrip("\n"))
    assert "3 accounts, 3 events" in out, out


def test_a_step_named_twice_needs_two_events():
    ev = "account_id,event,timestamp\na,done,2026-01-02\nb,done,2026-01-04\nb,done,2026-01-02\nb,seen,2026-02-20\n"
    assert co.funnel(data(events=ev), ["done", "done"], 14) == [3, 2, 1]
    assert co.funnel(data(events=ev.replace("-04", "-02")), ["done", "done", "done"], 14) == [3, 2, 1, 0]


def test_a_step_after_one_without_data_is_not_a_zero():
    code, out = run(USERS, EVENTS, "--steps", "nope,done")
    assert code == 1 and "done               ?   not counted" in out and "lost 0" not in out, out


def test_an_event_from_the_future_does_not_end_the_data():
    far = EVENTS + "c,done,2999-01-01\n"
    code, out = run(USERS, far)
    assert code == 1 and "29 Jan 2026" in out and "1 event(s) dated after today" in out, out
    assert co.retention(data(events=far), "done", 8) == co.retention(data(), "done", 8)


def test_dates_as_databases_write_them_on_every_python():
    want = co.when("2026-03-02 10:00:00.120000+00:00")
    for t in ("2026-03-02 10:00:00.12+00", "2026-03-02T10:00:00.120000000Z", "2026-03-02T15:30:00.12+0530", "2026-03-02 10:00:00.1200 UTC"):
        assert co.when(t) == want, (t, co.when(t))
    for t in ("1789101" + "412123", "17673" + "12000", "0001-01-01T00:00:00+05:00", "2026-03-02T10:00:00" + ".12+9999"):
        assert co.when(t) is None, (t, co.when(t))


def test_exclude_list_with_semicolons_or_tabs():
    with tempfile.TemporaryDirectory() as t:
        x = pathlib.Path(t, "x.csv")
        for body in ("name;account_id\nBo;a\n", "# ours, all of them\naccount_id\tname\na\tBo, Ann\n"):
            x.write_text(body)
            code, out = run(USERS, EVENTS, "--exclude", str(x))
            assert code == 0 and "Counted: 2 accounts" in out, (body, out)


def test_one_very_long_field_is_read():
    code, out = run(USERS, EVENTS.replace("a,done,2026-01-02", "a,done,2026-01-02," + "x" * 200_000))
    assert code == 0 and "3 accounts, 5 events" in out, out
