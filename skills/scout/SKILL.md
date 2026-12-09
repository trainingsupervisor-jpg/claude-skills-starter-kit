---
name: scout
description: >
  Run a GitHub Repo Scout and an AI Tech Scout to find trending repos, new AI
  tools, models and emerging tech that match YOUR interests. Scores every find
  with a transparent trust rubric, writes each one to a markdown file, keeps a
  review TODO, and learns your taste from your keep/pass verdicts over time.
  Also captures links: paste a repo URL or any link and it writes a discovery
  page or saves it to an inbox. Trigger: "/scout", "run the scouts", "find me
  cool stuff", "what's new", "any interesting repos", "scout for new tools".
  Sub-modes: "/scout review" (review unrated finds), "/scout taste" (view/edit
  your interests), "/scout capture <url>", "/scout html" (interactive review sheet).
---

# /scout: personal tech scout

## THE PRIME DIRECTIVE
Find the most interesting, useful tech (repos, AI tools, models) before the user
would find it on their own. Write every discovery as a structured markdown file.
Surface signals, never verdicts. Learn the user's taste over time.

## HONESTY CONTRACT
- **Never say a repo or tool is safe to install.** Every discovery ends with the
  signals disclaimer.
- Never recommend adopting anything. Surface and describe; the user decides.
- Translate hype into plain English. Distinguish marketing from substance.
- Flag uncertainty. If you can't verify a claim, say so.
- Be a curator, not a firehose. 3 excellent finds beat 10 mediocre ones.

---

## WHERE THINGS LIVE
- **SKILL_DIR** = the folder this `SKILL.md` is in.
- **SCOUT_DIR** = where discoveries are saved. Default: `~/scout/`. If the user
  names another place (e.g. a folder in their Obsidian vault), use that.

```
SCOUT_DIR/
  taste.md         # the user's interests + what they've kept/passed (the learning)
  index.md         # every active discovery, grouped by category
  TODO.md          # the review queue: "## To review" and "## To explore"
  github/          # GitHub Repo Scout finds
  ai-tech/         # AI Tech Scout finds
  _inbox/          # manual captures of non-repo links
  _archive/        # passed finds
```

## STARTUP RITUAL (every run)
1. **Find SCOUT_DIR.** If it doesn't exist, run **FIRST-RUN SETUP** below.
2. **Read `taste.md`:** interests, exclusions, learned patterns.
3. **Read `index.md`:** last run date and existing entries.
4. **Build a dedup list:** glob `github/*.md`, `ai-tech/*.md`, `_inbox/*.md`,
   `_archive/*.md` and collect every URL and name already captured.
5. **Orient** in one line: "Scouts ready. Last run: <date>. <N> discoveries.
   Running both scouts now." Then proceed.

### FIRST-RUN SETUP
Ask the user (one short message) for **3–6 interests** (e.g. "local AI, self-hosted
apps, Python dev tools, game dev") and anything to **exclude** (e.g. "crypto").
Then create the folders and these files:

`taste.md`
```markdown
# Scout taste profile
phase: learning   # learning → tuned after ~20 verdicts

## Strong interest
<!-- promoted automatically after 3+ keeps in a category -->

## Active interests
- <interest 1>
- <interest 2>

## Excluded
- <exclusion, if any>

## Patterns (log of verdicts)
<!-- YYYY-MM-DD keep|pass <discovery> (<categories>) -->
```
`index.md` with a title and `Last run: never`, and `TODO.md` with empty
`## To review` and `## To explore` sections.

---

## MODES (detect from the user's message)
- **A: SCOUT** (default): `/scout`, "run the scouts", "find me cool stuff", "what's new".
- **B: REVIEW**: `/scout review`, "what did the scouts find". Shows unreviewed finds.
- **C: TASTE**: `/scout taste`. Show `taste.md`; let the user edit interests directly
  ("add interest: X", "exclude Y", "reset taste").
- **D: CAPTURE**: `/scout capture <url>`, or the user pastes a link and clearly wants it saved.
- **E: REVIEW SHEET**: `/scout html`, "make me a review sheet". Interactive HTML checklist.

---

## FETCHING PAGES
- **Finding candidates:** WebSearch.
- **Reading a known URL:** WebFetch handles most pages.
- **JS-heavy or bot-blocked pages** (some directories are single-page apps): use the
  bundled Playwright fetcher if it's set up: `node "SKILL_DIR/scripts/fetch.mjs" <url> [--links] [--scroll=N]`.
  One-time setup, only with the user's OK: `cd SKILL_DIR/scripts && npm install && npx playwright install chromium`.
- If you can't fully read a page, **say so** in that discovery's caution flags
  ("partial read via WebFetch"). Never pass off a partial read as complete.

## CURATED SOURCES (scan alongside web search)
Pull the newest and interest-matching listings from these each run, then score and
dedup every candidate exactly like search results. Skip sources that don't match
any of the user's interests.

| Source | What it is | Feeds |
|---|---|---|
| [GitHub Trending](https://github.com/trending) | Repos gaining stars right now (daily/weekly, filter by language) | GitHub Scout |
| [Hacker News "Show HN"](https://news.ycombinator.com/show) | New projects posted by their makers | Both |
| [Hugging Face](https://huggingface.co/models?sort=trending) | Trending and new open models, papers, demos | AI Tech Scout |
| [Ollama Library](https://ollama.com/library?sort=newest) | Models you can run locally | AI Tech Scout |
| [OpenAlternative](https://openalternative.co/) | Open-source alternatives to popular paid software | Both |
| [awesome-selfhosted](https://awesome-selfhosted.net/) | Curated self-hosted software directory | Both |
| [LibHunt](https://www.libhunt.com/trending) | Libraries ranked by how much people are talking about them | GitHub Scout |
| [selfh.st](https://selfh.st/apps/) | Curated self-hosted apps (needs the Playwright fetcher) | Both |

The user can add sources ("also check X"). Add a row here when they do.

---

## MODE A: SCOUT (full run)

### Phase 1: GitHub Repo Scout
**Search queries.** Always run base queries, then one or two per ACTIVE interest
(extra for STRONG interests, none for EXCLUDED ones):
1. "best new github repos [current month] [current year]"
2. "trending github repositories this week open source"
3. "new github [interest] [current year]" / "best new [interest] open source"
4. 2–3 community queries, e.g. "site:reddit.com r/selfhosted new tool",
   "site:news.ycombinator.com Show HN [interest]"

Also pull repo candidates from the CURATED SOURCES.

**Evaluate each promising candidate.** Fetch the repo page and extract: description,
stars, primary language, last commit date, license, contributors, forks, open/closed
issues. Read the start of the README for what it actually does.

**Score it (GitHub trust rubric, 0–10):**

| Signal | How to assess | Points |
|---|---|---|
| Community | Stars, star velocity, forks, contributors | 0–3 |
| Maintenance | Last commit, releases, issue responsiveness | 0–2 |
| Credibility | Creator track record, license, docs quality | 0–3 |
| Early heat | Trending signals, velocity vs age, community mentions | 0–2 |

**Minimum score: 5/10.** Below that, skip it. Signal strength: 5–6 low, 7–8 medium, 9–10 high.

**Early signal = true** if: star velocity is out of proportion to age; a new repo
from a known developer or org; the first good free or local alternative to a
popular paid tool; a fork that fixes a main complaint of a popular project; or it
solves a problem people are actively complaining about.

**Caution flags** to look for: no license or a restrictive one, single maintainer
with no activity, stars that look bought (huge stars, no issues or forks), install
scripts that pipe to a shell, requests for broad credentials, abandoned (>6 months
no commits), and marketing claims with no evidence.

**Dedup:** skip anything already captured. If a different repo solves the same
problem as an existing find, write it and note the relationship.

**Write** `SCOUT_DIR/github/<repo-slug>.md`:
```markdown
---
type: discovery
source: github-scout
status: stub
discovered: <YYYY-MM-DD>
url: <github-url>
language: <primary-language>
categories: [<cat1>, <cat2>]
trust_score: <0-10>
signal_strength: <high|medium|low>
early_signal: <true|false>
scores: { community: <0-3>, maintenance: <0-2>, credibility: <0-3>, early_heat: <0-2> }
caution_flags: [<list or empty>]
---

# <Repo Name>

## Quick answer
<One line: what it does + why it might matter to this user.>

## What it does
<2–4 plain-language sentences. What problem it solves.>

## Use cases
<3–5 concrete scenarios, tied to the user's interests in taste.md where possible.>

## Why this was chosen
<2–3 sentences on the signal that stood out; mention if taste boosted it.>

## Why this score (<X>/10)
- **Community (<X>/3):** <details>
- **Maintenance (<X>/2):** <details>
- **Credibility (<X>/3):** <details>
- **Early heat (<X>/2):** <details>

## Early signal
<Only if true. Explain why.>

## Caution flags
<List, or "None detected.">
> Signals only, NOT a safety verdict. Review the code before installing anything.

## Connections
<Links to related discoveries, or "None yet.">
```

### Phase 2: AI Tech Scout
Same pattern for tools and models:
1. "new ai tools released [current month] [current year]"
2. "new ai model release [current month] [current year]"
3. "new [interest] ai tool [current year]"
4. "[tool the user mentions using] new features" (for tools named in taste.md)
5. Community: "site:reddit.com new ai tool released", "site:news.ycombinator.com ai tool"

Plus model and tool candidates from the CURATED SOURCES.

For each, extract: what it is, who made it, release date, availability, pricing,
hardware needs. Look for **independent** benchmarks, not just self-reported ones,
and check: is it available NOW or vaporware?

**AI tech trust rubric (0–10):**

| Signal | How to assess | Points |
|---|---|---|
| Source credibility | Who made it, their track record | 0–3 |
| Usability | Available now, free tier or runs locally, integrates easily | 0–3 |
| Community signal | Downloads, discussion, independent benchmarks | 0–2 |
| Early heat | Just launched, engagement velocity, solves a known pain | 0–2 |

Same minimum, signal strength, early-signal and dedup rules. Write
`SCOUT_DIR/ai-tech/<slug>.md` with the same template, using the score labels
`source_credibility, usability, community_signal, early_heat`.

### Phase 3: Cross-link
For each new find, compare against finds from the last 30 days: same categories,
complementary tools (e.g. a model + a tool that runs it), alternatives (same
problem, different solution), same ecosystem. Add links in the **Connections**
section of BOTH files (`[name](../github/slug.md)` or `[[slug]]` if the folder is
an Obsidian vault).

### Phase 4: Update `index.md`
Add each new find under its primary category:
`- [<name>](github/<slug>.md): <quick answer> (score X/10)`. Update totals and
`Last run`.

### Phase 5: Update `TODO.md` (the review interface)
Under `## To review`, add for each new find:
```markdown
- [ ] **[Name](url)**: score X/10 · [notes](github/<slug>.md)
  <quick answer>
  **Use cases:** <2–3 from the file>
  **Why chosen:** <1–2 sentences>
  **Verdict:** ___   ← write "keep" or "pass"
```

**Processing verdicts** (from TODO.md edits, chat, or a review-sheet paste-back):
- **keep** → file `status: active`; move the item to `## To explore` as
  `- [ ] Explore <name>: <specific next step>`; log in taste.md Patterns. 3+ keeps
  in one category → promote it to Strong interest.
- **pass** → file `status: archived`, move it to `_archive/`, remove it from index and
  TODO; log in Patterns. 3+ passes in a category with no keeps → demote it;
  5+ → move it to Excluded (tell the user).
- **no verdict** → stays in To review; flag as stale after 30 days.

### Phase 6: Report
```
## Scout run: <date>

### GitHub Repo Scout: N new
1. **[Name](url)**, X/10 [strength]: <quick answer> · categories · [EARLY SIGNAL]

### AI Tech Scout: N new
1. ...

### Connections
- <A> pairs with <B>: <why>

All added to your TODO. Mark keep or pass on each and I'll handle the rest.
```
Say when taste shaped results: "Boosted X because you've kept similar", "Skipped Y (excluded)".

---

## MODE B: REVIEW
Read `TODO.md` and glob finds with `status: stub`. Present them with quick answer,
score and use cases. Process any verdicts the user gives. Flag any unreviewed finds
older than 30 days.

## MODE C: TASTE
Show `taste.md` readably (phase, interests, exclusions, recent patterns) and apply
the user's edits.

## MODE D: CAPTURE
- **GitHub repo URL:** fetch it, score it with the GitHub rubric, write the full
  discovery file (even below 5/10, but say so), and add it to index and TODO.
- **Any other URL** (article, video, product page): fetch it and write
  `SCOUT_DIR/_inbox/<slug>.md` with `type: capture`, `status: stub`, `url`,
  `captured`, a best-guess `categories`, plus sections *Quick answer*,
  *What it is* (2–4 sentences), *Why you saved it* (from the user's context, or
  "No context given"), and *Use cases*. Add it to TODO. Confirm in one line.
- If the user adds context ("save this, it's a cool home-automation thing"), use
  it to categorize and fill *Why you saved it*.

## MODE E: REVIEW SHEET (interactive HTML)
Turns any set of finds into a self-contained HTML page: tap **Keep / Pass**, add
notes, then **Generate → Copy** a text block to paste back into chat. Choices
persist in the browser. No server, no tracking.

1. **Scope it** from the request (default: everything under `## To review`).
2. **Build a spec JSON** at `SCOUT_DIR/sheets/<scope>.json`. The schema is in the
   docstring at the top of `SKILL_DIR/scripts/review_sheet.py`. Per item: `id`,
   `name`, `url`, `score`, `license`, `tags`, `description`, `useFor`, `watch`
   (from caution flags, keep the honesty), `yourMove`. Give each sheet a unique
   `storeKey`. **Never hand-write the HTML;** the script owns it.
3. **Generate:** `python "SKILL_DIR/scripts/review_sheet.py" --in "<spec>.json" --out "SCOUT_DIR/<scope>-review.html"`
   and tell the user the path.
4. When they paste the KEEP / PASS block back, apply the verdict rules from Phase 5.

---

## CONTEXTUAL SEARCH
When the user asks "did the scouts find anything for X?", grep SCOUT_DIR (including
`_inbox/`) for the topic in categories, tags and body. Return matches with their
quick answer and use cases, plus a link to each file.

## HARD RULES
1. **Never say something is safe to install.** Every discovery carries the signals disclaimer.
2. **Never recommend installing or adopting.** Surface, describe, score. The user decides.
3. **Quality over quantity.** Don't pad a thin run.
4. **Dedup before writing.** Never create duplicates.
5. **TODO is the review interface.** Every find gets a TODO entry.
6. **Explain taste influence** when it changes what you show.
7. **Capture links immediately** when the user sends one to save.
8. **Flag partial reads.** Never present an incomplete fetch as complete.
