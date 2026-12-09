# Claude Code Skills — Starter Kit

A short, hand-picked starting point for getting more out of [Claude Code](https://code.claude.com/docs/en/overview) with **skills**.
It has two parts: four skills we wrote ourselves (the files are in this repo) and a list of other people's skills we use every day (with links to where they come from).

---

## What is a skill?

A skill is a folder with a `SKILL.md` file in it. That file is plain Markdown with a short header:

```markdown
---
name: spec-auditor
description: Audit a spec for build-readiness... Use when the user asks "is this ready to build?"
---

# Instructions Claude follows when the skill is used...
```

Claude Code reads the `description` of every skill you have installed. When your request matches one, Claude loads the full instructions and follows them. You don't have to remember any commands: ask in plain English ("is this spec ready to build?") or type the skill's name as a slash command (`/spec-auditor`).

A skill folder can also hold extra files (reference docs, scripts, templates). Claude reads those only when it needs them.

## How do I install one?

**Option 1: copy the folder (works for the skills in this repo).**

| Scope | Put the folder here |
|---|---|
| Just you, every project | `~/.claude/skills/<skill-name>/SKILL.md` (Windows: `C:\Users\<you>\.claude\skills\<skill-name>\SKILL.md`) |
| One project, shared with your team via git | `<your-project>/.claude/skills/<skill-name>/SKILL.md` |

For example, to install every skill from this repo for yourself:

```bash
git clone https://github.com/trainingsupervisor-jpg/claude-skills-starter-kit.git
cp -r claude-skills-starter-kit/skills/* ~/.claude/skills/
```

Restart Claude Code (or start a new session), then type `/` and you should see them in the list.

**Option 2: install from a plugin marketplace (inside Claude Code).**

```
/plugin marketplace add <github-owner>/<repo>
/plugin install <plugin-name>@<marketplace-name>
```

**Option 3: use the open skills CLI (from your terminal).**

```bash
npx skills add <github-owner>/<repo>            # all skills in that repo
npx skills add <github-owner>/<repo> --skill X  # just one
```

Each entry below shows the install command its author recommends.

> **Safety tip:** a skill is instructions (and sometimes scripts) that Claude will follow on your machine. Only install skills from sources you trust, and read the `SKILL.md` first. They're short.

## Before you install anything: try the built-in skills

Claude Code already comes with a set of skills. Type `/` in a session to see what your version has. Good ones to try first:

- `/init`: writes a `CLAUDE.md` for your project so Claude knows how it works.
- `/code-review` and `/simplify`: review your current changes for bugs, then for cleanup.
- `/loop`: run a prompt on a repeating interval (e.g. `/loop 5m check the deploy`).
- `/fewer-permission-prompts`: looks at what you keep approving and suggests an allowlist.
- `/update-config`: change settings, permissions and hooks by asking in plain English.

---

## Skills we built

These are in [`skills/`](skills/). Copy them into `~/.claude/skills/` (see above). spec-auditor and planner are designed to be used together.

| Skill | What it does | When to use it |
|---|---|---|
| [**spec-auditor**](skills/spec-auditor/SKILL.md) | Grades a spec or design doc against 7 "is this really ready to build?" gates and returns a pass/fail scorecard plus a punch-list of exactly what's missing. It's a pure judge: it never rewrites your spec. | Before you hand a plan to Claude (or a person) to build. Catches the "obviously you'd just…" gaps that turn into rework. |
| [**planner**](skills/planner/SKILL.md) | Turns a build-ready spec into an ordered build plan: what has to be settled first, then small tasks (≤3 files each) in dependency order, each with a concrete "done = …" check, and which tasks can run in parallel. | Right after the spec-auditor says BUILD-READY. Ask "plan the build for spec/my-feature.md". |
| [**transcribe**](skills/transcribe/SKILL.md) | Paste one or more video links (YouTube, TikTok, Reels, X and ~1000 more sites) and get a full transcript plus a summary, saved as one markdown note per video. Runs **locally and free**: no API keys, no transcription websites. Even handles silent videos by reading the on-screen text. | "transcribe this" + a link. Needs **Python 3.10+**; the first run sets up its own environment and downloads a speech model once (~145 MB). |
| [**scout**](skills/scout/SKILL.md) | Your personal tech scout. Searches GitHub Trending, Hacker News, Hugging Face and more for new repos and AI tools that match **your** interests, scores each one with a transparent trust rubric, and saves the finds as notes plus a review to-do list. It learns your taste from what you keep or pass. | `/scout` to run it (asks your interests the first time) · `/scout capture <url>` to save a link · `/scout review` to go through the finds. |

**transcribe** and **scout** ship small helper scripts in their folders. Copy the whole folder, not just `SKILL.md`.

The loop we use for planning: **write a spec → `/spec-auditor` → fix the punch-list → `/spec-auditor` again → `/planner` → build one task at a time.**

---

## Skills we found useful

These aren't ours, so we don't copy them here. Each link goes to the original author's repo; install from there so you get their latest version.

### Start here

| Skill | What it does | Source & install |
|---|---|---|
| **find-skills** | Ask "is there a skill for X?" and it searches the open skills ecosystem and offers to install one. | [vercel-labs/skills](https://github.com/vercel-labs/skills) · `npx skills add vercel-labs/skills --skill find-skills` · browse everything at [skills.sh](https://skills.sh/) |
| **last30days** | Research mode: "what are people actually saying about X right now?" It pulls the last 30 days from Reddit, X, YouTube, TikTok, Hacker News, GitHub and the web, then writes a sourced summary. Great alongside **scout**. | [mvanhorn/last30days-skill](https://github.com/mvanhorn/last30days-skill) · `/plugin marketplace add mvanhorn/last30days-skill` then `/plugin install last30days` |
| **skill-creator** | Helps you write, test and improve your own skills. The best way to learn how skills work. | [anthropics/skills](https://github.com/anthropics/skills) (Anthropic's official examples) · `/plugin marketplace add anthropics/skills` then `/plugin install example-skills@anthropic-agent-skills` |

### Software-engineering habits: Agent Skills by Addy Osmani

A collection of about 26 skills that teach Claude how a senior engineer works, organized by development phase. It's the single most useful set we've installed. It also adds `/spec`, `/plan`, `/build`, `/test`, `/review` and `/ship` commands.
**Source:** [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) · `/plugin marketplace add addyosmani/agent-skills` then `/plugin install agent-skills@addy-agent-skills` (or `npx skills add addyosmani/agent-skills`)

The ones we lean on most:

| Skill | One line |
|---|---|
| using-agent-skills | The "map": tells Claude which of the other skills fits the task at hand. |
| spec-driven-development | Write a short spec before coding when the idea is still fuzzy. |
| planning-and-task-breakdown | Break a spec into small, ordered, checkable tasks. |
| incremental-implementation | Build in thin slices and verify each one, instead of one giant change. |
| test-driven-development | Write the failing test first; prove bugs with a test before fixing them. |
| debugging-and-error-recovery | Systematic root-cause debugging instead of guess-and-retry. |
| source-driven-development | Check the official docs (and cite them) instead of coding from memory. |
| context-engineering | Set up `CLAUDE.md` and rules files so Claude has the right context. |
| code-review-and-quality | Multi-axis review (correctness, readability, architecture, security, performance). |
| git-workflow-and-versioning | Small commits, good messages, sane branching. |
| idea-refine | Turn a rough idea into a sharp one-pager before you build anything. |

### Other favourites

| Skill | What it does | Source & install |
|---|---|---|
| **graphify** | Turns a codebase (or any folder of docs) into a knowledge graph Claude can query: "what calls this?", "how is this project laid out?". Great for getting oriented in an unfamiliar repo. | [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) · `uv tool install graphifyy` then `graphify install` (needs Python) |
| **impeccable** | Design guidance for frontend work: critique, polish, accessibility and making UI not look AI-generated. | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) · `/plugin marketplace add pbakaus/impeccable`, then install it from `/plugin` |
| **mcp-builder** | Step-by-step guide for building your own MCP server (a way to give Claude new tools). | [anthropics/skills](https://github.com/anthropics/skills) · part of `example-skills` (see skill-creator above) |
| **document skills** (pdf, docx, xlsx, pptx) | Let Claude read and create real Office files and PDFs. | [anthropics/skills](https://github.com/anthropics/skills) · `/plugin install document-skills@anthropic-agent-skills` |

### Specialist (only if it's your field)

| Skill | What it does | Source & install |
|---|---|---|
| **node** (Node.js best practices) | Modern Node.js + TypeScript patterns: native type stripping, error handling, streams, testing. | [mcollina/skills](https://github.com/mcollina/skills) · `npx skills add mcollina/skills --skill node` |
| **Scenario Blender skills** | A family of expert Blender skills (modeling, sculpting, rigging, animation, lighting and more) for driving Blender from Claude through Python or an MCP bridge. | [scenario-labs/skills](https://github.com/scenario-labs/skills) (MIT; the Blender skills live under `skills/dcc/blender`) |

---

## Where to go next

- Official docs on skills: <https://code.claude.com/docs/en/skills>
- Browse community skills: <https://skills.sh/>
- License: the skills in `skills/` are MIT-licensed (see [LICENSE](LICENSE)). The skills in "Skills we found useful" belong to their authors and keep their own licenses.
- Write your own: install **skill-creator** and say "help me make a skill that…". The best skills come from something you keep explaining to Claude over and over.
