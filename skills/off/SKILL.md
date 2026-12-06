---
name: off
description: Turn carrynote project memory off in this folder and put Claude Code's auto memory setting back. Keeps the carrynote/ folder and every record.
disable-model-invocation: true
allowed-tools: Bash(bash *carrynote.sh*)
---

Turn project memory off in the folder this session works in.

1. With the Bash tool (not PowerShell), run exactly this and read its output:

   ```
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/carrynote.sh" uninstall --project "${CLAUDE_PROJECT_DIR}"
   ```

2. If the output starts with `FAIL`, tell the user what it says and stop.

3. Otherwise tell the user, in a few lines and in their language:
   - new sessions in this folder no longer read or track memory,
   - `carrynote/` and everything in it is kept,
   - if the output says so, Claude Code's auto memory setting is back to what it was before `/carrynote:start`,
   - `/carrynote:start` turns memory back on, and `/carrynote:delete` removes it for good.

Never delete or edit anything inside `carrynote/` as part of this.
