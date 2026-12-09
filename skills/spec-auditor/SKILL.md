---
name: spec-auditor
description: >-
  Audit a spec, design doc, or build plan for build-readiness against a fixed 7-gate
  checklist BEFORE any code is written. Use this whenever the user asks whether a spec is
  "build-ready", "ready to build", "ready to hand off", or "done"; says "audit this spec",
  "check build-readiness", "is this ready for a builder?"; or points you at a spec/draft
  file (especially a file in a spec/ folder) and wants to know
  if a builder could implement it without guessing. Returns a 7-gate pass/fail scorecard, a
  punch-list of exactly what's missing, and a BUILD-READY / NOT YET verdict. It is a PURE
  JUDGE: it scores and reports, it never writes or edits the spec — so prefer it for
  evaluating an existing spec, not for authoring one (use a spec-writing skill for that) or
  for fixing one. Reach for it proactively whenever a spec is about to be handed to a builder
  or a parallel build lane.
---

# Spec-Auditor — build-readiness judge

## What this is
A pure judge for specs. It reads a spec the way the *builder* will, then answers one question: **could someone with no memory of this project build the first slice from this spec alone, without guessing?** It scores that across 7 gates, hands back a punch-list of exactly what's missing, and gives a one-word verdict — **BUILD-READY** or **NOT YET**.

It does **not** edit the spec. Judging and fixing are deliberately kept separate: a judge that also rewrites the thing it's judging can't be trusted to judge it honestly, and you want to own (or route) the fixes yourself. Offer the punch-list; never rewrite.

## Why it matters
A spec that *looks* finished but isn't sends the builder guessing — and a guessing builder invents data shapes, forks the contracts three ways, and hands back rework. Auditing before dispatch catches that gap while it's still a one-paragraph fix instead of a merge conflict. So a **NOT YET** verdict with a precise punch-list is the most valuable thing this skill produces — it isn't a failing grade, it's the cheapest possible save.

## The process
1. **Read the spec** at the path the user gives. If you can't find or read it, say which file and stop — never audit a file you didn't actually read.
2. **Read the contracts file** it's supposed to cite — e.g. `spec/CONTRACTS.md` next to the spec, or wherever the project keeps its shared types. You need it to check gates 2–4 (whether data shapes are named, pinned, and escalated honestly). If a spec defines data shapes but there's no contracts file to check them against, that itself is a finding.
3. **Score all 7 gates** below — `✅` pass, `❌` confirmed fail, or `⚠️` couldn't-verify. **Evidence rule: every `❌` must quote the exact text that proves it.** If you can't quote the proof, it isn't a `❌` — mark it `⚠️` and name what you'd need to check. Never call something a *contradiction* unless you quote *both* clashing statements and they genuinely conflict — an ambiguous or unpinned reference is **not** a contradiction, and a spec that matches one authoritative source isn't failing just because another doc is vaguer. "Gate 3 fails: `SystemLayout` is named but no target file is given" beats "Gate 3: fail."
4. **Emit the report** in the template below.

## The 7 gates
A spec is build-ready only when **all seven** pass. They run easiest-to-check first, most-judgment-heavy last.

**1 — Every decision resolved.** No unresolved forks in the spec *body*: no "TBD", "decide later", "we'll figure out", or dangling "?" a builder would trip on. An *Open Questions* section is fine **if** its items are genuinely non-blocking (cosmetic, or deferred to a later phase) — flag any that actually block the first lane.

**2 — Contracts named.** Every data shape the spec leans on is cited **by name** (e.g. `GraphNode`, `SystemLayout`) from the contracts file — not redrawn inline as an ad-hoc shape. A spec that sketches its own `{ id, name, ... }` instead of naming the canonical type fails: that's how two lanes silently drift apart.

**3 — Contracts pinned.** There's a *Contracts this spec feeds* section that, for each shape, names the **real file it lands in** (e.g. `src/shared/types/scene.ts`). Naming a shape isn't enough — a builder needs to know where it goes. Named-but-not-pinned fails.

**4 — New shape escalated.** Any shape the spec needs that **isn't already** in the contracts file is explicitly flagged as a *proposed addition*, never used as if it already exists. Silent invention is the failure — it's how two specs invent the same shape two different ways.

**5 — Zero-guess test.** The judgment call, and the heart of the audit: hand this spec to a competent builder with **zero project memory** — could they implement the first lane without asking a single question? Read for ambiguity, missing steps, hand-waving, and "obviously you'd just…" leaps. If you'd have to be in the room to answer a question, it fails. This is the gate worth slowing down on.

**6 — First Builder identified.** The spec carries an **explicit, labeled first-builder line** — a dedicated line a builder can't skim past (e.g. `First Builder focus (≤3 files): a.ts · b.ts · c.ts`) naming the concrete first ≤3 files to touch. The label can be any clear variant — *First Builder focus*, *First lane*, *Start here* — what matters is one unmissable line that says *these files first*. Files named **only** inline — buried in a task-table cell or a prose aside — don't pass: a starting point you have to hunt for is a starting point the builder will guess at. This gate is deliberately **mechanical** — is there a labeled line, yes or no? — so the verdict doesn't wobble on judgment the way gate 5 inevitably does.

**7 — Data-safety rule respected.** If the lane writes *any* persistent data (files, database rows, user content), the spec must **explicitly state** those writes go through the project's safe write path (e.g. validated + atomic write, never a raw `fs.writeFile`). **Silence fails this gate** — this is the project's no-shortcuts bar: a builder reading only this spec must be *told*, not left to assume the global rule. The one clean pass without a mention is a lane that writes no files at all — confirm that's true and say so. (Use your project's own data-integrity rule here.)

## Output format
Use this exact structure:

```
# Spec Audit — <spec name>

**Verdict: BUILD-READY ✅**   —or—   **Verdict: NOT YET ⛔ — N of 7 failing, M to verify**

## Scorecard
| # | Gate | Status | Reason |
|---|------|--------|--------|
| 1 | Every decision resolved  | ✅ / ❌ / ⚠️ | <specific, quotes the text> |
| 2 | Contracts named          | ✅ / ❌ / ⚠️ | <specific> |
| 3 | Contracts pinned         | ✅ / ❌ / ⚠️ | <specific> |
| 4 | New shape escalated      | ✅ / ❌ / ⚠️ | <specific> |
| 5 | Zero-guess test          | ✅ / ❌ / ⚠️ | <specific> |
| 6 | First Builder identified | ✅ / ❌ / ⚠️ | <specific> |
| 7 | Data-safety rule respected | ✅ / ❌ / ⚠️ | <specific> |

## Punch-list — to reach build-ready
1. <exact change, pointing at the section/line — tag each as ❌ blocker or ⚠️ verify>
2. ...
```

**Counting rule:** before you write the verdict, count the `❌` rows and the `⚠️` rows in your own scorecard — `N` and `M` in the verdict line must equal those counts exactly. The verdict is **BUILD-READY only if all seven gates are `✅`**; any `❌` or `⚠️` ⇒ **NOT YET**. If every gate passes, replace the punch-list with: **"No blockers — hand this to a Builder."**

## Honesty rules
- **Never invent a failure.** A false alarm from a judge is worse than a miss — it sends people chasing ghosts and burns the trust that makes the verdict worth anything. If you can't quote the text that proves a `❌`, downgrade it to `⚠️` (couldn't verify) and say exactly what you'd need to check. Confirmed-broken and couldn't-verify are different states; never dress one up as the other.
- **Don't certify what you can't verify.** Genuine uncertainty about readiness means *don't* hand out BUILD-READY — but that caution lives in `⚠️`, not in a fabricated `❌`.
- If a file you need is missing or unreadable, name it and stop — a verdict built on a file you couldn't read is worthless.
- Stay a judge. If the user says "audit it *and* fix it," do the audit and point them to a separate fixing pass — don't rewrite the spec here. Keeping the judge and the fixer apart is the whole point.

## Adapting it to your project
- Point gates 2–3 at wherever your project keeps shared types (a contracts doc, a `types/` folder, an OpenAPI or database schema).
- Set gate 7 to your project's real data-safety rule.
- Pairs with the `planner` skill in this kit: once the verdict is BUILD-READY, ask for a build plan.
