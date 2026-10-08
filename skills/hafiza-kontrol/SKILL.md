---
name: hafiza-kontrol
description: Bu klasördeki proje hafızasının sağlık kontrolünü yapar (hook'lar, dosyalar, kayıt sayısı, arşiv).
disable-model-invocation: true
allowed-tools: Bash(python *hafiza.py*) Bash(python3 *hafiza.py*) PowerShell(python *hafiza.py*)
---

Check the project memory of the folder this session works in.

1. Run exactly this and read its output (if `python` is not found, use `python3`):

   ```
   python "${CLAUDE_SKILL_DIR}/../hafiza/scripts/hafiza.py" check --project "${CLAUDE_PROJECT_DIR}"
   ```

2. Report to the user: first whether everything is fine, then each `WARN` and `FAIL` line in plain words with what to do about it. Leave out the `OK` lines unless the user asks.

3. Fix nothing on your own. If a record breaks the format or the active records are over budget, say which ones and ask before moving or editing them.
