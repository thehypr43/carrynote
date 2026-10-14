---
name: hafiza-oto
description: Bu klasörde hafızayı otomatik moda alır. Model her işten sonra kaydı kendisi yazar. Hafıza kurulu değilse önce kurar.
disable-model-invocation: true
allowed-tools: Bash(python *hafiza.py*) Bash(python3 *hafiza.py*) PowerShell(python *hafiza.py*)
---

Switch the project memory of this folder to automatic mode, installing it first if it is not there.

1. Run exactly this and read its output (if `python` is not found, use `python3`):

   ```
   python "${CLAUDE_SKILL_DIR}/../hafiza/scripts/hafiza.py" install --mode auto --project "${CLAUDE_PROJECT_DIR}"
   ```

2. If the output starts with `FAIL`, tell the user what it says and stop. Change nothing else.

3. If it starts with `OK`, tell the user in a few lines:
   - memory is in automatic mode: after every piece of work the model writes a record on its own,
   - a message containing `[nolog]` is not recorded,
   - `/hafiza-kapat` goes back to manual mode.

4. The rules for writing memory are normally given at session start, which this session missed. Get them now and follow them for the rest of this session:

   ```
   python "${CLAUDE_SKILL_DIR}/../hafiza/scripts/hafiza.py" rules --project "${CLAUDE_PROJECT_DIR}"
   ```
