---
name: hafiza-kapat
description: Bu klasördeki proje hafızasını kapatır. Hook'ları söker, hafiza/ klasörüne dokunmaz.
disable-model-invocation: true
allowed-tools: Bash(python *hafiza.py*) Bash(python3 *hafiza.py*) PowerShell(python *hafiza.py*)
---

Turn off project memory for the folder this session works in.

1. Run exactly this and read its output (if `python` is not found, use `python3`):

   ```
   python "${CLAUDE_SKILL_DIR}/../hafiza/scripts/hafiza.py" uninstall --project "${CLAUDE_PROJECT_DIR}"
   ```

2. Tell the user what it says: the hooks are gone, `hafiza/` and everything in it is kept, and `/hafiza` turns it back on.

Never delete or edit anything inside `hafiza/` as part of this.
