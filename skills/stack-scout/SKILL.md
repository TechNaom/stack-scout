---
name: stack-scout
description: Use when the user has a statement of work, a problem statement or a project brief (one line to many pages, any kind of product) and wants a tech stack for it. Asks where it runs and open source or paid every time, checks every project live on GitHub, and writes stack.md and stack.json with linked facts and a to-verify list.
---

# Stack Scout

Turn a problem statement into a tech stack the user can trust: every fact checked live, every number linked to its
source, nothing guessed. The scripts do the checking and writing; you do the thinking in between.

## 1. Where the scripts are

`SS` is this skill's own folder: the "Base directory for this skill" Claude Code showed when the skill loaded,
written with forward slashes (`C:/Users/...`, never backslashes). Every script call is `$PY "$SS/scripts/<name>.py" ...`.
Run every script with the user's project folder as the working directory, so `.stack-scout/` lands there.

## 2. Start the run

Pick `PY`: the first of `python3`, `python` whose `--version` is 3.10 or later. Then:

```bash
$PY "$SS/scripts/run.py" start
```

**Read the problem statement** the user gave: a file (`.md` or `.txt` with the Read tool; other formats come later)
or text pasted in the chat (save it to `.stack-scout/problem.md` first, so the scripts can read it). It may be one
line or a full statement of work, about any kind of product.

## 3. Private names

```bash
$PY "$SS/scripts/guard.py" terms --sow <file> [--private-terms <file>] [--answers <file>]
```

This records the names that must never leave the machine. Run it again after the interview (step 4).

## 4. Open points: the interview

Read the question bank, `$SS/questions.json`. For each question, decide whether the problem statement already
answers it. Ask only the open ones, in rank order, at most 4 per question screen and 8 in all.

- **A question with a default:** show the default first, labelled `<default> (Recommended; pick this if unsure)`,
  then its other options in bank order (the screen adds "Other" itself).
- **A question whose default is `null` is never assumed:** where it runs (`hosting`, and `hosting_more` when the
  answer is "Somewhere else"), open source or paid (`sourcing`), which cloud (`cloud_provider`, only when the answer
  is "In a cloud") and the budget. Show its options in bank order with **no recommended option and nothing
  pre-selected**. The user decides; you never pick for them. Free text in "Other" is mapped to the nearest option,
  and you tell the user which one.
- With `--defaults` or `--answers`, ask nothing; record the defaults you use as assumed. **A `null`-default question
  with no answer stays unanswered:** stop before choosing anything and report which answers are missing
  (`hosting`, `sourcing`, `budget`, `cloud_provider`), so the caller can give them in `--answers`.
- If the question tool is missing, ask the same questions as a numbered text list.

Write every answer to `.stack-scout/answers.json` (`{"<id>": "<answer>"}`), then:

```bash
$PY "$SS/scripts/guard.py" terms --sow <file> --answers .stack-scout/answers.json
$PY "$SS/scripts/run.py" questions <number asked>
```

**The `private_names` answer is never copied into `stack.json` or `stack.md`:** its `assumed` entry, if any, reads
"(kept private)".

## 5. Capabilities

Break the problem into capabilities, each with its layer (for example "store documents" in `storage`). Use generic
names only: no client, product or project terms.

## 6. Candidates

For each capability, pick 2-4 well-known candidates of the kinds the `sourcing` answer allows (open-source projects;
paid products or managed services only when it allows paid), that can run where the `hosting` answer says (nothing
cloud-only for self-hosted, a device or air-gapped). Before any web search:

```bash
$PY "$SS/scripts/guard.py" check "<the query>"
```

and search only when it prints `{"ok": true}`. Then check every GitHub candidate in one call:

```bash
$PY "$SS/scripts/facts.py" verify owner/repo [owner/repo ...]
```

## 7. Choose

Drop candidates with `exists = false`, `archived = true`, or `last_activity` older than `dead_after_months` in
`$SS/data/rules.json`. A candidate whose `last_activity` is "to verify" (bot-only history) is **kept but never
preferred**: choose it only when no candidate has a confirmed recent `last_activity`, and then name the risk in
`risks`; it also shows under "To verify". A capability with no candidate left gets outcome `build-yourself`, or,
where the sourcing answer allows paid, `service` with a `price:<service>` subject recorded by:

```bash
$PY "$SS/scripts/facts.py" to-verify price:<service> price "pricing not checked yet" --source <official pricing page>
```

## 8. Write stack.json

Write `stack.json` next to the problem statement, following `$SS/schema/stack.schema.json`. It holds references
only (subjects), never copied facts. Prose (reasons, why-nots, risks) never contains a count, a percentage, a price,
a date or a licence name: those come from the facts file.

## 9. Validate, then render

```bash
$PY "$SS/scripts/validate.py" stack.json
```

On errors, fix the field each error names and validate again, at most 3 times; then move what still fails to
`unchecked`. Never write `stack.md` yourself:

```bash
$PY "$SS/scripts/render.py" stack.json
```

## 10. End the run

```bash
$PY "$SS/scripts/run.py" end
```

(with `--partial` when the stack is partial). Report: the path to `stack.md`, the to-verify list, and a suggestion to
add `.stack-scout/` to `.gitignore`.

## 11. Never

- State a fact that is not in the facts file.
- Send a web search that `guard.py check` did not pass.
- Assume where it runs, open source or paid, or the budget.
- Go past about 200 tool calls: stop with a partial, validated result instead.
