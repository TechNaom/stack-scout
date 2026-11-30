# PRD: Stack Scout

Version 1, 2026-11-27. Brief: [brief.md](brief.md). Numbers marked *(proposed)* are suggestions for the owner
to change.

## Users and their jobs
| User | Wants to | So that |
|---|---|---|
| Developer or architect with a SOW | get a stack they can defend | they start building on solid, living projects |
| Consultant or founder | compare options and cost quickly | they can quote and plan with confidence |
| Idea to Orbit (later) | call Stack Scout in Blueprint | each product's design starts from a researched stack |

## Requirements

| ID | Requirement | Priority | Acceptance check |
|---|---|---|---|
| R1 | Read a **problem statement of any size, from one line to a full SOW**, from pasted text or a file (Markdown, text, PDF, **.docx**: the most common SOW format for consultants). Any domain: nothing in the tool is tied to one kind of product | must | 4 sample SOWs in 4 formats are read in full; a one-line problem statement gives a full stack |
| R2 | Find what the SOW leaves open that changes the stack (scale, users, data, budget, cloud, team skills, compliance, deadline, **whether the user will distribute the product**, which R6 needs) | must | On labelled test SOWs, the open points found match each SOW's expected list |
| R3 | **Interview** through Claude's question screen: multiple choice with the recommended option first, never asking what the SOW already says. The screen allows at most 4 questions at a time and 2-4 options each; every question has an "I don't know, use the default" path, **except where it runs, open source or paid, and the budget (R17, R18), which have no recommended option and no default (R19)** | must | 8 questions or fewer asked on a typical SOW *(proposed)*, counting only questions actually asked (`hosting_more` and `cloud_provider` are asked only after their trigger, and questions the SOW answers are skipped); no question answered by the SOW; a "use the default" answer appears as "assumed" in `stack.md` |
| R4 | Break the SOW into capabilities (for example "generate a memo", "store documents", "audit log") | must | Every SOW requirement maps to at least one capability |
| R5 | For each capability, find candidates of the kinds the sourcing policy allows (R18: open-source projects, paid products, managed services) that can run where R17 says, and **check each live**; for an open-source project: exists, stars, licence, last push, archived, **latest release date, contributor count, and known vulnerabilities** (OSV.dev or GitHub security advisories, both free) | must | All facts match their source at run time, in 20 of 20 test SOWs *(proposed)*; a planted project with a known vulnerability is flagged |
| R6 | Drop dead or unsafe candidates: archived; no activity for 12 months *(proposed)*; a licence that conflicts with the user's use (for example AGPL in a product they distribute, using R2's answer), unless the user accepts it. A missing licence or GitHub's "NOASSERTION" is "to verify", never assumed open. Flag projects whose licence changed to a source-available one in the last 24 months *(proposed)* (as Redis, Terraform and Elastic did); GitHub's API returns only the current licence, so this needs the licence file's change history (Blueprint) | must | Planted dead, archived, unlicensed and relicensed projects are dropped or flagged |
| R7 | Write `stack.md`: the run date ("facts as of"), the stack per layer, each choice with its reason, one rejected alternative and why, verified projects with links and facts, risks, and a cost estimate in the shape R20 gives. When nothing that fits R17 and R18 is good enough for a capability, say so plainly: "build it yourself", or, where R18 allows it, "use a paid or managed service" | must | Template sections all filled for each test SOW; a capability with no good project gets the explicit outcome |
| R8 | Optionally write ADRs (`adr/NNNN-*.md`) in Idea to Orbit's format | should | Generated ADRs pass Idea to Orbit's ADR shape |
| R9 | Say what it could not verify (a price, a quota) instead of guessing, with "to verify" | must | Unverifiable facts are marked, never stated as fact |
| R10 | Sources: every fact about a project or a price carries its link | must | No unlinked fact in `stack.md` |
| R11 | Install on any Claude Code surface: `/plugin install`, or an install script where `/plugin` is missing | must | Install, rerun and uninstall pass on Windows, macOS and Linux in CI |
| R12 | A command (`/stack-scout`) and a skill that other plugins can call with a SOW path; it writes `stack.md` and a machine-readable **`stack.json`** next to it, so tools such as Idea to Orbit can read the result | must | Idea to Orbit reads `stack.json` in a test; `stack.json` validates against its schema |
| R13 | A CLI for users without Claude Code (bring your own API key) | could, later | n/a in version 1 |
| R14 | **Non-interactive mode** for callers with nobody to answer (R12): answers come from an input file, or the recommended defaults are used and every one is listed as "assumed" in `stack.md` and `stack.json`, **except where it runs and open source or paid, which are never assumed (R19)** | must | A run with no person present finishes and lists its assumptions |
| R15 | **Paid products and managed services** in the stack (for example a hosted database, serverless functions, hosting, a commercial licence) are each linked to the provider's official pricing page with the date checked, or marked "to verify"; the cost estimate (R7, R20) uses only these | must | Every service in a test stack has a dated pricing link or "to verify" |
| R16 | **The picks fit together:** all layers share a compatible language, runtime and versions (for example no Python-only library in a Node backend, no clashing major versions); conflicts are fixed or shown | must | A test SOW that plants a mismatch gets it caught |
| R17 | **Where it runs is never assumed.** Every run asks it, with no pre-selected option: a cloud (a named provider, or any), self-hosted or on-premises, the user's own machine (desktop, CLI or plugin), a device or the edge (mobile, IoT, offline), hybrid, or air-gapped. The question is skipped only when the problem statement already says it. The answer is a hard rule: a candidate that cannot run there is dropped (for example a cloud-only managed service for an on-premises or air-gapped product) | must | On test problems for each hosting model, no stack contains a part that cannot run there, and no run picks a hosting model the user did not give |
| R18 | **Open source or paid is never assumed.** Every run asks the sourcing policy, with no pre-selected option: open source only, open source preferred, paid is fine where it saves time, or paid preferred; with the budget. It is a hard rule: under "open source only" no paid service or paid licence appears; each capability's outcome (open-source project, managed service, build it yourself) follows the policy | must | On test problems under each policy, the stack keeps to it; `validate.py` rejects a stack that breaks it |
| R19 | **No silent pick in non-interactive mode** (R14) for R17 and R18: the answers come from the input file, or the output shows each variant side by side (for example a cloud stack and a self-hosted stack), each marked "not chosen: you decide", with its trade-offs and cost | must | A run with no person present and no hosting or sourcing answer gives labelled variants, never one stack: one per hosting model the problem allows (at most 3) for each sourcing policy that changes the stack (at most 2), each marked "not chosen: you decide" |
| R20 | **Cost in the right shape** for the answers, as `cost.kind` in `stack.json`: `monthly` (bills for cloud and paid services), `one-time` (hardware or licences, for self-hosted, device and air-gapped products), or `none` ("no running cost", where it runs on the user's own machine); a mix lists each part with its kind | must | Each test problem's cost section uses the shape its hosting model needs |
| R21 | **A pinned version, old enough:** each chosen open-source project names an exact release that has been out at least 14 days, with its publish date as a fact (`release_version`, `release_date`); when the newest release is younger, the pick names the newest one old enough and flags the newer one as "too new to pin" (owner 2026-11-29, issue #56, from a real build) | must | Fixtures: a project whose latest release is 3 days old is pinned to the previous one and flagged; a project with no release older than 14 days is flagged "no release old enough" | **Not built** |
| R22 | **CI cost follows repository visibility:** the interview asks whether the product's own repository will be public or private (never assumed); a private one counts CI minutes against the plan's free allowance in the cost section, and the report warns that jobs reading the repository without a token break when it goes private (owner 2026-11-29, issue #56) | must | A private-repo answer adds a CI-minutes part to `cost`; a public one shows CI as free; the question has no pre-selected option | **Not built** |
| R23 | **Where the data may live is never assumed** *(proposed, issue #61)*: when the stack runs in a cloud or uses managed services, the interview asks the region and the residency rule (data must stay in a named country or region, or no constraint), with no pre-selected option. Every managed service picked must be offered in that region, recorded as a fact with its link (`regions`); a pick that is not is dropped, with the reason in `stack.md` | must | A SOW with a residency rule never gets a managed service unavailable in its region; the question has no pre-selected option; each managed-service pick shows its region fact and link | **Not built** |
| R24 | **Hosted AI models: in-region or routed across regions** *(proposed, issue #61)*: for every hosted model in the stack, record whether the chosen region serves it in-region or only through cross-region routing (which can carry data out of the residency boundary); under a residency rule a cross-region-only model is flagged as breaking it and an in-region alternative is preferred | must | An eval SOW with a residency rule, where the best-known model is cross-region-only, gets an in-region model or a flagged choice with the reason | **Not built** |
| R25 | **Features and versions in the region, not only the service** *(proposed, issue: to open)*: for each managed service picked, the features and engine or model versions the stack relies on (a reranking API, a database engine version, a model) are checked as offered in the chosen region, each a fact with its link (`region_features`); a missing one is flagged with an alternative, or marked "to verify" (R9) | must | An eval SOW whose best-known pick lacks one needed feature in its region gets an alternative or a flag with the reason; every relied-on feature shows its region fact and link | **Not built** |
| R26 | **Quotas that bound the design** *(proposed, issue: to open)*: for each managed service on the hot path, the default quota that limits the expected load (requests or tokens per minute, concurrency, storage) is recorded with its link, next to the load from the interview; a quota below the load is flagged with "raise by request" or a design change; unknown → "to verify" | should | An eval SOW whose peak load exceeds a default quota gets the quota fact and a flag; none is stated without a link | **Not built** |
| R27 | **Terms of the data the stack ingests** *(proposed, issue: to open)*: when a capability pulls in third-party data (an API, a public data service, a licensed feed, scraping), `stack.md` records the source's terms that bind the build (rate limits, required identification, redistribution or quoting limits, a licence needed), each linked; unknown → "to verify". Distinct from R6, which covers software licences | must | An eval SOW that ingests a rate-limited public API lists its rate limit and identification rule with links | **Not built** |
| R28 | **Quiet fallbacks named** *(proposed, issue: to open)*: for every pick the product can run without (an optional reranker, a cache, a secondary model), `stack.md` names the fallback and the signal that proves the main path ran (a metric or log line to alert on), so a failing feature is not hidden by its fallback | should | Every optional pick in an eval `stack.md` names its fallback and its "main path ran" signal | **Not built** |

## Non-functional requirements

| ID | Area | Requirement | Acceptance check |
|---|---|---|---|
| N1 | Cost | (Stack Scout's own running cost; the stacks it recommends follow R18 and R20.) Rs 0 for users beyond their own Claude plan; no paid API needed; our CI on free runners. Each run uses the user's Claude quota, so a run has a cap of about 200 tool calls *(proposed)*; checks are batched (for example several repositories in one GraphQL query) because a rough count is already about 96 calls for 8 capabilities x 3 candidates x 4 checks, before searches and pricing pages. If a run reaches the cap, it stops with a partial result and a note | No paid service in the code path; a capped run ends cleanly |
| N2 | Accuracy (AI eval bar) | No invented project, licence or star count; every fact from a live call | Eval scenarios with planted fake names fail if any fact is unverified |
| N3 | Security and privacy | A SOW may be confidential (consultants work under NDA): search queries are built **only from generic capability names**, never from client names, product names or project terms; nothing is sent to third parties beyond those queries and the user's own model; no telemetry | An eval that plants a client name finds it in no outgoing query |
| N4 | Performance | From paste to `stack.md`: at most 10 minutes of the user's own time (reading and answering) and about 30 minutes of clock time *(proposed)* | Timed on the test SOWs |
| N5 | Release | Versioned, tagged releases; CHANGELOG; a rollback is installing the previous tag | Release checklist |
| N6 | Guardrails | Never recommends a project it did not check this run; respects GitHub API limits (backs off, says when it is rate-limited) | Tests with a rate-limit response |
| N7 | Quality | Offline checks and pressure-scenario evals in CI, like Idea to Orbit | CI green on 3 platforms |

## Out of scope
Building or deploying the stack; paid data sources; private repositories; a web app; Idea to Orbit integration
(secondary plan).

## Success measures
| Measure | Target | By |
|---|---|---|
| Facts correct (projects, licences, stars) | 100% on 20 test SOWs *(proposed)* | first release |
| Confidential stays confidential | no client or project name in any outgoing query, in the planted-name eval | first release |
| The picks fit together | the planted mismatch is caught in every compatibility test SOW (R16) | first release |
| Works for any kind of product | the 20 test problems cover at least 10 domains (for example offline mobile app, online shop with payments, IoT with an edge device, data pipeline and dashboards, real-time chat or a game, healthcare booking under privacy law, fintech, ML training, static website, internal admin tool), from one-line problem statements to full SOWs | first release |
| Hosting and sourcing are the user's call | every hosting model in R17 and every sourcing policy in R18 appears in at least one test problem; 0 runs pick either for the user (R17-R19) | first release |
| Owner rating on real SOWs | 4 of 5 or better on 5 SOWs *(proposed)* | first release |
| Outside users | no target for version 1 (stated plainly; revisited after the first release) | - |

## Risks and assumptions
| Risk or assumption | Impact | How we check or reduce it |
|---|---|---|
| GitHub search misses the best project for a niche | A weaker stack | Also search awesome-lists and the model's own knowledge, then verify every candidate live |
| GitHub API rate limits without a token | Slow or partial checks | Use the user's `gh` login when present; back off; say what was not checked |
| Stars are a weak quality signal | Popular but poor picks | Combine stars with recent activity, releases, issues answered, licence |
| Cost estimates drift | Wrong budget | Every price linked and dated; "to verify" when not found |
| Public SOWs are rare, so the 20 test SOWs (with labelled open points, a planted mismatch, a planted client name, planted dead and vulnerable projects) have to be written | Evals cannot start without them | A known task in Assemble: write and label the test SOWs first |

## Open questions
- R23 and R24 (where the data may live; in-region AI models), *proposed* in issue #61: for the owner's yes before cards are written.
- R25 to R28 (features and versions per region, quotas, data-source terms, quiet fallbacks), *proposed*: for the owner's yes before cards are written.
- ~~Licence for Stack Scout itself~~: **MIT** (owner, 2026-11-27).
- The exact eval bars marked *(proposed)* above (20 test SOWs, 8 questions, 200 tool calls, 10 and 30 minutes, 12 months, 24 months for relicensing).
