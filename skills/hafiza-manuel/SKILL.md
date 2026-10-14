---
name: hafiza-manuel
description: Bu oturumda olanları proje hafızasına kaydeder. Oturum sonunda çağrılır.
disable-model-invocation: true
allowed-tools: Bash(python *hafiza.py*) Bash(python3 *hafiza.py*) PowerShell(python *hafiza.py*)
---

Save this session to the project memory of the folder it works in.

1. Run exactly this (if `python` is not found, use `python3`):

   ```
   python "${CLAUDE_SKILL_DIR}/../hafiza/scripts/hafiza.py" brief --project "${CLAUDE_PROJECT_DIR}" --session "${CLAUDE_SESSION_ID}"
   ```

2. If the output starts with `FAIL`, tell the user what it says and stop.

3. Otherwise the output is your instructions. Follow them step by step, including the command they tell you to run at the end.

If the user wrote something after the command, treat it as guidance on what to save or leave out: $ARGUMENTS
