#!/usr/bin/env bash
# Runs carrynote.py with the first Python 3 that works. The plugin's hooks and skills call this.
#
#   bash carrynote.sh hook <event>      from hooks/hooks.json, hook input as JSON on stdin
#   bash carrynote.sh <command> ...     from the skills (install, check, brief, ...)
#
# A hook must never fail a session: if no Python is found, a hook call exits 0 with a note on stderr.

export PYTHONUTF8=1  # Windows Python would otherwise read and write files as cp1252

here="${BASH_SOURCE[0]%[/\\]*}"
script="$here/carrynote.py"
# Git Bash can hand over /c/... paths; a Windows Python reads those as \c\... on the current drive.
case "$script" in
    /[A-Za-z]/*) script="${script:1:1}:${script:2}" ;;
esac

is_hook=""
input=""
if [ "${1:-}" = "hook" ]; then
    is_hook=1
    input="$(cat)"
fi

for cmd in python3 python "py -3"; do
    # shellcheck disable=SC2086
    command -v ${cmd%% *} >/dev/null 2>&1 || continue
    # stdout goes straight through; stderr is held back, so that the complaint of a name that is not
    # a Python (the Windows Store placeholder prints "Python was not found ...") is never shown.
    if [ -n "$is_hook" ]; then
        # shellcheck disable=SC2086
        err="$( { printf '%s' "$input" | $cmd "$script" "$@"; } 2>&1 1>&3 3>&- )"
    else
        # shellcheck disable=SC2086
        err="$( { $cmd "$script" "$@"; } 2>&1 1>&3 3>&- )"
    fi 3>&1
    rc=$?
    # 127: not found. 9009 (49 in bash): the Windows Store placeholder, which is not a Python.
    case "$rc" in
        127|49|9009) continue ;;
    esac
    [ -z "$err" ] || printf '%s\n' "$err" >&2
    [ -n "$is_hook" ] && exit 0
    exit "$rc"
done

if [ -n "$is_hook" ]; then
    echo "carrynote: no Python 3 found, so project memory was skipped. Install Python 3 (python.org on Windows)." >&2
    exit 0
fi
echo "FAIL: no Python 3 found. Install Python 3 (on Windows from python.org, with \"Add python.exe to PATH\"), then try again."
exit 1
