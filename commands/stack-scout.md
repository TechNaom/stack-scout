---
description: Turn a problem statement or statement of work into a checked tech stack (stack.md and stack.json)
argument-hint: <problem-or-sow-file> [--answers FILE] [--defaults] [--private-terms FILE]
---

Use the stack-scout skill with these arguments: $ARGUMENTS

If no file is given, ask the user to paste the problem statement or give its path. Follow the skill exactly: ask
where it runs and open source or paid every time (never assume them), check every fact with the scripts, and write
stack.md only through render.py.
