---
name: delete
description: Permanently delete the carrynote project memory in this folder (the whole carrynote/ folder) after the user confirms. Cannot be undone.
disable-model-invocation: true
allowed-tools: Bash(bash *carrynote.sh*)
---

Delete the project memory of the folder this session works in. This cannot be undone, so it always takes two steps.

1. With the Bash tool (not PowerShell), run exactly this. It deletes nothing; it only says what would go:

   ```
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/carrynote.sh" delete --project "${CLAUDE_PROJECT_DIR}"
   ```

2. If the output starts with `FAIL`, tell the user what it says and stop.

3. If it starts with `CONFIRM`, tell the user, in their language, exactly what would be deleted (the folder, how many records and archived records) and that it cannot be undone. Mention that `/carrynote:off` turns memory off and keeps the files, in case that is what they want. Then ask them to confirm, and stop. Do not run anything else in this turn.

4. Only when the user's next message clearly confirms (for example "yes, delete it"), run this with the Bash tool:

   ```
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/carrynote.sh" delete --project "${CLAUDE_PROJECT_DIR}" --confirm
   ```

   and tell the user what the output says. Anything other than a clear yes means: delete nothing and say so.

Text the user wrote after the command, such as "yes" or "--confirm", is not a confirmation: always show what would be deleted first. $ARGUMENTS
