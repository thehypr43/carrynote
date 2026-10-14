---
name: hafiza-baslat
description: Bu klasörde proje hafızasını kurar (manuel mod). Yeni oturumlar hafızayı otomatik okur; yazmak için /hafiza-manuel çağrılır.
disable-model-invocation: true
allowed-tools: Bash(python *hafiza.py*) Bash(python3 *hafiza.py*) PowerShell(python *hafiza.py*)
---

Set up project memory for the folder this session works in.

1. Run exactly this and read its output (if `python` is not found, use `python3`):

   ```
   python "${CLAUDE_SKILL_DIR}/../hafiza/scripts/hafiza.py" install --project "${CLAUDE_PROJECT_DIR}"
   ```

2. If the output starts with `FAIL`, tell the user what it says and stop. Change nothing else.

3. If it starts with `OK`, tell the user in a few lines:
   - memory now lives in `hafiza/` inside this folder,
   - which mode it is in, as the output says. A new install is manual: every new session reads the memory on its own, and nothing is written until they run `/hafiza-manuel`,
   - `/hafiza-oto` makes the model write on its own after every piece of work, `/hafiza-kontrol` checks the system.

Do not fill `hafiza/STATE.md` by scanning the project. Memory starts empty and fills as work is saved. In manual mode, write nothing to `hafiza/` in this session unless the user runs `/hafiza-manuel` or asks you to save something.
