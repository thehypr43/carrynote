---
name: check
description: Health check of the carrynote project memory in this folder (hooks, auto memory setting, files, record count, archive).
disable-model-invocation: true
allowed-tools: Bash(bash *carrynote.sh*)
---

Check the project memory of the folder this session works in.

1. With the Bash tool (not PowerShell), run exactly this and read its output:

   ```
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/carrynote.sh" check --project "${CLAUDE_PROJECT_DIR}"
   ```

2. Report to the user, in their language: first whether everything is fine, then each `WARN` and `FAIL` line in plain words with what to do about it. Leave out the `OK` lines unless the user asks.

3. Fix nothing on your own. If a record breaks the format or the active records are over budget, say which ones and ask before moving or editing them.
