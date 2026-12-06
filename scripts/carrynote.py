#!/usr/bin/env python3
"""carrynote - per-project memory for Claude Code.

One file, standard library only. Used two ways:

  carrynote.py install|uninstall|delete|check|rules|brief|done [--project DIR]   run by the /carrynote:* skills
  carrynote.py hook session-start|prompt|post-tool                              run by the plugin's hooks (JSON on stdin)

Memory is read at every session start and written only when the user runs /carrynote:save.

The plugin's hooks run in every folder but act only where <folder>/carrynote/config.json exists.
A project opts in with `install` (/carrynote:start), which creates <project>/carrynote/, adds the
write permission for it to <project>/.claude/settings.local.json and turns Claude Code's own auto
memory off there, so the project has one memory, not two. Other projects are not touched.

Hooks fail open: any error exits 0, so a bug here can never block a session.
"""
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

MEM = "carrynote"
RECORDS = "records"
ARCHIVE = "archive"
STATE_DIR = ".state"
SETTINGS = Path(".claude") / "settings.local.json"
ALLOW_RULE = f"Edit(/{MEM}/**)"
AUTO_MEMORY_KEY = "autoMemoryEnabled"     # Claude Code setting; false turns its auto memory off
AUTO_MEMORY_MARK = "auto_memory_before"   # in carrynote/config.json: what install found, so off/delete can put it back
UNSET = "unset"

# The older version of this tool was called hafiza. install moves its memory and removes its hooks.
LEGACY_MEM = "hafiza"
LEGACY_RENAMES = {"kayitlar": RECORDS, "arsiv": ARCHIVE}
LEGACY_ALLOW_RULE = f"Edit(/{LEGACY_MEM}/**)"

RECORD_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")
REQUIRED_SECTIONS = ["Goal", "Done", "Dead ends", "Left as", "Next"]
TAG_RE = re.compile(r"\[(ran|user|assumed)\]")
HOOK_OUTPUT_LIMIT = 9500  # Claude Code truncates hook output above 10,000 characters

DEFAULTS = {
    "active_token_budget": 10000,   # records above this move to archive/, oldest first
    "chars_per_token": 4,           # estimate; notes are English
    "record_max_chars": 2500,
    "state_max_chars": 3000,
}

STATE_TEMPLATE = """# State
<!-- Current snapshot of the project. Edit only the section that changed; do not rewrite the file. -->

## What this project is

## Where things stand

## In progress / next

## Open problems

## Other files
"""

DECISIONS_TEMPLATE = """# Decisions
<!-- Newest at the bottom. One block per decision:

## YYYY-MM-DD - short title
Decision: ...
Why: ...
Rejected: the alternative that was considered, and why not.

A replaced decision is not deleted: add "Superseded by: <title>" under it. -->
"""

PREFERENCES_TEMPLATE = """# Preferences
<!-- How the user wants things done in this project. One line each, with the date it was said. -->
"""


# ---------------------------------------------------------------- small helpers

def out(text):
    sys.stdout.buffer.write(text.encode("utf-8"))
    sys.stdout.buffer.flush()


def read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def write_atomic(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp{os.getpid()}")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def load_json(path, default):
    try:
        data = json.loads(read_text(path))
        return data if isinstance(data, type(default)) else default
    except ValueError:
        return default


def config(mem):
    cfg = dict(DEFAULTS)
    for key, value in load_json(mem / "config.json", {}).items():
        if key in DEFAULTS and isinstance(value, (int, float)) and value > 0:
            cfg[key] = value
    return cfg


def raw_config(mem):
    return load_json(mem / "config.json", {})


def save_config(mem, data):
    write_atomic(mem / "config.json", json.dumps(data, indent=2) + "\n")


def today():
    return dt.date.today()


def strip_comments(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()


def has_content(text):
    """True when a memory file holds more than its headings."""
    return any(line.strip() and not line.startswith("#") for line in strip_comments(text).splitlines())


class Lock:
    """Directory lock; gives up and proceeds unlocked instead of hanging a hook."""

    def __init__(self, target):
        self.dir = Path(f"{target}.lock")

    def __enter__(self):
        for _ in range(100):
            try:
                self.dir.parent.mkdir(parents=True, exist_ok=True)
                self.dir.mkdir()
                return self
            except FileExistsError:
                try:
                    if time.time() - self.dir.stat().st_mtime > 5:
                        self.dir.rmdir()
                        continue
                except OSError:
                    pass
                time.sleep(0.02)
            except OSError:
                break
        return self

    def __exit__(self, *exc):
        try:
            self.dir.rmdir()
        except OSError:
            pass


# ---------------------------------------------------------------- records

def records(mem):
    """Active records as (date, topic, path), oldest first."""
    found = []
    folder = mem / RECORDS
    if folder.is_dir():
        for path in folder.iterdir():
            match = RECORD_RE.match(path.name)
            if match and path.is_file():
                found.append((match.group(1), match.group(2), path))
    return sorted(found, key=lambda r: (r[0], r[2].name))


def summary_of(text):
    for line in text.splitlines()[:8]:
        if line.lower().startswith("summary:"):
            return line.split(":", 1)[1].strip()
    return ""


def validate_record(path, text, cfg, fresh=False, project=None):
    problems = []
    if project:
        root = str(project).lower()
        if any(form in text.lower() for form in (root.replace("\\", "/"), root.replace("/", "\\"))):
            problems.append("contains the absolute path of the project; write paths relative to the project root")
    match = RECORD_RE.match(path.name)
    if not match:
        problems.append(
            f"file name must be YYYY-MM-DD_topic-slug.md (lowercase letters, digits, hyphens), got {path.name!r}")
    else:
        try:
            date = dt.date.fromisoformat(match.group(1))
        except ValueError:
            date = None
            problems.append(f"{match.group(1)} is not a real date")
        if date and date > today() + dt.timedelta(days=1):
            problems.append(f"date {date} is in the future; today is {today()}")
        # A record created just now must carry a current date. Creation time is
        # only available on Windows and macOS; elsewhere this check is skipped.
        born = getattr(path.stat(), "st_birthtime", None) if path.exists() else None
        if fresh and date and born and time.time() - born < 300 and date < today() - dt.timedelta(days=1):
            problems.append(f"new record is dated {date} but today is {today()}")
    if not text.lstrip().startswith("# "):
        problems.append("first line must be a '# ' title")
    summary = summary_of(text)
    if not summary:
        problems.append("missing 'summary: <one line>' directly under the title")
    elif len(summary) > 200:
        problems.append(f"summary is {len(summary)} chars; keep it under 200")
    headings = {h.strip().lower() for h in re.findall(r"^##\s+(.+?)\s*$", text, flags=re.M)}
    missing = [s for s in REQUIRED_SECTIONS if s.lower() not in headings]
    if missing:
        problems.append("missing sections: " + ", ".join(f"'## {s}'" for s in missing)
                        + " (write 'None.' under one that does not apply)")
    if not TAG_RE.search(text):
        problems.append("no source tag; mark claims as [ran], [user] or [assumed]")
    if len(text) > cfg["record_max_chars"]:
        problems.append(f"record is {len(text)} chars; limit is {cfg['record_max_chars']}")
    return problems


def archive_pass(mem, cfg):
    """Move the oldest records to archive/ until the active set fits the token budget.

    The newest record of each topic always stays. Files are moved untouched.
    Returns (moved names, estimated active tokens, still over budget).
    """
    recs = records(mem)
    sizes = {path: len(read_text(path)) for _, _, path in recs}
    total = sum(sizes.values())
    budget = cfg["active_token_budget"] * cfg["chars_per_token"]
    newest = {}
    for date, topic, path in recs:
        newest[topic] = path
    moved = []
    for date, topic, path in recs:
        if total <= budget:
            break
        if newest[topic] == path:
            continue
        dest_dir = mem / ARCHIVE / date[:7]
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / path.name
        if dest.exists():
            dest = dest_dir / f"{path.stem}_{int(time.time())}.md"
        shutil.move(str(path), str(dest))
        total -= sizes[path]
        moved.append(path.name)
    return moved, int(total / cfg["chars_per_token"]), total > budget


def archive_count(mem):
    folder = mem / ARCHIVE
    return sum(1 for _ in folder.rglob("*.md")) if folder.is_dir() else 0


# ---------------------------------------------------------------- per-session state

def session_key(payload):
    sid = str(payload.get("session_id") or "unknown")
    return hashlib.sha1(sid.encode("utf-8")).hexdigest()[:16]


class SessionState:
    """dirty: files edited and not yet covered by a record.
    unlogged: files left over from an earlier version's Stop hook; reported at the next session start."""

    def __init__(self, mem, payload):
        self.path = mem / STATE_DIR / f"{session_key(payload)}.json"
        self.lock = Lock(self.path)

    def __enter__(self):
        self.lock.__enter__()
        self.data = load_json(self.path, {})
        for key in ("dirty", "unlogged"):
            if not isinstance(self.data.get(key), list):
                self.data[key] = []
        return self.data

    def __exit__(self, *exc):
        try:
            if exc[0] is None:
                self.data["updated"] = time.time()
                write_atomic(self.path, json.dumps(self.data, indent=1))
        finally:
            self.lock.__exit__()


def mark_run(mem, event):
    """Record that a hook really fired, so `check` can prove the wiring works."""
    path = mem / STATE_DIR / "_last_run.json"
    with Lock(path):
        data = load_json(path, {})
        data[event] = dt.datetime.now().isoformat(timespec="seconds")
        write_atomic(path, json.dumps(data, indent=1))


def collect_debt(mem, own_key):
    """Files edited in earlier sessions that never got a record. Clears what it reports."""
    files = []
    folder = mem / STATE_DIR
    if not folder.is_dir():
        return files
    now = time.time()
    for path in folder.glob("*.json"):
        if path.name.startswith("_") or path.stem == own_key:
            continue
        data = load_json(path, {})
        age = now - float(data.get("updated") or 0)
        pending = list(data.get("unlogged") or [])
        # A session with dirty files that went quiet ended without logging them.
        # The 10 minute margin keeps a parallel live session from being reported.
        if age > 600:
            pending += data.get("dirty") or []
        if pending:
            files += [f for f in pending if f not in files]
            data["unlogged"] = []
            if age > 600:
                data["dirty"] = []
            write_atomic(path, json.dumps(data, indent=1))
        # A finished session with nothing pending has no further use for its state file.
        if age > 30 * 86400 or (age > 86400 and not data.get("dirty")):
            path.unlink(missing_ok=True)
    return files


# ---------------------------------------------------------------- text given to the model

def reading_rules():
    return f"""## How to use this memory
You have not seen earlier sessions in this folder. carrynote/ is how you know what happened, and how the next session will know what you did.

Reading
- Memory is a hint, the code is the truth. If they disagree, trust the code and correct the memory.
- Records are listed below, not loaded. Open one when the task touches its topic; older ones are under {MEM}/{ARCHIVE}/ (search by file name or keyword).
- Read carrynote/DECISIONS.md before reopening a question that looks settled.
- carrynote/ is this project's only memory. Do not save Claude Code auto memory notes for this project, even if auto memory is on in this session."""


def record_rules(cfg):
    return f"""- One record per topic per day: {MEM}/{RECORDS}/YYYY-MM-DD_topic-slug.md. If today's record for that topic exists, update it; otherwise create it. Separate topics in one session get separate records. Reuse a topic slug from the list below when one fits.
- Record layout (all headings required; write "None." under one that does not apply):
  # YYYY-MM-DD - topic-slug
  summary: one line, under 200 chars
  ## Goal        what the user asked for, in one or two lines
  ## Done        outcomes, not steps; name the files
  ## Why         the reason behind a choice a reader would question
  ## Dead ends   what was tried and failed, and why
  ## Left as     working / broken / untested, and which of those you actually verified
  ## Next        the concrete next step
- Write what the code and git cannot show: why, what failed, what is unverified. Do not narrate steps, restate a diff, or describe what a reader sees by opening the file (signatures, names, formatting).
- Size the record to what is non-obvious. A small change with no surprises is the summary plus a few lines, and "None." is a complete answer under a heading. A record longer than the change it describes is too long.
- Each fact lives in one place. A preference goes only in carrynote/PREFERENCES.md, a decision only in carrynote/DECISIONS.md, the detail of a piece of work only in its record. carrynote/STATE.md is the map: a line or two per area saying where it stands, with no test output and no detail a record already holds.
- Write for a reader who saw none of this conversation: paths relative to the project root, absolute dates, no "the above".
- Tag by source where the source matters (results, current state, constraints): [ran] you ran it and saw the result, [user] the user told you, [assumed] not verified. Do not tag every line. Numbers carry units and conditions. Changed settings show old -> new.
- Update carrynote/STATE.md, DECISIONS.md (decision, why, rejected alternative) and PREFERENCES.md only when what they hold actually changed. In STATE.md edit just the section that changed and keep the file under {cfg['state_max_chars']} chars.
- If the same kind of data keeps coming (for example test results), give it its own file in carrynote/ and list it under "Other files" in STATE.md.
- Notes are written in English. Keep a record under {cfg['record_max_chars']} chars."""


def rules_text():
    return reading_rules() + f"""

Writing
- Do not write to carrynote/ on your own, and do not bring memory up in your replies.
- The user saves a session by running /carrynote:save.
- If the user asks you directly to save something, get the record format first by running this with the Bash tool: "{python_path()}" "{script_path()}" rules"""


def writing_rules_text(mem, cfg):
    """Printed by `rules`: the record format, for a save the user asked for in words."""
    topics = sorted({topic for _, topic, _ in records(mem)})
    return f"""[carrynote] Record format. Today is {today():%Y-%m-%d (%A)}.

{record_rules(cfg)}
- After writing, tell the user in one short line, in their language, what you saved.

Topic slugs in use: {', '.join(topics) if topics else '(none yet)'}"""


def session_start_text(project, mem, payload):
    cfg = config(mem)
    moved, tokens, over = archive_pass(mem, cfg)
    debt = collect_debt(mem, session_key(payload))
    recs = records(mem)

    head = [f"[carrynote] Project memory is active in this folder. Today is {today():%Y-%m-%d (%A)}."]
    if payload.get("source") == "compact":
        head.append("The conversation was just compacted; memory is reloaded below. "
                    "This session has not been saved in full. In your next reply tell the user, in one line, "
                    "to run /carrynote:save now, before more detail is lost.")

    warnings = []
    if debt:
        warnings.append("An earlier session changed these files and was closed without /carrynote:save, so its work "
                        "is not in memory: " + ", ".join(debt[:15])
                        + ". Say so in your first reply and offer to write the missing record from what the files show.")
    if (project / ".git").is_file():
        warnings.append("This folder is a git worktree. Memory written here stays in this copy until it is merged; "
                        "tell the user.")
    if over:
        warnings.append(f"Active records are about {tokens} tokens, over the {cfg['active_token_budget']} budget, "
                        "and only the newest record of each topic is left. Tell the user to run /carrynote:check.")
    state_raw = read_text(mem / "STATE.md")
    if len(state_raw) > cfg["state_max_chars"]:
        warnings.append(f"carrynote/STATE.md is {len(state_raw)} chars, over the {cfg['state_max_chars']} limit. "
                        "Trim outdated parts this session.")

    def block(title, path):
        body = strip_comments(read_text(mem / path))
        body = re.sub(r"^# .*\n?", "", body, count=1).strip()
        # Headings with nothing under them are template leftovers; do not spend context on them.
        body = re.sub(r"^##[^\n]*\n(?:\s*\n)*(?=##|\Z)", "", body + "\n", flags=re.M).strip()
        return f"## {title} (carrynote/{path})\n" + (body if has_content(body) else "(empty - nothing recorded yet)")

    decisions = [h for h in re.findall(r"^##\s+(.+?)\s*$", strip_comments(read_text(mem / "DECISIONS.md")), flags=re.M)]
    decisions_block = "## DECISIONS (titles only; full text in carrynote/DECISIONS.md)\n" + (
        "\n".join(f"- {d}" for d in decisions) if decisions else "(none yet)")

    lines = [f"- {path.name} - {summary_of(read_text(path)) or '(no summary)'}" for _, _, path in reversed(recs)]
    topics = sorted({topic for _, topic, _ in recs})
    tail = []
    if topics:
        tail.append("Topic slugs in use: " + ", ".join(topics))
    archived = archive_count(mem)
    if archived:
        tail.append(f"Archive: {archived} older records under {MEM}/{ARCHIVE}/.")
    if moved:
        tail.append(f"Moved to archive just now: {', '.join(moved)}")

    fixed = [
        "\n".join(head),
        "## WARNINGS\n" + "\n".join(f"- {w}" for w in warnings) if warnings else "",
        rules_text(),
        block("STATE", "STATE.md"),
        block("PREFERENCES", "PREFERENCES.md"),
        decisions_block,
    ]
    fixed_text = "\n\n".join(part for part in fixed if part)
    records_head = f"## RECORDS ({MEM}/{RECORDS}/, newest first)"
    room = HOOK_OUTPUT_LIMIT - len(fixed_text) - len(records_head) - sum(len(t) + 1 for t in tail) - 80
    shown = []
    for line in lines:
        if room - len(line) - 1 < 0:
            break
        shown.append(line)
        room -= len(line) + 1
    if len(shown) < len(lines):
        tail.insert(0, f"({len(lines) - len(shown)} more records not listed; list {MEM}/{RECORDS}/ to see them)")
    records_text = "\n".join([records_head] + (shown or ["(none yet)"]) + tail)
    return (fixed_text + "\n\n" + records_text)[:HOOK_OUTPUT_LIMIT]


# ---------------------------------------------------------------- hooks

def relative(project, file_path):
    try:
        base = os.path.normcase(os.path.abspath(project))
        full = os.path.normcase(os.path.abspath(os.path.join(project, file_path)))
        if os.path.commonpath([base, full]) != base:
            return None
        return Path(os.path.relpath(os.path.abspath(os.path.join(project, file_path)), project)).as_posix()
    except (ValueError, OSError):
        return None


def hook_session_start(project, mem, payload):
    out(session_start_text(project, mem, payload))


def hook_prompt(project, mem, payload):
    """A message containing [nolog] keeps the files edited in that turn off the unsaved-files list."""
    prompt = str(payload.get("prompt") or "")
    with SessionState(mem, payload) as state:
        state["nolog"] = "[nolog]" in prompt.lower()


def hook_post_tool(project, mem, payload):
    tool_input = payload.get("tool_input") or {}
    file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
    rel = relative(project, file_path) if file_path else None
    if not rel:
        return
    parts = rel.split("/")
    if parts[0] == ".claude":
        return
    if parts[0] != MEM:
        with SessionState(mem, payload) as state:
            if not state.get("nolog") and rel not in state["dirty"]:
                state["dirty"] = (state["dirty"] + [rel])[-30:]
        return
    if len(parts) > 1 and parts[1] in (ARCHIVE, STATE_DIR):
        return

    cfg = config(mem)
    feedback = ""
    is_record = len(parts) == 3 and parts[1] == RECORDS and rel.endswith(".md")
    if is_record:
        path = project / rel
        problems = validate_record(path, read_text(path), cfg, fresh=True, project=project)
        if problems:
            out(json.dumps({"decision": "block", "reason": (
                f"[carrynote] {rel} does not follow the record format. Fix it now:\n- " + "\n- ".join(problems))}))
            return
    elif rel == f"{MEM}/STATE.md":
        size = len(read_text(project / rel))
        if size > cfg["state_max_chars"]:
            feedback = (f"[carrynote] carrynote/STATE.md is now {size} chars, over the {cfg['state_max_chars']} limit. "
                        "Remove outdated parts; the detail already lives in the records.")
    if is_record:
        with SessionState(mem, payload) as state:
            state["dirty"] = []
            state["unlogged"] = []
    if feedback:
        out(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": feedback}}))


HOOKS = {
    "session-start": hook_session_start,
    "prompt": hook_prompt,
    "post-tool": hook_post_tool,
}


def start_dirs(payload):
    for start in (os.environ.get("CLAUDE_PROJECT_DIR"), payload.get("cwd"), os.getcwd()):
        if start:
            yield Path(start)


def find_project(payload):
    """The nearest folder, from cwd upward, that holds carrynote/config.json.

    A folder turned off with /carrynote:off ends the search: its memory is not loaded.
    """
    for here in start_dirs(payload):
        for folder in [here, *here.parents]:
            if (folder / MEM / "config.json").is_file():
                return None if raw_config(folder / MEM).get("off") else folder
    return None


def find_legacy(payload):
    """A folder whose memory is still in the older hafiza/ layout, with that version's hooks active."""
    for here in start_dirs(payload):
        for folder in [here, *here.parents]:
            if (folder / LEGACY_MEM / "config.json").is_file():
                return folder if has_legacy_hooks(load_json(folder / SETTINGS, {})) else None
    return None


def run_hook(event):
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        payload = json.loads(raw) if raw.strip() else {}
        if not isinstance(payload, dict):
            payload = {}
        project = find_project(payload)
        if not project:
            if event == "session-start":
                legacy = find_legacy(payload)
                if legacy:
                    out(f"[carrynote] This folder keeps project memory from the older hafiza version in {LEGACY_MEM}/. "
                        "In your first reply tell the user, in one line, to run /carrynote:start to move it to "
                        f"{MEM}/; no record is lost.")
            return
        mem = project / MEM
        mark_run(mem, event)
        HOOKS[event](project, mem, payload)
    except Exception:  # fail open, see module docstring
        pass


# ---------------------------------------------------------------- start / off / delete / check

def script_path():
    return Path(__file__).resolve().as_posix()


def python_path():
    return Path(sys.executable).as_posix()


def is_legacy_handler(handler):
    """A hook the older hafiza version wrote into a project's settings (it ran .../hafiza.py)."""
    if not isinstance(handler, dict):
        return False
    parts = [handler.get("command")] + list(handler.get("args") or [])
    return any(str(p).replace("\\", "/").strip('"').endswith("/hafiza.py") for p in parts if p)


def has_legacy_hooks(settings):
    hooks = settings.get("hooks") if isinstance(settings, dict) else None
    if not isinstance(hooks, dict):
        return False
    return any(is_legacy_handler(h)
               for groups in hooks.values() if isinstance(groups, list)
               for group in groups if isinstance(group, dict)
               for h in (group.get("hooks") or []))


def strip_ours(settings):
    """Remove the older version's hooks and both versions' write permission. Other settings are kept."""
    hooks = settings.get("hooks")
    if isinstance(hooks, dict):
        for event in list(hooks):
            groups = []
            for group in hooks[event] if isinstance(hooks[event], list) else []:
                if isinstance(group, dict) and isinstance(group.get("hooks"), list):
                    kept = [h for h in group["hooks"] if not is_legacy_handler(h)]
                    if not kept:
                        continue
                    group = {**group, "hooks": kept}
                groups.append(group)
            if groups:
                hooks[event] = groups
            else:
                del hooks[event]
        if not hooks:
            del settings["hooks"]
    perms = settings.get("permissions")
    if isinstance(perms, dict) and isinstance(perms.get("allow"), list):
        perms["allow"] = [r for r in perms["allow"] if r not in (ALLOW_RULE, LEGACY_ALLOW_RULE)]
        if not perms["allow"]:
            del perms["allow"]
        if not perms:
            del settings["permissions"]
    return settings


def load_settings(project):
    path = project / SETTINGS
    if not path.exists():
        return {}
    try:
        data = json.loads(read_text(path))
    except ValueError as err:
        raise SystemExit(f"FAIL: {path} is not valid JSON ({err}). Fix it by hand; nothing was changed.")
    if not isinstance(data, dict):
        raise SystemExit(f"FAIL: {path} is not a JSON object. Nothing was changed.")
    return data


def write_settings(project, settings):
    path = project / SETTINGS
    if settings:
        write_atomic(path, json.dumps(settings, indent=2) + "\n")
    elif path.exists():
        path.unlink()


def turn_auto_memory_off(mem, settings):
    """Set autoMemoryEnabled to false in the project's local settings.

    The value found there the first time is kept in carrynote/config.json, so off and delete can put it back.
    Returns True when the setting was changed, False when it was already off.
    """
    current = settings.get(AUTO_MEMORY_KEY, UNSET)
    if current is False:
        return False
    data = raw_config(mem)
    if AUTO_MEMORY_MARK not in data:
        data[AUTO_MEMORY_MARK] = current
        save_config(mem, data)
    settings[AUTO_MEMORY_KEY] = False
    return True


def restore_auto_memory(mem, settings):
    """Undo turn_auto_memory_off, if start changed the setting and it still holds the value start wrote."""
    data = raw_config(mem)
    if AUTO_MEMORY_MARK not in data:
        return False
    before = data.pop(AUTO_MEMORY_MARK)
    save_config(mem, data)
    if settings.get(AUTO_MEMORY_KEY, UNSET) is not False:
        return False  # changed by hand since; leave it
    if before == UNSET:
        settings.pop(AUTO_MEMORY_KEY, None)
    else:
        settings[AUTO_MEMORY_KEY] = before
    return True


def migrate_legacy(project):
    """Move memory of the older hafiza version (hafiza/, kayitlar/, arsiv/) to carrynote/. Returns a note."""
    old, new = project / LEGACY_MEM, project / MEM
    if not (old / "config.json").is_file():
        return ""
    if new.exists():
        return (f"- {LEGACY_MEM}/ (older version) was left as is because {MEM}/ already exists; "
                "move its records over by hand if you still need them.\n")
    try:
        os.replace(old, new)
        for before, after in LEGACY_RENAMES.items():
            if (new / before).is_dir() and not (new / after).exists():
                os.replace(new / before, new / after)
    except OSError as err:
        raise SystemExit(f"FAIL: could not move {old} to {new} ({err}). Close other sessions in this folder "
                         "and run /carrynote:start again. Nothing was deleted.")
    return (f"- moved the older memory from {LEGACY_MEM}/ to {MEM}/ "
            f"(kayitlar/ -> {RECORDS}/, arsiv/ -> {ARCHIVE}/); no record was changed.\n")


def cmd_install(project, force):
    if not project.is_dir():
        raise SystemExit(f"FAIL: {project} is not a folder.")
    home = Path.home().resolve()
    resolved = project.resolve()
    if resolved == home or (home / ".claude") in [resolved, *resolved.parents]:
        raise SystemExit("FAIL: refusing to install into the home folder or ~/.claude.")
    if "scratch-workspaces" in resolved.parts and not force:
        raise SystemExit("FAIL: this is a temporary session folder (no project folder was chosen), "
                         "so memory written here would be deleted with the session. Nothing was changed.")
    settings = load_settings(project)  # fails before anything moves if the file is broken
    migrated = migrate_legacy(project)
    mem = project / MEM
    existed = (mem / "config.json").is_file()
    for folder in (mem / RECORDS, mem / ARCHIVE, mem / STATE_DIR):
        folder.mkdir(parents=True, exist_ok=True)
    created = []
    for name, text in (("STATE.md", STATE_TEMPLATE), ("DECISIONS.md", DECISIONS_TEMPLATE),
                       ("PREFERENCES.md", PREFERENCES_TEMPLATE),
                       ("config.json", json.dumps(DEFAULTS, indent=2) + "\n"),
                       (".gitignore", f"{STATE_DIR}/\n")):
        if not (mem / name).exists():
            write_atomic(mem / name, text)
            created.append(name)

    legacy_hooks = has_legacy_hooks(settings)
    settings = strip_ours(settings)
    allow = settings.setdefault("permissions", {}).setdefault("allow", [])
    if ALLOW_RULE not in allow:
        allow.append(ALLOW_RULE)
    changed = turn_auto_memory_off(mem, settings)
    write_settings(project, settings)

    # Keys from older versions (automatic mode) and the off switch mean nothing after start.
    data = raw_config(mem)
    stale = [key for key in ("mode", "remind_after_prompts", "off") if key in data]
    if stale:
        for key in stale:
            data.pop(key)
        save_config(mem, data)

    auto_memory = ("turned off for this project. It takes effect from the next session; in this session, "
                   "save nothing to auto memory." if changed else "already off for this project.")
    out(f"OK: memory is {'on' if existed else 'installed'} in {mem}\n"
        + migrated +
        f"- files created: {', '.join(created) if created else 'none (existing memory kept as is)'}\n"
        f"- existing records: {len(records(mem))} active, {archive_count(mem)} archived\n"
        f"- the write permission for {MEM}/ is in {project / SETTINGS}\n"
        + ("- removed the hooks the older hafiza version had written into that file; "
           "the plugin's own hooks take over.\n" if legacy_hooks else "") +
        f"- Claude Code auto memory ({AUTO_MEMORY_KEY}): {auto_memory}\n"
        "- memory is read at every session start from the next session on; "
        "nothing is written until the user runs /carrynote:save.\n")


def require_installed(project):
    mem = project / MEM
    if not (mem / "config.json").is_file():
        raise SystemExit(f"FAIL: memory is not installed in {project}. Run /carrynote:start first.")
    return mem


def cmd_brief(project, session):
    """Instructions for /carrynote:save: save the whole session in one go."""
    mem = require_installed(project)
    cfg = config(mem)
    with SessionState(mem, {"session_id": session}) as state:
        edited = sorted(set(state["dirty"] + state["unlogged"]))
    topics = sorted({topic for _, topic, _ in records(mem)})
    done_cmd = f'"{python_path()}" "{script_path()}" done --project "{project.as_posix()}" --session "{session}"'
    out(f"""[carrynote] Save this session to memory now. Today is {today():%Y-%m-%d (%A)}.

1. Go over the whole conversation and list what happened: pieces of work, decisions, results the user reported, approaches that failed, preferences the user stated.
2. Drop what the next session does not need: trivial edits, questions that were answered and are finished, anything fully visible in the code. Saving nothing is a valid outcome.
3. Group what is left by topic and write one record per topic in {MEM}/{RECORDS}/. If today's record for a topic exists, update it instead of adding a second one.
4. Update {MEM}/STATE.md, DECISIONS.md and PREFERENCES.md where what they hold changed.
5. With the Bash tool, run this so the next session is not told this one went unsaved:
   {done_cmd}
6. Tell the user, briefly and in their language: each record you wrote with a one-line description, which of the other files you changed, and one line listing what you left out, so they can ask for it to be added.

If this conversation was compacted earlier, say so: detail from before the compaction may be missing from the records.

Files the tracker saw edited in this session and not yet covered by a record: {', '.join(edited) if edited else '(none)'}
Topic slugs in use: {', '.join(topics) if topics else '(none yet)'}

Record rules:
{record_rules(cfg)}
""")


def cmd_done(project, session):
    mem = require_installed(project)
    with SessionState(mem, {"session_id": session}) as state:
        state["dirty"] = []
        state["unlogged"] = []
    out("OK: this session is marked as saved.\n")


def release_settings(project, mem):
    """Shared by off and delete: drop the write permission and old hooks, put auto memory back."""
    settings = strip_ours(load_settings(project))
    restored = restore_auto_memory(mem, settings)
    write_settings(project, settings)
    return (f"- Claude Code auto memory ({AUTO_MEMORY_KEY}) is back to what it was before /carrynote:start.\n"
            if restored else "")


def cmd_uninstall(project):
    mem = require_installed(project)
    note = release_settings(project, mem)
    data = raw_config(mem)
    data["off"] = True
    save_config(mem, data)
    out(f"OK: memory is off in {project}. New sessions there neither read nor track it.\n"
        + note +
        f"- the files in {mem} were not touched; /carrynote:start turns memory back on.\n"
        "- a session already open keeps what it loaded at its start.\n")


def remove_tree(path):
    def retry(func, target, _exc):
        os.chmod(target, 0o700)  # read-only files (for example from git) block deletion on Windows
        func(target)
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=retry)
    else:
        shutil.rmtree(path, onerror=retry)


def cmd_delete(project, confirmed):
    mem = require_installed(project)
    files = sum(1 for p in mem.rglob("*") if p.is_file())
    summary = (f"{mem}: {len(records(mem))} active records, {archive_count(mem)} archived, "
               f"{files} files in all, including STATE.md, DECISIONS.md and PREFERENCES.md")
    if not confirmed:
        out(f"CONFIRM: this would permanently delete {summary}. It cannot be undone.\n"
            "Nothing was deleted. Ask the user to confirm in words; only then run this command again with --confirm.\n")
        return
    note = release_settings(project, mem)
    try:
        remove_tree(mem)
    except OSError as err:
        raise SystemExit(f"FAIL: could not delete {mem} completely ({err}). Close other sessions in this folder "
                         "and run /carrynote:delete again. The write permission was already removed.")
    out(f"OK: deleted {summary}.\n" + note +
        "- /carrynote:start sets up a new, empty memory here.\n")


def cmd_check(project):
    mem = project / MEM
    lines = []

    def report(level, text):
        lines.append(f"{level}: {text}")

    if not (mem / "config.json").is_file():
        if (project / LEGACY_MEM / "config.json").is_file():
            out(f"FAIL: this folder has memory from the older hafiza version in {LEGACY_MEM}/. "
                "Run /carrynote:start to move it; no record is lost.\n")
        else:
            out(f"FAIL: memory is not installed in {project} (no {MEM}/config.json). Run /carrynote:start first.\n")
        return
    cfg = config(mem)
    data = raw_config(mem)
    if data.get("off"):
        report("WARN", "memory is turned off in this folder (/carrynote:off); /carrynote:start turns it back on")

    try:
        settings = load_json(project / SETTINGS, {})
        if has_legacy_hooks(settings):
            report("WARN", "hooks from the older hafiza version are still in "
                           f"{SETTINGS.as_posix()}; run /carrynote:start to remove them")
        if settings.get(AUTO_MEMORY_KEY, UNSET) is False:
            report("OK", "Claude Code auto memory is off in this project")
        else:
            value = settings.get(AUTO_MEMORY_KEY, UNSET)
            report("WARN", f"Claude Code auto memory is not turned off here ({AUTO_MEMORY_KEY} is "
                           f"{'not set' if value == UNSET else json.dumps(value)} in {SETTINGS.as_posix()}); "
                           "run /carrynote:start to turn it off")
        allow = (settings.get("permissions") or {}).get("allow") or []
        report("OK" if ALLOW_RULE in allow else "WARN",
               f"write permission {ALLOW_RULE} " + ("present" if ALLOW_RULE in allow else "missing: every memory write will ask"))
    except Exception as err:
        report("FAIL", f"could not read {SETTINGS.as_posix()}: {err}")

    runs = load_json(mem / STATE_DIR / "_last_run.json", {})
    for event in HOOKS:
        if event in runs:
            report("OK", f"hook '{event}' last fired {runs[event]}")
        else:
            report("WARN", f"hook '{event}' has not fired in this folder yet. Normal right after /carrynote:start; "
                           "if a new session was opened since, the plugin's hooks are not running (README: Requirements)")

    for name in ("STATE.md", "DECISIONS.md", "PREFERENCES.md"):
        if not (mem / name).is_file():
            report("FAIL", f"{MEM}/{name} is missing")
    state_size = len(read_text(mem / "STATE.md"))
    report("OK" if state_size <= cfg["state_max_chars"] else "WARN",
           f"STATE.md is {state_size} of {cfg['state_max_chars']} chars")

    recs = records(mem)
    chars = sum(len(read_text(p)) for _, _, p in recs)
    tokens = int(chars / cfg["chars_per_token"])
    over = tokens > cfg["active_token_budget"]
    report("WARN" if over else "OK",
           f"{len(recs)} active records, about {tokens} of {cfg['active_token_budget']} tokens; "
           f"{archive_count(mem)} archived")
    if recs:
        report("OK", f"newest record: {recs[-1][2].name}")
    if over:
        newest = {}
        for date, topic, path in recs:
            newest[topic] = (date, path.name)
        oldest = sorted(newest.values())[:8]
        report("WARN", "over budget and only the newest record of each topic is left. Oldest topics: "
               + ", ".join(name for _, name in oldest)
               + f". Move the ones no longer needed into {MEM}/{ARCHIVE}/ or raise active_token_budget in {MEM}/config.json.")
    stray = [p.name for p in (mem / RECORDS).iterdir() if p.is_file() and not RECORD_RE.match(p.name)] \
        if (mem / RECORDS).is_dir() else []
    if stray:
        report("WARN", f"files in {RECORDS}/ with a wrong name (ignored by the system): {', '.join(stray[:10])}")
    checked = [(p.name, validate_record(p, read_text(p), cfg, project=project)) for _, _, p in recs]
    bad = [f"{name} ({'; '.join(problems)})" for name, problems in checked if problems]
    if bad:
        report("WARN", "records that break the format: " + " | ".join(bad[:5]))

    pending = []
    for path in (mem / STATE_DIR).glob("*.json"):
        if not path.name.startswith("_"):
            state = load_json(path, {})
            pending += (state.get("unlogged") or []) + (state.get("dirty") or [])
    if pending:
        report("OK", "edited files with no record yet (saved by the next /carrynote:save): "
               + ", ".join(sorted(set(pending))[:15]))
    if (project / LEGACY_MEM).is_dir():
        report("WARN", f"an older {LEGACY_MEM}/ folder is still here next to {MEM}/; it is not read")
    if (project / ".git").is_file():
        report("WARN", "this folder is a git worktree; memory written here stays in this copy until merged")

    out("\n".join(lines) + "\n")


def main(argv):
    if argv and argv[0] == "hook":
        # A hook must never fail a session: unknown or retired events exit 0 and print nothing.
        if len(argv) >= 2 and argv[1] in HOOKS:
            run_hook(argv[1])
        return 0
    commands = ("install", "uninstall", "delete", "check", "rules", "brief", "done")
    if not argv or argv[0] not in commands:
        out(__doc__)
        return 2

    def option(name):
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None

    project = Path(os.path.abspath(option("--project") or Path.cwd()))
    if argv[0] == "install":
        cmd_install(project, "--force" in argv)
    elif argv[0] == "brief":
        cmd_brief(project, option("--session") or "unknown")
    elif argv[0] == "done":
        cmd_done(project, option("--session") or "unknown")
    elif argv[0] == "uninstall":
        cmd_uninstall(project)
    elif argv[0] == "delete":
        cmd_delete(project, "--confirm" in argv)
    elif argv[0] == "check":
        cmd_check(project)
    else:
        out(writing_rules_text(project / MEM, config(project / MEM)) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
