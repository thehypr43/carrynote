# carrynote

Per-project memory for Claude Code. Turn it on in a project folder, and every new session in that folder starts knowing where the last one left off: what the project is, where things stand, which decisions were made and why, what was tried and failed, and what comes next.

- **Off until you turn it on.** The plugin does nothing in a folder until you run `/carrynote:start` there. Your other projects are not touched.
- **Everything stays in the project.** Notes are plain markdown files in a `carrynote/` folder. Open them, edit them, commit them with your code.
- **You decide when to save.** Nothing is written until you run `/carrynote:save`.
- **One memory, not two.** In a folder where carrynote is on, Claude Code's own auto memory is turned off, so the two never hold different versions of the same fact.
- **No extra services.** No background process, database, API key or second model. One Python file and Claude Code's hooks. Nothing is sent anywhere.

## Install

**From the Claude app:** open **Customize > Plugins** (in the desktop app: **Plugins** in the sidebar), choose **Add > Add marketplace**, enter `thehypr43/carrynote`, and install **carrynote**. Turn on **Sync automatically** to get updates. Then open a new session in the Code tab.

**From a terminal:**

```sh
claude plugin marketplace add thehypr43/carrynote
claude plugin install carrynote@carrynote
```

### Requirements

- Python 3 on your PATH. On Windows, install it from python.org with "Add python.exe to PATH" ticked; the Microsoft Store placeholder is not enough.
- `bash`. It comes with Git on Windows (Git for Windows), and with macOS and Linux.

Tested on Windows with the desktop app (Code tab). macOS and Linux are not tested yet.

## Commands

| Command | What it does |
| :- | :- |
| `/carrynote:start` | Sets up memory in the current project folder and turns Claude Code's auto memory off there. Run it again in a folder that has memory to refresh the setup; records are kept. |
| `/carrynote:save` | Saves what happened in this session. Run it at the end of a session. Text after it steers what to save: `/carrynote:save only the camera part`. |
| `/carrynote:off` | Turns memory off in this folder and puts the auto memory setting back. The `carrynote/` folder is kept. |
| `/carrynote:check` | Health check: hooks, auto memory setting, files, record count, problems. |
| `/carrynote:delete` | Permanently deletes this folder's memory. It shows what would be deleted and asks you to confirm first. |

1. Open a session in your project folder.
2. Run `/carrynote:start`.
3. From the next session on, memory loads by itself.
4. At the end of a session, run `/carrynote:save`.

If a long session gets compacted (older messages are summarized when the context fills up), early detail may not make it into the records. When that happens Claude reminds you to run `/carrynote:save`; on long work, saving once in the middle is safer.

Put `[nolog]` in a message to keep the files edited in that turn off the "not saved yet" list.

## How it works

**Reading.** At session start a hook gives Claude the project state, your preferences, the decision titles and the list of records. Claude knows where the project stands before it answers your first message. Full records are opened only when the task touches them.

**Saving.** `/carrynote:save` makes Claude go over the whole session, drop what the next session does not need, split the rest by topic and write it down. It then tells you what it saved and what it left out. Claude never writes memory on its own.

**Unsaved sessions.** Edited files are noted quietly. If you close a session without saving, the next one starts with "these files changed last time but were not saved".

**One record per topic.** Four different pieces of work in one session make four records. The file name gives the date and topic: `2026-10-09_login-fix.md`.

**Archive.** When active records pass the size budget (about 10,000 tokens by default), the oldest move to `carrynote/archive/` untouched. The newest record of each topic always stays active. The archive is not loaded; Claude searches it when needed.

**Auto memory.** Claude Code's auto memory keeps its own notes outside the project, on one machine only. With both on, the same facts end up in two places and drift apart. So `/carrynote:start` writes `"autoMemoryEnabled": false` to the project's `.claude/settings.local.json`. It takes effect from the next session; in the session where you run start, Claude is told not to write auto memory. `/carrynote:off` and `/carrynote:delete` put the setting back to what it was. Your other projects keep their own setting.

### Files

```
project/
├── .claude/settings.local.json   write permission for carrynote/, auto memory off
└── carrynote/
    ├── STATE.md         where the project stands now
    ├── DECISIONS.md     decisions, why, and the rejected alternative
    ├── PREFERENCES.md   how you want things done in this project
    ├── config.json      limits
    ├── records/         dated work records, one per topic
    └── archive/         older records, by month
```

### A record

```markdown
# 2026-10-09 - login-fix
summary: Login now survives a page refresh; token refresh is still untested.

## Goal
## Done
## Why
## Dead ends
## Left as
## Next
```

Notes are written in English (fewer tokens). Claude marks where a claim comes from: `[ran]` it ran it and saw the result, `[user]` you said so, `[assumed]` not verified. A hook rejects a record that breaks the format.

## Settings

`carrynote/config.json`:

| Setting | Default | Meaning |
| :- | :- | :- |
| `active_token_budget` | 10000 | Size budget for active records. Above it the oldest move to the archive. |
| `chars_per_token` | 4 | Characters per token, for the estimate. |
| `record_max_chars` | 2500 | Largest size of one record. |
| `state_max_chars` | 3000 | Largest size of `STATE.md`. |

Two keys are written by the commands; leave them alone: `auto_memory_before` (the auto memory setting before start, so off and delete can put it back) and `off` (set by `/carrynote:off`).

## Known limits

- The hook checks a record's **format**, not whether it is **true**. If Claude writes something wrong, correct it.
- Only files Claude edits with its own edit tools are tracked. Files changed by commands it runs, or by you, are not.
- A session you do not save with `/carrynote:save` is not recorded. The next session knows which files changed, not why.
- In a git worktree, memory written there stays in that copy until it is merged. The hook says so at session start.
- The plugin's hooks run in every session but return at once in folders without carrynote.

## Moving from hafiza

carrynote used to be called hafiza and was installed as personal skills (`/hafiza-baslat`, `/hafiza-manuel`, ...). To move a project over, in this order:

1. Install the carrynote plugin.
2. In each project that used hafiza, run `/carrynote:start` once. It moves `hafiza/` to `carrynote/` (`kayitlar/` to `records/`, `arsiv/` to `archive/`) without changing any record, and removes the hooks hafiza had written into `.claude/settings.local.json`.
3. Only then delete the old skills: the folders starting with `hafiza` under `~/.claude/skills/`.

Deleting the old skills first leaves hooks in your projects that point at a missing file, and Claude Code can block your messages there until you run step 2.

## Remove

To turn memory off in one project, run `/carrynote:off` there; `/carrynote:delete` also deletes its files. To remove the plugin, uninstall it from **Customize > Plugins** or with `claude plugin uninstall carrynote`.

## License

[MIT](LICENSE)
