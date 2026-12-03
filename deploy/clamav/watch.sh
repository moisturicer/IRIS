#!/bin/sh
# The ClamAV container's entrypoint in production (ADR-074 decisions 7-9, IR-1363).
#
# Why: the image's /init starts freshclam and clamd in the background and ends in
# `exec tail -f /dev/null`, so the container outlives clamd. Docker restarts a
# container only when its main process exits, and an unhealthy health check
# restarts nothing: a dead clamd stayed dead, and every upload was refused
# (decision 3) until someone restarted it by hand.
#
# What: run the image's own /init unchanged (setup, first download, freshclam,
# clamd, in the image's order), watch clamd, and exit when it is gone or stops
# answering. The container then ends and `restart: unless-stopped` starts it again.
#
#   * clamd gone, after it has answered once: exit at once.
#   * clamd gone (even one that exited before it was seen), or /init failed,
#     before it ever answered: wait FAIL_PAUSE first,
#     so a scanner that fails every start doesn't reload its signatures nonstop.
#   * No PONG for SILENT_LIMIT after the last one, or for FIRST_LIMIT after clamd
#     started without ever answering: exit. A reload with
#     ConcurrentDatabaseReload=no leaves PING unanswered for a while (53 s measured
#     during ten 49 MB scans), so the limit is far above that.
#   * freshclam gone: log it, then hourly. Scanning carries on (decision 9).
#
# Run under tini, as the image's /init is, so signals and zombies still work:
#   entrypoint: ["/sbin/tini", "--", "/bin/sh", "/iris/watch.sh"]
# The limits below are ADR-074's; the variables exist so tests can shorten them.
# POSIX sh: the image is Alpine (BusyBox).

set -u

PING_EVERY="${IRIS_CLAMAV_PING_EVERY:-10}"
SILENT_LIMIT="${IRIS_CLAMAV_SILENT_LIMIT:-300}"
FIRST_LIMIT="${IRIS_CLAMAV_FIRST_LIMIT:-600}"
FAIL_PAUSE="${IRIS_CLAMAV_FAIL_PAUSE:-60}"
FRESHCLAM_REPEAT="${IRIS_CLAMAV_FRESHCLAM_REPEAT:-3600}"

say() { echo "IRIS scanner watch: $*"; }

# A process by this name exists and isn't a zombie. The image's clamd and
# freshclam are children of /init's `tail`, which never reaps them, so a dead
# clamd stays in the table as a zombie: a plain name lookup would still find it.
alive() {
    for dir in /proc/[0-9]*; do
        [ "$(cat "$dir/comm" 2>/dev/null)" = "$1" ] || continue
        state="$(sed -n 's/^State:[[:space:]]*\([A-Za-z]\).*/\1/p' "$dir/status" 2>/dev/null)"
        [ -n "$state" ] && [ "$state" != Z ] && return 0
    done
    return 1
}

# Our own child still running (an exited child stays a zombie until waited for).
running() {
    state="$(sed -n 's/^State:[[:space:]]*\([A-Za-z]\).*/\1/p' "/proc/$1/status" 2>/dev/null)"
    [ -n "$state" ] && [ "$state" != Z ]
}

# clamd was started and has already exited, before this script could see it.
# A config error ends clamd within milliseconds, faster than any poll, and /init
# then waits CLAMD_STARTUP_TIMEOUT for a socket that will never appear. /init
# starts the freshclam daemon and then clamd straight after, and ends by exec'ing
# `tail`; so a freshclam daemon, /init not yet `tail`, and no clamd means clamd
# died while starting. (A first download runs freshclam without --daemon.)
clamd_died_starting() {
    [ "$(cat "/proc/$init_pid/comm" 2>/dev/null)" = sh ] || return 1
    alive clamd && return 1
    for dir in /proc/[0-9]*; do
        [ "$(cat "$dir/comm" 2>/dev/null)" = freshclam ] || continue
        tr '\0' ' ' < "$dir/cmdline" 2>/dev/null | grep -q -- '--daemon' && return 0
    done
    return 1
}

answers() { [ "$(echo PING | timeout 5 nc localhost 3310 2>/dev/null)" = PONG ]; }

# A sleep the TERM trap can interrupt, so `docker stop` doesn't wait it out.
pause() { sleep "$1" & wait $!; }

give_up() {
    say "$1"
    if [ "$answered" = no ]; then
        say "clamd never answered since this start; waiting ${FAIL_PAUSE}s before the container ends"
        pause "$FAIL_PAUSE"
    fi
    say "ending the container so Docker restarts it (restart: unless-stopped)"
    exit 1
}

trap 'say "stopping"; exit 0' TERM INT

/bin/sh /init &
init_pid=$!
say "started /init (pid $init_pid); limits: ${SILENT_LIMIT}s without an answer, ${FIRST_LIMIT}s to first answer"

answered=no
died_starting=0
clamd_since=""
last_answer=0
freshclam_seen=no
freshclam_logged=0

while :; do
    pause "$PING_EVERY"
    now="$(date +%s)"

    if ! running "$init_pid"; then
        wait "$init_pid"
        give_up "/init exited with status $?"
    fi

    if alive clamd; then
        [ -n "$clamd_since" ] || clamd_since="$now"
    elif [ -n "$clamd_since" ]; then
        give_up "clamd has stopped"
    fi

    # Twice in a row: the gap between /init starting freshclam and clamd is milliseconds.
    if [ -z "$clamd_since" ] && clamd_died_starting; then
        died_starting=$((died_starting + 1))
        [ "$died_starting" -ge 2 ] && give_up "clamd exited while starting (its log is above)"
    else
        died_starting=0
    fi

    if answers; then
        [ "$answered" = yes ] || say "clamd answered PING"
        answered=yes
        last_answer="$now"
    elif [ "$answered" = yes ] && [ $((now - last_answer)) -ge "$SILENT_LIMIT" ]; then
        give_up "clamd hasn't answered PING for $((now - last_answer))s"
    elif [ "$answered" = no ] && [ -n "$clamd_since" ] && [ $((now - clamd_since)) -ge "$FIRST_LIMIT" ]; then
        give_up "clamd started ${FIRST_LIMIT}s ago and has never answered PING"
    fi

    if alive freshclam; then
        freshclam_seen=yes
        freshclam_logged=0
    elif [ "$freshclam_seen" = yes ] && [ $((now - freshclam_logged)) -ge "$FRESHCLAM_REPEAT" ]; then
        say "freshclam has stopped: signatures are no longer updated, scanning continues (restart the container to start it again)"
        freshclam_logged="$now"
    fi
done
