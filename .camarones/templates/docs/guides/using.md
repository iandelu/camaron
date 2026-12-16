---
type: guide
title: Using Camarón
description: How to use Camarón day to day — install, the first run, joining a team, documenting unit by unit, reviewing, sharing, the board, health, keeping the docs current and starting over — first in the desktop app, then the command that does the same.
tags: [onboarding, workflow]
x-owner: human
---
# Using Camarón

> **TL;DR:** Install the kit, run `camaron app`, pick the folder with your repos. A first pass needs no AI. Then let
> your agent document one unit at a time (or several at once), review in the portal what it wrote, confirm what is
> right and share with the team. When the code changes, the kit tells you which pages fell behind.

## The idea in one minute

Camarón is a **project brain**: one versioned place, `cam-docs/`, where the code, the architecture, the domain and the
decisions of a multi-repo project are explained for people and for AI agents.

1. **Installing already gives value, without AI.** The kit detects your repos and writes, from static analysis, the
   project's home page, a page per repo (endpoints, data, states, messages, env vars), the libraries and their known
   vulnerabilities, a first C4 draft and the plan.
2. **Then the AI completes it**, one **unit** of work per session: discovery of each repo, interviews, architecture,
   domain, data, flows, decisions, translations.
3. **Everything the AI writes stays reviewable**: a draft until a person confirms it, with the code it comes from
   (`x-sources`), and suspect as soon as that code changes.

Three ways in, the same commands underneath: the **desktop app** (`camaron app`) to operate, the **portal** to read
and review, and the **terminal** (`camaron`, the wizard, or any command) for everything, scripts and CI included.

<!-- tour:app -->

## First run

**Requirements:** git and Node.js 22 or newer; `uv` (the launcher installs it); Claude Code or Codex signed in for the
AI sessions (OpenCode and Gemini CLI work too). Docker is optional.

**Install the kit once per machine** — one line, no clone:

```sh
curl -fsSL https://raw.githubusercontent.com/iandelu/camarones-documenter/main/install-global.sh | sh
```

On Windows, the PowerShell line in the README does the same. The `camaron` command lands on your PATH.

**Open the app** in the folder that holds your repos, or anywhere:

```sh
camaron app
```

The first time it downloads Electron (about 100 MB) into `~/.camarones/desktop`. **Pick a folder**, check what it
found, **Continue**, and follow the first-run wizard: repos, tools, install, stack, a first architecture draft, ready.
It lands on the **Summary** with the next step. Prefer the terminal? `camaron` in that folder opens the same steps in
the wizard; you can switch between them halfway.

<!-- go:flow -->

## Joining your team

When your team already has a `cam-docs` repo, either door of the app's start screen gets you there: **Pick a folder**
on your repos asks whether the team already keeps its docs in a `cam-docs` repo (answer **Yes** and paste its URL), or
**Join my team's documentation** asks the URL, then the folder where your repos are. From a terminal:
`camaron join <url> [folder-with-your-repos]`. The kit clones it, or reuses the copy you already have, and only prepares
your machine — the team already chose the repos, the stack, the architecture and the plan, a join changes none of it, and
the sessions go on where they were. Repos are found by their remote, not their folder name: a clone you keep under
another name is linked under the team's name instead of cloned again. Leaving a tool out at the join only affects your
machine.

What came with the team's repo and runs code or steers agents (hooks, MCP servers, settings, skills, plugins) waits
until you approve it on your machine: **Settings › Trust**, or `camaron trust`.

<!-- go:settings/trust -->

## A normal day

1. **See the next step** — the app's **Summary**, or `camaron plan next`.
2. **Do a unit with your agent** — **Start with Claude Code** (or Codex) opens it as a terminal on the Plan's canvas,
   on that unit only, where you type to the agent. Close it whenever you like: the unit pauses and **Continue** picks
   the conversation up.
3. **Or do several at once** — **Plan › Run the ready ones** (`camaron run --parallel 2`): each unit in its own copy of
   `cam-docs`, merged when it ends. **Autopilot** (`camaron autopilot`) goes one by one, unattended.
4. **Read and review** what it wrote — **View portal**, then Review.
5. **Upload** — **Docs › Upload changes** or `camaron push` (or **Sync with the team**, `camaron share`, to bring in and upload).

Each unit ends with a local commit in `cam-docs` and a handoff note, so the next session — yours or a colleague's —
knows what was checked, what was not and what comes next.

<!-- go:plan -->
<!-- tour:plan -->

## Reviewing and confirming

AI drafts are useful but unverified. In the portal:

- **Review** lists what waits for a person: drafts, pages to reconfirm, reviews an agent is waiting for. Tick several
  and **Confirm the n**.
- On a page, **Confirm as correct** signs it with your name: agents treat it as the truth from then on.
- **Request a change** leaves a comment for the next AI session (or creates a board item with the page linked).
- **Edit** changes it yourself; a confirmed page you edit needs re-confirmation.

From a terminal: `camaron confirm <page> --by <name>`, `camaron feedback <page> "<what is wrong>" --by <name>`,
`camaron status`.

<!-- portal:#/review -->

## Working with the team

`cam-docs` is a normal git repo. Opening a project — the desktop app's window or the terminal wizard — brings in the
team's work by itself and never uploads. If the team's changes clash with yours it changes nothing and names the files;
offline, the project still opens and says you are working with the latest you brought in. It also looks for the team's repos
on this machine without cloning: a repo missing here, or a folder holding something else in its place, is said in the
Summary. Setup and `camaron sync` never touch a clone of yours with unsaved changes or on another branch than the team's. After a bring-in the C4
explorer rebuilds itself if it is stale (a model with errors keeps the explorer you had), and the code graphs of repos whose HEAD moved rebuild in the background in the
app (the terminal wizard only says how many are out of date; `camaron pull` rebuilds them).

Checkpoints stay local and uploading is a step you take, with three actions in the team strip of **Docs** (the app), **Plan › Team sync**
(the portal) and **🤝 Team: bring in, upload or sync with the team** (the terminal wizard):

- **Bring in changes** (`camaron pull`) — the team's work rebased in; yours is not uploaded.
- **Upload changes** (`camaron push`) — a checkpoint, then yours pushed. It refuses when the team has new changes: bring
  them in first, or sync with the team.
- **Sync with the team** (`camaron share`) — bring in, then upload.

A line says how far apart you are (n to bring in · m to upload · last time …) and the useful action is the primary
button. **Upload on save** (`camaron share --auto on`) uploads after every checkpoint, on this machine only. A conflict is
undone and nothing is touched; something that looks like a secret is never pushed.

No team repo yet? Paste its URL in **Docs › The team's repo** (`camaron remote <url>`); your first upload publishes it.

## The board and stories

The board lives in `cam-docs/backlog/`, next to the docs, and Backlog.md can read it. Turn it on with **Board › Turn
the board on** (`camaron board init`).

- **Write a story** in the portal's **Stories**: *As / I want / so that*, the files and pages it touches, an INVEST
  verdict, and subtasks in **waves** that never touch the same files. Nothing is saved until you approve.
- **Move cards** in the app's Board or the portal's. Moving into In Progress checks dependencies and collisions first.
- **What can start now** for an agent or a person: `camaron board next --n 3`; the open work in waves:
  `camaron board waves`.

<!-- go:board -->
<!-- portal:#/stories -->

## Health, libraries and vulnerabilities

**Quality** in the app is the project's health without AI — machine, docs and code — with a verdict, a state per area
and a row per repo (SonarQube gate, coverage, vulnerabilities, debt). **Check everything** refreshes it
(`camaron health --refresh`). A missing tool has its **Install** button there.

**Libraries** (the third view of Quality, `#/quality/libs`) lists every dependency with the version the repos use. **Scan for vulnerabilities** checks them against
OSV's offline database (`camaron inventory --cves`; nothing leaves your machine). **Look for newer versions** asks the
public registries for each one's latest stable version (`camaron inventory --latest`; library names leave your
machine, your own never). **Update ▾** proposes the latest version, or the one that fixes its advisories, and makes a
branch in that repo (`camaron bump`), without committing or pushing; in a Maven module it changes the parent pom of the
same repo, where the version is set.

SonarQube: save a token in **Settings › Tokens** and the health check reads each repo's gate, coverage and issues.

**Code risk** comes from git alone (`camaron insights`), with no AI. It marks hotspots, the production files that change
most, and bug magnets, the files with repeated fixes. The pages in `docs/quality/insights/` carry counts and never names.

To ask per file, run `camaron insights risk <repo:path>` or `--repo X`. With `--json`, and in the `code_risk` tool, the
answer can name an owner.

If git fails on a repo, `camaron insights` says so, measures the others and exits 1. The repo keeps its last result.
A page in `docs/quality/insights/` that the kit did not write is never rewritten.

Tune the measure under `insights:` in `.camarones/workspace.yaml`. Unknown keys are ignored.

| Key | Default | What it does | Example |
|---|---|---|---|
| `months` | `6` | Months of history that count for hotspots and bug magnets. | `months: 3` |
| `ownership_months` | `24` | Months of history that count for file owners. | `ownership_months: 12` |
| `exclude` | `[]` | File paths to leave out. `*` also crosses folders. | `exclude: ["src/generated/*"]` |
| `fix_words` | `[]` | Extra words that mark a commit as a fix. | `fix_words: [patch]` |
| `aliases` | `[]` | Emails that are one person, one list per person. | `aliases: [[ana@acme.io, ana@home.io]]` |
| `bots` | `[]` | Names or emails that never own a file. | `bots: [ci-bot]` |

<!-- go:quality -->
<!-- go:quality/libs -->

## Keeping the docs current

When the code moves, the docs follow:

- `camaron changes` lists what changed in the repos since the docs were written; **Plan › Keep it current** opens a
  session that updates the affected pages.
- **Quality › Outdated pages** (`camaron fresh`) lists pages whose cited code changed or disappeared; **Still holds**
  acknowledges one, **Add a unit that refreshes them** queues the work.
- In CI, `camaron ci` writes a job per service repo that comments on each pull request which pages it leaves out of
  date, without AI; `camaron pr propose <url>` lets an agent propose the doc changes in a PR of `cam-docs`.
- `camaron arch-verify` checks the C4 model against the code: each element's and relation's evidence state (`fresh`,
  `suspect`, `broken`, `no-evidence`, `unchecked`) and the drift; a `no-evidence` item a person confirmed
  (`#confirmed`) says so and is no finding. A relation is backed by its own `code` anchor or by what the code shows
  between its two ends: the code graph (`camaron graph`) between the components of a repo, the
  `arch-draft` scan between containers. It lists what is in the code but not in the model, files two sibling elements
  both cover, and the folders no element covers, offered as candidate components. It also names what it cannot compare:
  a repo with no graph (the relations between its components stay `unchecked`), a repo not cloned here (its relations
  stay `unchecked` and its container is listed as not compared), a scan that fails (the relations it would compare
  stay `unchecked`; a person's never do), a datastore or broker no single element names by technology or title, and a
  graph built at another commit. `--ack FQN… --by NAME` takes today's code as an element's reference; a name the model
  does not have exits 1.
- `camaron check` is the gate: broken links, diagrams that do not render, secrets, structure, and the C4 findings of
  `arch-verify` as warnings. `check --strict` makes `broken`, `no-evidence`, drift and unreadable evidence entries
  (`code` or `evidence`) errors; `suspect`, `unchecked` and a missing or stale graph stay warnings.

## Coding with Camarón

Open Claude Code or Codex in the workspace and ask for a change: the agent starts the `cam-task` skill (with
`cam-difficulty`, `cam-verify`, `cam-ship` and `cam-retro` behind it), whose first step is `camaron change start`: the
change goes on its own branch, `cam/<id>-<slug>`, in each service repo, and the docs in their own `cam-docs` worktree
(`.cw/<id>`); your `cam-docs` checkout and its board never switch branch. Each step records its phase
(`camaron change phase`).

- **Docs first.** The agent reads `cam-docs` and summarises what it says, with citations, before touching code.
- **Difficulty.** Low (0–2), medium (3–5) or high (6+). A low change gets a short plan, a medium one a plan you approve,
  a high one a spec, a plan and a proposed split into draft board items.
- **Test first, then verification.** The agent runs the repo's own build, tests and linters plus `camaron check`.
- **Guardrails and impact.** The gate (`camaron guard gate`: forbidden paths, gitleaks, dependencies, Sonar), pages the
  change leaves stale (`camaron pr fresh`) and the trust rules, then the impact on the docs, the contracts and the board.
- **One question.** "Open the PRs?" If you say yes it opens a draft code PR per repo and a draft docs PR that link each
  other, and records them in the change (`camaron change link`). The kit never merges. The agent moves its own
  card by running the change commands: In Progress at `camaron change start`, In Review at the first
  `camaron change link`; Done is yours: `camaron change close` moves it once you merged (`--abandon`: back to Ready).

With superpowers installed, its brainstorming, plans, TDD and debugging skills are used for those steps, inside the
change's own branches and worktree.

To adapt the workflow to your team:

- `camaron skills list` shows where each skill comes from (kit, team, team-only) and whether the kit's version changed
  since your copy. `fork NAME` makes a team copy, `diff NAME [--kit]` shows what you changed, `reset NAME` returns to the
  kit's (your copy is kept in `.camarones/skills/.reset/`).
- A team copy lives in `cam-docs/.camarones/skills/<name>/`, wins over the kit's and survives upgrades. Each machine
  approves an edited copy once in `camaron trust`, and `camaron doctor` warns when the kit's version of a forked skill
  moved on.
- Lessons go in as notes: `camaron skills note SKILL TEXT --source retro|review|board`, read back with
  `camaron skills notes [SKILL]`. They live in `docs/.work/skill-notes/`.
- Every skill has two switches. `camaron skills disable|enable NAME` turns it off or on for the whole project
  (`skills: {off: [...]}` in `workspace.yaml`; it is no longer rendered into `.claude/` and `.agents/`); add
  `--machine` to turn it off for you only (a `Skill(NAME)` deny rule in Claude Code's local
  `.claude/settings.local.json`: the agent stops using it, typing `/NAME` still runs it, and the team's files do not
  change).
- Optional skill packs, off until someone adds them: `camaron skills add ponytail` (the smallest change that solves the
  task, plus review and audit; MIT) and `camaron skills add impeccable` (frontend design; Apache-2.0; its launcher
  downloads a checksummed binary the first time it runs). Each is fetched at the commit the kit pins, copied with its
  licence into `.camarones/skills/`, recorded in `.camarones/skills.lock` and approved once per machine in
  `camaron trust`; `camaron skills remove PACK` takes it out (a folder the team edited stays).

`camaron change` does the change's bookkeeping, without AI, and keeps its record on this machine
(`.camarones/.cache/changes/<id>.json`):

- `camaron change start "<title>" --item WI-n` checks everything first (the repos are there and have no uncommitted
  work, the card may start), then creates the branch in each repo (the item's repos, or `--repo`; a clean feature
  branch you already have checked out is adopted), opens the docs worktree, moves the card **In Progress** and lists
  the docs to read, with their trust (`--files repo:path` adds the pages that cite those files). A refused start says
  why; `--force` starts it anyway.
- `camaron change phase [ID] PHASE` follows the steps (`docs`, `assess`, `plan`, `code`, `docs-update`, `verify`,
  `ship`, `retro`), forward only; `camaron change status` shows each open change and its next step.
- `camaron change link [ID] URL [--repo NAME|docs]` records a PR: the card goes **In Review**.
- `camaron change close ID` checks with git that every branch is merged into its base: the card goes **Done**.
  `--abandon` puts it back in **Ready**. Both remove the docs worktree; the branches stay.

ID can be left out inside a change's branch, or when only one change is open. Opening the PRs themselves comes in a
later version.

## Guardrails

`camaron setup` (and `repair`) puts guardrails in every repo of the project and in `cam-docs`, so nothing depends on
the AI remembering a rule. They live in each repo's own git config and in Claude Code's local settings: no tracked file
is written into a service repo.

- **Git hooks.** A commit message loses an AI co-author trailer or a "Generated with Claude Code" line, a push that
  still carries one is refused, and staged secrets stop the commit (gitleaks). Pushing `cam-docs` runs `camaron check`
  and stops on an error. A repo that already has hooks (husky, pre-commit, Git LFS) keeps them: they run right after the
  kit's. A false positive: `git commit --no-verify`.
- **Claude Code attribution** is off in each repo's `.claude/settings.local.json` (kept out of git) and in the workspace
  folder's.
- `camaron guard status` says what is on; `camaron doctor` lists what is off and `camaron repair` puts it back;
  `camaron guard uninstall` gives the repos their own hooks back. `guard: {install: false}` in `workspace.yaml` leaves
  the project out of setup and repair.
- `camaron guard gate [--repo NAME] [--base REF] [--latest]` is the gate a change must pass, read from its commits
  against the base branch: no AI trailer, no secret in the commits, no `.env*`, key or `secrets/` path, no **new** high
  or critical vulnerability in the lockfiles it touches, a green Sonar quality gate (when the repo has a Sonar project),
  and, with `--latest` or `guard: {outdated: true}`, no library it adds or bumps a major version behind (that one sends
  library names to the public registries). A check that could not run (no gitleaks, no Sonar token, no OSV-Scanner) is
  **not run**, never green. Exit 0 green, 1 red, 3 nothing failed but a check did not run.

## Costs and KPIs

- **Plan › Plan from zero** (`camaron plan cost`): tokens, hours and API-equivalent dollars the plan took, for the
  whole team, by phase and by unit.
- The portal's **Quality › KPIs** (`camaron kpis`): confirmed share, pages out of date, searches with no answer, AI
  cost by month, and the questions nobody found — one click turns each into an open question for the next interview.
- **Golden questions** (`camaron eval`): questions the docs must answer, approved by a person, asked to an agent that
  can only read the docs. **With and without cam-docs** (`camaron ab`) asks the same question twice to show what the
  docs save.

<!-- portal:#/kpis -->

## Starting over and uninstalling

- **Docs written by an older kit:** **Plan › Start the docs again** — **Redo** reopens every finished unit for review
  (nothing deleted); **Wipe and start over** tags `cam-docs` in git, deletes what was generated and restarts the plan,
  keeping interviews, confirmed pages and the board (`camaron docs reset --redo | --wipe`).
- **Uninstall a project:** **Settings › Kit › Uninstall this project** — **See what it would remove** first. It stops the
  portal, zips `cam-docs` into the system's temporary folder, removes what the kit added to each repo and the workspace
  folder (also inside your own `.claude/` and `CLAUDE.md`), and deletes `cam-docs`. The repos end exactly as in their last commit (`camaron uninstall`).
- **Update the kit:** **Settings › Kit › Update the kit** (`camaron self-update`) updates every project on this machine at
  once and restarts the app.

<!-- go:settings/kit -->

## When something fails

| Symptom | First thing to try |
|---|---|
| A tool is missing or the wrong version | **Quality › Requirements and tools**, or `camaron doctor` |
| A kit file or link was edited or deleted | **Settings › Kit › Repair the kit's files**, or `camaron repair` |
| Your own `.claude/` or `CLAUDE.md` was already in the workspace folder | Nothing to do: setup and **Repair** link the kit's entries inside your folder and import its rules into your `CLAUDE.md`; a file of yours that cannot be combined is listed as yours and kept |
| A private repo will not clone | Save a token in **Settings › Tokens** and **Clone or pull the repos** |
| An agent session left a unit half done | **Plan**, open the unit, **Continue** (or **Start over**) |
| A run's unit is blocked after merging | Its `integrate:<unit>` unit resolves it; or **Retry** |
| The portal will not show a button you expect | It runs nothing on your machine: do it in the app |

The [app guide](app.md#when-something-fails) has the app's own messages.
