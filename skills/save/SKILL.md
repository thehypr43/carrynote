---
name: save
description: Save what happened in this session to the carrynote project memory. Run it at the end of a session; text after the command says what to save or leave out.
disable-model-invocation: true
allowed-tools: Bash(bash *carrynote.sh*)
---

Save this session to the project memory of the folder it works in.

1. With the Bash tool (not PowerShell), run exactly this:

   ```
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/carrynote.sh" brief --project "${CLAUDE_PROJECT_DIR}" --session "${CLAUDE_SESSION_ID}"
   ```

2. If the output starts with `FAIL`, tell the user what it says and stop.

3. Otherwise the output is your instructions. Follow them step by step, including the command they tell you to run at the end.

If the user wrote something after the command, treat it as guidance on what to save or leave out: $ARGUMENTS
