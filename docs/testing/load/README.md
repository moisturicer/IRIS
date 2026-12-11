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
