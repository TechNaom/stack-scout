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

Pick `PY`: the first of `python3`, `python` whose `--version` prints 3.10 or later. Skip one that fails or prints
no version (on Windows, `python3` can be a Store stub that only offers to install Python). Then:

```bash
$PY "$SS/scripts/run.py" start
```

**Read the problem statement** the user gave: a file (`.md` or `.txt` with the Read tool; other formats come later)
or text pasted in the chat (save it to `.stack-scout/problem.md` first, so the scripts can read it). It may be one
line or a full statement of work, about any kind of product. Below, `<problem>` is that file's path, and every output
(`stack.json`, `stack.md`) goes in the user's project folder (the working directory), not next to the input.

## 3. Private names

```bash
$PY "$SS/scripts/guard.py" terms --sow <problem> [--private-terms <file>]
```

This records the names that must never leave the machine. Step 4 runs it once more with the answers.

## 4. Open points: the interview

Read the question bank, `$SS/questions.json`. A question counts as answered by the problem statement only when the
statement says it explicitly; a hint is not an answer. Ask the open ones at most 4 per question screen and at most 8 in
all: first the `null`-default questions that apply (at most 4: `hosting`, one follow-up, `sourcing`, `budget`), then
the others in rank order. When the 8 are used up, every remaining question has a default and takes it (recorded as
assumed), so a question without a default is never dropped.

- **A question with a default:** show the default first, labelled `<default> (Recommended; pick this if unsure)`,
  then its other options in bank order (the screen adds "Other" itself).
- **Follow-ups come after their trigger:** ask `hosting` in an earlier screen than its follow-ups: `hosting_more`
  only when the answer is "Somewhere else", `cloud_provider` only when it is "In a cloud".
- If the question tool is missing, ask the same questions as a numbered text list.

**A question whose default is `null` is never assumed.** These are `hosting`, `hosting_more`, `sourcing`,
`cloud_provider` and `budget`: where it runs, open source or paid, which cloud and the money. Show their options in
bank order with no recommended option and nothing pre-selected; the user decides and you never pick for them.
Free text in "Other" is mapped to the nearest option, and you tell the user which one. With `--defaults` or
`--answers`, ask nothing; an answer the problem states plainly (for example "internal use only", "in Python") is
an answer, not a default; record only the defaults you use as assumed, and still write them to `answers.json` (step below); but if a `null`-default question that applies
(`hosting`; then `hosting_more` or `cloud_provider` as above; `sourcing`; `budget`) has no answer, stop before choosing
anything: report the missing ids so the caller can give them in `--answers`, and end with
`$PY "$SS/scripts/run.py" end --partial`.

Write every answer to `.stack-scout/answers.json` (`{"<id>": "<answer>"}`). For `private_names`, store the typed names
as one comma-separated string. Then:

```bash
$PY "$SS/scripts/guard.py" terms --sow <problem> --answers .stack-scout/answers.json
$PY "$SS/scripts/run.py" questions <number actually asked; 0 when nothing was asked>
```

**The `private_names` answer is never copied into `stack.json` or `stack.md`.**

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

Search only when it prints `{"ok": true}`. On exit 2 (`hits`), rewrite the query without those terms and check again;
never send a query that did not pass. Then check every GitHub candidate in one call:

```bash
$PY "$SS/scripts/facts.py" verify owner/repo [owner/repo ...]
```

**Exit 3 is not an error:** GitHub rate-limited the run. What was checked is saved; every repository in `unchecked`
goes into the stack's `unchecked` list, is never chosen as checked, and the run ends partial (step 10). Do not retry
in a loop. **Any other failure** (`{"ok": false}`, for example a GitHub outage that outlasts the script's own retries): run the same command once more; if it
fails again, the repositories it named are `unchecked` and the run ends partial.

`verify` prints only what it checked. Each candidate's values (`exists`, `archived`, `last_activity`, `licence`)
are in the facts file, `.stack-scout/facts-<today>.json` (one JSON fact per subject and field); read them there
for step 7, and never copy them into `stack.json`.

## 7. Choose

Drop candidates with `exists = false`, `archived = true`, or `last_activity` older than `dead_after_months` in
`$SS/data/rules.json`. A candidate whose `last_activity` is "to verify" (bot-only history) is **kept but never
preferred**: choose it only when no candidate has a confirmed recent `last_activity`, and then name the risk in
`risks`; it also shows under "To verify". A `licence` that is "to verify" (no licence GitHub can identify) is treated the
same way: kept, never preferred over a candidate with an identified licence, and named in `risks`. A capability with no candidate left gets outcome `build-yourself`, or,
where the sourcing answer allows paid, `service` with a `price:<service>` subject recorded by:

```bash
$PY "$SS/scripts/facts.py" to-verify price:<service> price "pricing not checked yet" --source <official pricing page>
```

## 8. Write stack.json

Write `stack.json` in the project folder, following `$SS/schema/stack.schema.json`. It holds references only
(subjects), never copied facts. List every default you used in `assumed` (`private_names`, if listed, reads
"(kept private)"), and set `partial` and `unchecked` from step 6. `accepted` lists a known issue the user chose to live with (a
subject and what is accepted, for example an advisory with no fix); leave it empty when nothing was accepted. Prose (reasons, why-nots, risks) never contains a
count, a percentage, a price, a date or a licence name: those come from the facts file.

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
