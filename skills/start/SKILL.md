---
name: start
description: Set up carrynote project memory in this folder and turn Claude Code's auto memory off here. Also moves memory from the older hafiza version and turns memory back on after /carrynote:off.
disable-model-invocation: true
allowed-tools: Bash(bash *carrynote.sh*)
---

Set up project memory for the folder this session works in. Running it again in a folder that already has memory keeps every record and only refreshes the setup.

1. With the Bash tool (not PowerShell), run exactly this and read its output:

   ```
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/carrynote.sh" install --project "${CLAUDE_PROJECT_DIR}"
   ```

2. If the output starts with `FAIL`, tell the user what it says and stop. Change nothing else.

3. If it starts with `OK`, tell the user in a few lines, in their language:
   - memory lives in `carrynote/` inside this folder, as plain markdown files,
   - every new session reads it on its own, and nothing is written until they run `/carrynote:save`,
   - Claude Code's auto memory is off in this folder, as the output says, so the project has one memory,
   - if the output says older memory was moved or older hooks were removed, say so,
   - `/carrynote:check` checks the setup.

Do not fill `carrynote/STATE.md` by scanning the project. Memory starts empty and fills as work is saved. Write nothing to `carrynote/` in this session unless the user runs `/carrynote:save` or asks you to save something.

Auto memory may still be on in this session, because the setting takes effect from the next session. Save nothing to auto memory for the rest of this session.
