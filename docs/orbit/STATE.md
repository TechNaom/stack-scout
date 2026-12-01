# Product state: Stack Scout

Started: 2026-11-27

## Current

- Stage: build
- Status: in progress   <!-- in progress | waiting for approval | approved | needs review -->

## Settings

- Code host: github (public repo TechNaom/stack-scout, created 2026-11-27 on the owner's go-ahead)
- Work branch: main *(proposed)*
- Release branch: main
- Promotion: none
- Builders: subagents
- Fast tests: python -m unittest discover -s tests -t . -v
- Full suite: python -m unittest discover -s tests -t . -v && python tests/check.py
- CI: GitHub Actions on Linux, Windows and macOS *(proposed, as in Idea to Orbit)*
- Profile: startup (free, nothing hosted)

## Gates

| Stage | Status | Approved by | Date |
|---|---|---|---|
| ignite | approved | owner ("yes") | 2026-11-27 |
| blueprint | approved | owner ("yes proceed") | 2026-11-27 |
| assemble | approved | owner ("a,b,c": yes to Assemble with MIT) | 2026-11-27 |
| build | in progress | | |
| test-flight | not started | | |
| launch | not started | | |
| orbit | not started | | |

## Answers so far

- 2026-11-27 Owner: **public, open-source, reusable.** Anyone with a statement of work, on any problem (a memo
  generator, a regulatory filing system, a token guard, ...), uses it to build their own robust tech stack. It
  interviews the user with clear multiple-choice questions (like Claude Code's plan-mode questions), researches live
  GitHub repos, and finalises the stack.

- 2026-11-27 Owner: **a separate repo first.** Later, as a secondary plan, Idea to Orbit's planning stage
  (Blueprint) integrates it to suggest the tech stack. Design it so another tool can call it (a skill or a command
  with a clear input and output).

## Open questions

- R23 and R24 proposed (issue #61, from building a real product that had to keep its data in one country): the owner's yes on the requirements before cards (blocks: build of R23-R24).
- R25 to R28 proposed (from the same build: a feature missing in the region though its service was offered, quotas found late, a data source's rate limit and identification rule, a fallback that hid a failing feature for days): the owner's yes on the requirements before cards (blocks: build of R25-R28).
- R29 and R30 proposed (from the same build: another team's private-DNS endpoint in a shared network captured the product's calls; the first cost estimate named ten lines billed under codes and units nobody had looked up): the owner's yes on the requirements before cards (blocks: build of R29-R30).
- R31 and R32 proposed (from the same build: an estimate tool with no model field priced a model's tokens at other models' rates; a batch call failed without its per-item permission): the owner's yes on the requirements before cards (blocks: build of R31-R32).
- R33 proposed (from the same build: a shared CI runner queued jobs about eight times longer than they ran, and only an instance admin could add a project runner): the owner's yes on the requirement before cards (blocks: build of R33).
- ~~Licence for Stack Scout itself~~ MIT, owner 2026-11-27.
- The proposed numbers in the PRD: 20 test SOWs, 8 questions, about 200 tool calls per run, 10 minutes of the
  user's time and about 30 minutes of clock time, 12 months without activity counts as dead, 24 months for
  "recently relicensed".

## Log

- 2026-11-29 T11 done (PR #53): install.sh and install.ps1 (marker with command hash, never touch what is not ours, clean uninstall); CI 6/6 incl. PowerShell 5.1 and macOS bash 3.2. Independent code check blocked by the usage limit: solo review done, independent check to run after reset. Next: T12 (#12), the end of M1.
- 2026-11-29 T10 done: question bank (9 questions; hosting, sourcing, budget and the cloud follow-ups never assumed), the skill and /stack-scout command; check.py 7 -> 17 checks. Found and fixed a T6 bug (guard read the bank in the wrong shape). Tests 280 -> 298. Next: T11 (#11).
- 2026-11-29 Owner decision, feature lane "any problem, any hosting, any sourcing": a problem statement of any size and domain (R1); where it runs and open source or paid are never assumed, asked every run with no pre-selected option, and hard rules (R17, R18); no silent pick when nobody answers: labelled variants (R19); cost in the shape the hosting needs (R20); the 20 test problems span 10+ domains, every hosting model and sourcing policy. Owner: "We cannot assume ... cloud or non-cloud ... open source or paid ... you have to clearly direct the resource ... based on that you have to make decisions." Tasks T38-T40 added; T10 card, T25 and T30 updated.
- 2026-11-29 T9 done: render.py writes stack.md from stack.json and the facts (every value a link, to-verify list, partial note). Tests 249 -> 280; 19 mutants killed. Check found Markdown injection and unsafe links; fixed. Flaky T4 lock tests under load filed as #46. Free workers paused for build work (0 of 10 drafts usable as is). Next: T10 (#10).
- 2026-11-28 T8 done: validate.py (schema, facts behind every subject, required fields, prose rules, private terms through the guard). Tests 217 -> 249; 37 mutants killed. Check found damaged inputs crashing and a string private list splitting into letters; fixed fail-closed. Next: T9 (#9).
- 2026-11-28 T7 done: facts.py verify (GraphQL batches of 20, REST-only mode, bot rule, rate limits as partial runs, to-verify). Tests 197 -> 217. Check found facts thrown away on an empty repository and a hidden repo failing the run; fixed; 17 mutants killed. Free-worker draft had 9 bugs, rewritten. Next: T8 (#8).
- 2026-11-28 T6 done (PR #43): search guard and word lists. Tests 171 -> 197. Leak hunt found 3 must + 4 card-rule leaks, all fixed in the safe direction; owner decisions on name-like tech words and surnames recorded in evidence/T6.md; known limit: a tech word inside a client name passes alone. Free workers: 6 drafts, 0 usable as is. Next: T7 (#7).
- 2026-11-28 T5 done (branch t5-http-client): HTTP client with back-off (`http_json`, `RateLimited`, API base functions) and the mock API. Tests 158 -> 171; test_http 13 in 2.4 s. First real use of free workers: 3 drafts (gpt-oss-120b x2, Nemotron Ultra x1) reviewed and fixed by the supervisor; combined Sonnet check PASS with 4 should-fixes, all fixed test-first. Next: T6 (#6).
- 2026-11-28 T4 done (PR #41, merge c32ef7d): shared core (common.py lock with nonce, safe put-back, run meter; run.py; rules.json). Tests 95 -> 158, 7 checks ok; CI 6/6 green. Task check pass; code check fixed in 3 rounds (lost writes, lock race, stale-lock spin, failed nonce write, put-back test, side files); 7/7 mutants killed. Known limit: two narrow plain-lock windows (an OS lock would close them; not needed for a single-user CLI). run.py is not metered. Next: T5 (#5).
- 2026-11-27 T3 done (PR #40, squash 2c7bdc1): 5 invented labelled SOWs and the fixture checker. Tests 61 -> 95, 7 checks ok; CI 6/6 green on 7c8f8c6. Task check pass (every label read against its SOW); code check 0 must-fix, 5 should-fix, fixed in 1 round, re-check pass. Planted client renamed to "Quillmere Haulage" (the card example was close to real firms). Next: T4 (#4).
- 2026-11-27 T2 done (PR #39, squash fd7bc36): stdlib schema checker and 6 schemas. Tests 9 -> 61, 7 checks ok; CI 6/6 green on 6f81213. Task check pass; code check 4 must-fix + 4 should-fix, fixed in 2 rounds, re-checks pass with mutants. Known gap: Python `\s` lacks U+FEFF. Next: T3 (#3).
- 2026-11-27 T1 done (PR #38, squash 407d3fe): repo basics, MIT licence, plugin manifests, CI on 3 OS x Python 3.10/3.12. Tests 0 -> 9, `tests/check.py` 7 checks ok; CI 6/6 green on d070002. Task check pass; code check 0 must-fix, 5 should-fix, all fixed and re-checked. Next: T2 (#2).
- 2026-11-27 Assemble approved by the owner; licence MIT. Issues #1-#37 created (labels M1-M4). Build starts with T1 (#1).

- 2026-11-27 Assemble: tasks.md (4 milestones, 37 tasks, cards for M1's 12); two cold reads by fresh agents (12 + 11
  questions) answered on the cards and in architecture.md; Fast tests and Full suite fixed at T1. Waiting for
  approval, and for the owner's licence choice (MIT proposed).

- 2026-11-27 Blueprint approved by the owner ("yes proceed"); price check stays strict (current design). Public repo
  created and pushed on the owner's go-ahead. Assemble started.

- 2026-11-27 Blueprint second review (9/10) applied: ADR tables one line per row; private terms beat the
  tech-term allowlist (+ eval); fact-shaped text instead of all digits; licence ids and phrases, not bare words;
  deps.dev confirmed by a live call; bot-only history is "to verify". Price check: the design uses the strict version
  (architecture fix 6); the owner may switch it to the labelled version before approval. Waiting for approval.

- 2026-11-27 Blueprint: ADRs 0001-0007, architecture v1, cold read by a fresh agent (11 questions + unnamed parts) answered in architecture.md; waiting for approval.

- 2026-11-27 Ignite approved by the owner ("yes") after three review rounds. Blueprint started.

- 2026-11-27 Second review: priorities made consistent (R12 must), cap 200, relicence window, success rows; waiting for approval.
- 2026-11-27 Ignite review (8/10, five fixes plus smaller ones) applied to the brief and PRD; waiting for approval.
- 2026-11-27 Owner chose: plugin first, CLI later; full output with optional ADRs; name Stack Scout; separate repo (Idea to Orbit integration later). Brief and PRD written; waiting for approval.

- 2026-11-27 ignite started.
