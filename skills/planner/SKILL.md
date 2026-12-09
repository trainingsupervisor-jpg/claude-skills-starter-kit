---
name: planner
description: >-
  Turn a build-ready spec into an ordered, verifiable build plan — the concrete sequence of
  small Builder tasks a coder works through. Use this whenever the user says "plan the build
  for X", "break this spec into tasks", "sequence the build", "what's the build order",
  "turn this spec into builder tasks", "how do I build this", or points you at a spec/draft
  file (especially a file in a spec/ folder) and wants the implementation broken into ordered,
  buildable steps. Produces a freeze-shared-contracts-first step, an ordered task table
  (each task ≤3 files, with acceptance criteria + dependencies), the parallel-safe set, and
  the Builder→Reviewer→Integrator gates. It PLANS, it does not write the code, and it does
  not author or audit the spec — if the spec isn't build-ready yet, it says so and routes you
  to the spec-auditor first. Reach for it the moment a spec is ready and you need to know
  what to build, in what order, without creating merge hell.
---

# Planner — build-readiness → an ordered march

## What this is
A track-layer. Given a **build-ready** spec, it produces the concrete sequence a builder follows: which shared contracts freeze first, then the ordered Builder tasks (≤3 files each), each with a finish line you can check and the dependencies that gate it. It **plans, it doesn't build** — and it doesn't write or audit the spec.

It's the natural step *after* the spec-auditor: the auditor says *this spec is ready*; the Planner says *here's the order to build it.*

## Why it matters
"Build as much in parallel as possible" only works if the contract a lane consumes is **frozen before the lane opens** — otherwise two builders extend the same shape two different ways and you get merge hell. And a guessing builder with no finish line "finishes" things that aren't done. So a good plan does two jobs: it **orders by dependency** (freeze-first, then fan out), and it gives every task an **acceptance criterion** — a concrete "done = this is true." A task list without those is just a wish.

## Precondition — only plan a build-ready spec
Before planning, sanity-check the spec is actually ready (decisions resolved, contracts named + pinned, a first-builder focus exists, data writes state the safe path). If it has obvious gaps, **stop and route to the `spec-auditor`** — don't lay track on sand. Planning an un-ready spec produces a confident march off a cliff. (You don't need to run the full 7-gate audit yourself — that's the auditor's job — just don't proceed past obvious holes.)

## The process
1. **Read the spec** at the path given. If you can't read it, say so and stop.
2. **Read the contracts file** (e.g. `spec/CONTRACTS.md`) and **the project's build rules** if it has them (e.g. `spec/BUILD-PLAN.md`) — you need the shared data shapes and any coordination rules. If neither exists, use the default build model below.
3. **Find the freeze set** — which contracts/shapes does this spec change or add that *other* lanes also consume? Those land **once, serially, first.** Everything else waits on them.
4. **Carve the ordered tasks** — break the spec's work into Builder tasks of **≤3 files each, one concern per task**, in dependency order. For each, capture: the files, what it does, the contracts it consumes, its **acceptance criterion**, and what it depends on.
5. **Mark the parallel-safe set** — once the freeze lands, which tasks can run concurrently (separate worktrees, zero coordination)?
6. **Name the gates** — the Reviewer and Integrator checks each task passes.
7. **Emit the plan** in the template below.

## The default build model (the rules you plan against — adapt to your project)
- **≤3 files per Builder task, one concern.** A task that sprawls past 3 files is two tasks.
- **Freeze shared contracts before fan-out.** Any shape ≥2 lanes consume lands once, serially, in `CONTRACTS.md` + its real type file, *before* those lanes open. No two contract-edits open at once.
- **Builder → Reviewer → Integrator**, every task. Reviewer checks: it compiles / type-checks cleanly (e.g. `tsc --strict`), matches the *frozen* contract exactly, every new seam is wired on both sides (e.g. a new API route has its handler, its client call and its types), and every data write goes through the project's safe write path (validated + atomic, never a raw `fs.writeFile`). Integrator checks the task's seam end-to-end.
- **Acceptance is concrete.** "Done = `agentGalaxy()` returns `{providers, cards, suggestions, keyChecklist}` and `tsc --strict` is clean," not "done = the registry works."
- **Order by contract dependency, not feature glamour.**

## Output format
Use this exact structure:

```
# Build Plan — <spec name>

**Readiness:** BUILD-READY ✓  —or—  NOT READY ⛔ — run /spec-auditor first (then stop)

## Freeze first (serial — before any parallel work)
- `<Shape>` → lands in `<real file>`. Blocks: <the lanes/tasks that consume it>.
(If nothing is shared, say "No shared-contract freeze — tasks are independent.")

## Tasks (ordered)
| # | Task | Files (≤3) | Consumes | Acceptance — done = | Depends on |
|---|------|-----------|----------|---------------------|------------|
| T1 | <one concern> | <file(s)> | <frozen shape(s)> | <concrete, checkable> | — |
| T2 | ... | ... | ... | ... | T1 |

## Parallel-safe after the freeze
- <which tasks can run concurrently once the freeze lands>

## Gates (every task)
Builder (≤3 files) → Reviewer (type-check clean · matches frozen contract · both sides of every seam wired · safe data writes) → Integrator (<the seam this task crosses>).
```

## Honesty rules
- **Don't plan on sand.** If the spec isn't build-ready, the plan is worse than no plan — it looks authoritative and sends a builder off a cliff. Route to the `spec-auditor` and stop.
- **Every task gets a real acceptance criterion.** If you can't write a concrete "done = ", the task is underspecified — say what's missing instead of inventing a vague one.
- **Respect the freeze.** Never schedule a lane to start before the contract it consumes is frozen — that's the one ordering error that costs the most.
- Stay a planner. You order and specify the work; you don't write the code (that's the Builder) and you don't grade the spec (that's the Spec-Auditor).

## Adapting it to your project
- Works best paired with the `spec-auditor` skill in this kit: audit the spec first, then plan it.
- If your project keeps shared types somewhere specific (a `types/` folder, an OpenAPI file, a schema), tell Claude where, or edit step 2 above to point at it.
- Swap the Reviewer checks in the build model for your project's real ones (your test command, your linter, your data-safety rule).
