---
name: hafiza
description: Bu klasörde proje hafızasını açar. hafiza/ klasörünü kurar; sonraki her oturum hafızayı otomatik okur ve yazar.
disable-model-invocation: true
allowed-tools: Bash(python *hafiza.py*) Bash(python3 *hafiza.py*) PowerShell(python *hafiza.py*)
---

Turn on project memory for the folder this session works in.

1. Run exactly this and read its output (if `python` is not found, use `python3`):

   ```
   python "${CLAUDE_SKILL_DIR}/scripts/hafiza.py" install --project "${CLAUDE_PROJECT_DIR}"
   ```

2. If the output starts with `FAIL`, tell the user what it says and stop. Change nothing else.

3. If it starts with `OK`, tell the user in a few lines:
   - memory now lives in `hafiza/` inside this folder,
   - every new session opened in this folder loads it and writes to it on its own,
   - writing already works in this session; the automatic loading of memory starts with the next one,
   - `/hafiza-kontrol` checks the system, `/hafiza-kapat` turns it off without deleting `hafiza/`.

4. The rules for writing memory are normally given at session start, which this session missed. Get them now and follow them for the rest of this session:

   ```
   python "${CLAUDE_SKILL_DIR}/scripts/hafiza.py" rules --project "${CLAUDE_PROJECT_DIR}"
   ```

Do not fill `hafiza/STATE.md` by scanning the project. Memory starts empty and fills as work happens.
