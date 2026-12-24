# Load test (NFR-P1, NFR-P2)

`iris_load.jmx` is the Apache JMeter 5.6.3 plan that was run against the deployed site on
11 December 2026 (07:00 to 07:15, UTC+8). `statistics-2026-12-11.json` is JMeter's own
summary of that run. The Performance Testing Report gives the method and what the result
does and does not show; this file only says how to repeat the test.

## What the plan does

Each virtual user signs in once, then repeats five read-only requests with a 3-second pause
after each: the home page, the Discover list, a search, the notifications and the saved
records. It writes nothing and makes no AI call, so it costs nothing and changes no data.

## Result of 11 December 2026 (100 users, 15 minutes)

22,012 requests, none failed. Mean 0.95 s, median 0.51 s, 95th percentile 3.26 s, slowest
8.98 s. NFR-P1 met for this mix; NFR-P2 not met (target: 95th percentile within 2 s). The
Discover list and search were the slowest (95th percentile about 4 s). The cause was not
investigated.

## To repeat it

1. Create `users.csv` next to the plan, one account per line as `email,password`. **Keep it
   out of git.** Use at least 25 accounts: the API limits each account to 180 requests a
   minute, and fewer accounts make the test measure that limit instead of the site.
2. Run it from a machine other than the server, when nobody else is using the site, first
   with a short check:

   ```
   jmeter -n -t iris_load.jmx -Jusers=5 -Jduration=120 -l smoke.jtl
   jmeter -n -t iris_load.jmx -Jusers=100 -Jramp=60 -Jduration=900 -l run.jtl -e -o report
   ```

   On PowerShell, put a setting that contains dots in quotes (`"-Jjmeter.save...=true"`),
   or PowerShell splits it at the dot.
3. Properties: `host` (default `iris-citu.duckdns.org`), `users`, `ramp`, `duration`
   (seconds), `think` (milliseconds, default 3000), `term` (the search word, default
   `research`) and `accounts` (the account file, default `users.csv`).
4. Remove the test accounts afterwards through IRIS's own account deletion (ADR-051), and
   delete `users.csv`. Do not run the plan against the AI endpoints: they cost money.

## Limits

Read-only mix only; the journeys that write (submit, review, upload) and Ask IRIS are not in
it. One client, one run, nothing recorded on the server during the run.

## Concurrent-write test (NFR-R3)

`iris_concurrent_writes.jmx` is the Apache JMeter 5.6.3 plan for NFR-R3, Integrity Under
Concurrency: records stay intact when people act on them at the same time, and a save made
from a stale page is refused with 409. It is separate from `iris_load.jmx`, which only reads.
It was run on the deployed site on 11 December 2026 (result below). Run the short check first.

### What the plan does

It runs four steps in order. It makes no AI call, so it costs nothing, but it writes to the
database it is pointed at.

1. **Set up.** The first account in `users.csv` signs in and creates one draft titled
   "NFR-R3 race draft ...".
2. **Race.** `racers` threads (default 20) wait for each other, then save that same draft in
   the same instant, every one naming the revision the draft had at the start
   (`expected_details_revision`). The server must accept exactly one of them and refuse every
   other with `409 stale_edit`.
3. **Writers.** Each of the other accounts (`users`, default 29) signs in, creates its own
   draft and saves it three times, each save naming the revision the last one returned. All
   saves must succeed, and the draft must end three revisions on: none lost, none counted
   twice.
4. **Tear down.** The race draft is read again. The test fails unless there was one accepted
   save, every other save was refused with 409 `stale_edit`, none failed any other way, and
   the revision moved by exactly one. Then the race draft and every writer's draft are
   deleted.

A 409 `stale_edit` in the race counts as the expected outcome; any other answer (500, 429,
403, a timeout) is a failure.

### To run it

1. Use the same `users.csv` as the load test (`email,password`, one account per line), with
   at least 30 lines: the first is the race owner, the rest are the writers. Keep it out of
   git.
2. Run it from a machine other than the server. First a short check:

   ```
   jmeter -n -t iris_concurrent_writes.jmx -Jracers=3 -Jusers=2 -l check.jtl
   ```

   Then the test:

   ```
   jmeter -n -t iris_concurrent_writes.jmx -Jracers=20 -Jusers=29 -l r3.jtl -j r3.log
   ```

   On PowerShell, put any setting that contains a dot in quotes.
3. Properties: `host` (default `iris-citu.duckdns.org`), `racers`, `users`, `ramp` (seconds
   the writers take to start, default 10) and `accounts` (default `users.csv`).
4. Read the result: the console summary must show `Err: 0`, and `r3.log` holds one line
   starting `NFR-R3 race:` with the accepted, refused and other counts and the revision
   before and after. Expected: accepted=1, refused=racers-1, other=0, revision moved by 1.

### Result of 11 December 2026 (08:42, UTC+8)

A short check (3 racers, 2 writers) gave 25 requests and no errors. The full run (20 racers,
29 writers) gave 258 requests in 28 seconds and no errors.

- **Race:** 1 save accepted, 19 refused with 409 `stale_edit`, 0 failed any other way. The
  draft's revision moved from 0 to 1.
- **Writers:** 29 accounts each saved their own draft three times. No save was refused, and
  every draft ended three revisions on.

NFR-R3 passes for this plan. It is recorded as log L-14 in the STD (STD-NFR-R3-01, conditions
c and d).

### Things to know

- Keep `racers` at 150 or fewer. The API allows one account 180 requests a minute, and the
  race sends all its saves from one account, so a bigger race would measure that limit and
  fail with 429.
- A draft is deleted by the owner's ordinary delete, which hides it (a soft delete). If a run
  stops half way, the drafts it made are titled "NFR-R3 ..." and can be found and deleted by
  that title. The test accounts are removed afterwards through IRIS's own account deletion
  (ADR-051), as after the load test.
- The race is on saving one draft, the one concurrent act every student account may do.
  Review acts, which need office accounts, are not in this plan; they are covered one at a
  time by STD-NFR-R3.
- One client and one run. A pass shows that the lock and the 409 held in this run, not that
  no race can occur.
