---
name: hafiza-kapat
description: Otomatik hafıza yazmayı kapatır, manuel moda döner. "/hafiza-kapat tamamen" hafızayı bu klasörde tümüyle kapatır. hafiza/ klasörü silinmez.
disable-model-invocation: true
argument-hint: [tamamen]
allowed-tools: Bash(python *hafiza.py*) Bash(python3 *hafiza.py*) PowerShell(python *hafiza.py*)
---

The user wrote this after the command: "$ARGUMENTS"

**If that text is empty**, switch this folder's memory to manual mode. Run exactly this (if `python` is not found, use `python3`):

```
python "${CLAUDE_SKILL_DIR}/../hafiza/scripts/hafiza.py" set-mode --mode manual --project "${CLAUDE_PROJECT_DIR}"
```

Then tell the user what it says: the model no longer writes memory on its own, every new session still reads it, `/hafiza-manuel` saves a session, and `/hafiza-kapat tamamen` turns memory off entirely.

**If that text says `tamamen`**, turn memory off entirely. Run exactly this:

```
python "${CLAUDE_SKILL_DIR}/../hafiza/scripts/hafiza.py" uninstall --project "${CLAUDE_PROJECT_DIR}"
```

Then tell the user what it says: the hooks are gone, so memory is neither read nor written, `hafiza/` and everything in it is kept, and `/hafiza-baslat` or `/hafiza-oto` turns it back on.

If the text is anything else, ask which of the two they mean and run nothing.

Never delete or edit anything inside `hafiza/` as part of this.
