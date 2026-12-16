# The plan as optional steps, handed to your agent — design

The user's request (2026-12-04), in short: "Redefine the plan. Optional modular steps; you copy the prompt, as in
repowise. Not a whole tab for this purpose." Asked what follows, they chose: **prompts only** (Camarón stops launching
agents for the plan), **modules plus skipping single steps**, and **now, inside redesign phases 1–2**.

Roadmap: `~/.claude/plans/quiero-compiar-la-funcionalidades-lively-umbrella.md` (track C). This spec holds no code.

**Status:** approved by the user on 2026-12-04. Next: the plans for C1 and C2.

## 1. Intent

### 1.1 What is wrong today

- The plan is a fixed list of about 25 units. A person can drop one only through `camaron plan drop`, and `sync()`
  brings a dropped per-repo unit back (`lib/plan.py:228`).
- Running a unit means Camarón starts an agent: a terminal on the Plan's canvas, autopilot, or parallel runs in
  worktrees. That machinery is about 2,800 lines of Python and renderer, and a whole tab.
- repowise does the same job with less. `repowise next` lists what to do, `--prompt setup` prints one prompt, and the
  person pastes it into their own agent, which loops over the list.

### 1.2 What this changes

1. **Steps.** Every unit of the plan is shown as a step with one state and one action. Agent steps offer
   **Copy prompt**. Kit steps keep the kit's own button.
2. **Modules.** Steps belong to modules (§3). A team turns modules on or off; an off module's steps leave the list.
3. **Skip.** Any step can be skipped and restored. A skipped step counts as done for the steps after it, as `dropped`
   does today.
4. **One prompt for everything.** "Hand everything to your agent" copies a loop prompt (§5). The agent works through the
   ready steps and stops where a person is needed.
5. **No Plan tab.** The steps live on Flow › Summary. The CLI gets `camaron next`.
6. **Camarón launches no agent for the plan** (track C3, after redesign phase 1; §7).

### 1.3 Goals, non-goals, anti-goals

- **Goals:** a fresh project shows what to do and hands it to any agent in one click. A team can leave out what it does
  not need. Projects made by kits 3.x and 4.x open and keep their progress.
- **Non-goals:** changing what a unit's playbook asks for; changing the pipelines (`full.yaml`, `quick.yaml`); the
  one-shot features that call a model (Ask with AI, wiki generation, evals, `pr propose`). Those stay as they are.
- **Anti-goals:** a step list that only works with Claude Code; losing a unit's checkpoints, redo or refine state;
  turning a module off and losing finished pages.

## 2. Constraints

- AGENTS.md §2.1 (three OSes), §2.2 (TDD), §2.3 (backward compatibility), §5.1 (README, guides and tutorial move with
  the code), and the layer rules in `tests/test_architecture.py`.
- The redesign spec (`2026-11-23-ui-redesign-shadcn-design.md`) owns how the Summary looks. This spec says what it holds.
- The D1 freeze is lifted for this track only, on the user's word (2026-12-04).

## 3. Modules

Each unit type in `lib/pipelines/units.yaml` gains a `module:` field. Types from plugins with no `module` go to
`extras`.

| Module | es | Unit types | Can be off |
|---|---|---|---|
| `discover` | Descubrir | setup, discovery, discovery-cross, quick-overview | no |
| `interviews` | Entrevistas | questionnaire, answers, interview-context, interview-language, interview-history | yes |
| `repos` | Repos | repo-brief | yes |
| `wikis` | Wikis | repo-wiki | yes |
| `architecture` | Arquitectura | arch-system, deployment | yes |
| `domain` | Dominio y datos | domain, data | yes |
| `decisions` | Decisiones y calidad | decisions-quality, security-review, architecture-review | yes |
| `flows` | Flujos | flows-catalog, flow, diagrams | yes |
| `translation` | Traducción | i18n | yes |
| `deliver` | Entrega | portal, ci, confirm, handover, eval-questions | yes |
| `upkeep` | Mantenimiento | review-fixes, doc-fixes, refresh-docs, integrate | no |
| `extras` | Extras | anything with no `module` | yes |

- **Where the choice lives:** `workspace.yaml` → `project.modules`, a map of module id to `true`/`false`. A missing
  key, or a missing map, means on. The team shares it, as it shares the plan.
- **What off means:** `sync()` drops the module's `todo` and `blocked` units with a new note, `MODULE_OFF`, the way it
  applies `DISABLED` and `OFF_PROFILE` today. Units already `done` stay done, and their pages stay. Turning the module
  back on returns its `MODULE_OFF` units to `todo`.
- **Profiles stay.** `quick` and `full` choose the pipeline; modules filter inside it.
- **The existing switches keep working:** `wiki_repos` and OpenWiki for `repo-wiki`, and the interview mode for the
  questionnaire units. Modules sit on top of them.

## 4. Steps

### 4.1 The model

A step is a unit as the person sees it. It is computed, never stored, by a pure function in
`lib/domain/plan/steps.py` from the plan's data, the unit types and the module map.

| Field | Values |
|---|---|
| `id`, `title`, `phase`, `module` | from the unit (title in the person's language, as `plan.title` gives it) |
| `kind` | `agent` (runner `agent`) or `kit` (runner `wizard`: setup, answers, portal, ci, confirm) |
| `state` | `done` · `doing` (someone's agent is on it) · `ready` · `waiting` (on `waits_on`) · `approval` (finished, waiting for a person's approval) · `blocked` · `skipped` |
| `waits_on` | the unmet units, for `waiting` |
| `how` | for an `agent` step, `camaron next --prompt <id>`; for a `kit` step, its command or the app place that does it (`camaron setup`, `camaron portal`, `camaron ci`, the answers import, the review queue) |
| `last_note` | the unit's last checkpoint, if any |

- Units dropped by a module, a profile, a removed repo or a disabled node are not steps. Units a person skipped are
  steps in state `skipped`.
- The order is `plan.available()`'s for ready steps, then the plan's own order.
- `progress` counts done steps over steps that are not skipped.

### 4.2 Skip and restore

- `camaron plan skip <unit>` drops the unit with a new note, `SKIPPED` ("Skipped by a person"). `sync()` never revives a
  `SKIPPED` unit; today it revives a dropped per-repo unit (`lib/plan.py:228`).
- Skip works on `todo`, `doing` and `blocked` units, dynamic ones (`flow:*`) included. A `done` unit refuses it and
  points to `plan redo`. When live steps depend on the unit, the command lists them: they will go ahead without it.
- Modules never touch a `SKIPPED` unit. Turning a module off and on again leaves it skipped.
- `camaron plan restore <unit>` puts a `SKIPPED` unit back to `todo`.
- `camaron plan drop` keeps its current behaviour. A unit dropped before this change has no `SKIPPED` note and keeps
  today's rules.
- The log (`docs/.work/log.md`) records skip and restore lines, as it records the other transitions.

### 4.3 A step whose inputs are off or skipped

A dropped unit already counts as done for the units after it (`DONE = ("done", "dropped")`). The step's prompt now says
so. When one of a unit's `deps` or `soft` units is skipped or off, `plan.prompt()` adds a block like PROVISIONAL's:
"`<ids>` will not happen in this project. Work from the code and the discovery notes; mark what you infer
`TODO(question)`." This is the only change to a unit's prompt beyond §5.2.

## 5. Prompts

### 5.1 One step

`plan.prompt(uid, lang)` (`lib/plan.py:571`) stays the source. Its RESUME, PROVISIONAL, REFINE and REDO blocks keep
working, so a step copied twice, or after a redo, carries its state. Its `sync_kit_docs()` call stays; it is idempotent.

### 5.2 Its ending

The interactive ending changes. Today it recommends "a new session from the Camarón wizard". New ending: "When the unit
is done, run `<cli> next` and show the person the ready steps. Go on in this session only if your context is still
light. Otherwise, tell them to copy the next step's prompt into a new session." The unattended ending goes in C3, with
autopilot.

### 5.3 Everything: the loop prompt

`camaron next --prompt all` prints this, in the person's language for the talk line:

> You are documenting this project with Camarón. From the workspace root, run `<cli> next --json`. Take the first step
> whose `kind` is `agent` and whose `state` is `ready`. Run `<cli> prompt <id>` and do what it says, following
> `.camarones/PLAYBOOK.md`: claim it with `<cli> plan start <id>`, and close it with `<cli> plan done <id>` or
> `<cli> plan block <id>`. Then run `<cli> next --json` again and continue. Stop when no such step is left, or when
> your context is getting heavy. Never run a `kit` step, and never take a step another session is `doing`.
> When you stop, say in at most six lines what you finished, which `kit` steps wait for me, and whether to paste this
> prompt again in a new session. Do not spend money, and do not turn on anything that sends code to a hosted model,
> without asking me once. Talk to me in Spanish.

- Claiming (`plan start`) is PLAYBOOK's step 2 already; the loop names it so two sessions do not take the same step.
- A `doing` step is resumed only by copying its own prompt, which carries the RESUME block.

The plan for C1 tests its fixed text, as repowise pins its prompts.

### 5.4 Where prompts come from

| Surface | One step | Everything |
|---|---|---|
| CLI | `camaron next --prompt <id>`; `camaron prompt <id>` stays; `update` is not a step but its prompt works the same | `camaron next --prompt all` |
| App | Copy prompt on the step | "Hand everything to your agent" under the list |
| Wizard (TUI) | "Copy the prompt" (exists, `lib/wizard.py:1878`) | a new "Copy the prompt for everything" |
| MCP | `run_node` returns the step's prompt (C3) | — |

The CLI prints the prompt and also copies it when it runs in a terminal and a clipboard tool exists. `--json` never
copies. The clipboard helper moves from `lib/wizard.py:2655` (`copy_clipboard`) to `lib/adapters/system/clipboard.py`,
and the wizard imports it from there.

## 6. Surfaces

### 6.1 CLI

- `camaron next [--all] [--json] [--prompt [<id>|all]] [--lang es|en]`. With no flag it prints progress and up to five
  ready steps with their commands, like `repowise next`. `--all` prints every step. `--json` prints the model of §4.1
  plus `progress`, `modules` and `next`. `--lang` defaults to the machine's `lang` setting (`lib/machine.py`, `es`
  when unset).
- `camaron plan skip|restore <unit>`.
- `camaron plan modules [--on <id>…] [--off <id>…]` lists modules with their counts, or switches them, then runs
  `sync()`.
- `camaron plan next` stays as it is.

### 6.2 HTTP (app token)

- `GET app/steps` returns what `camaron next --json` prints.
- `GET app/steps/<id>/prompt?lang=` and `GET app/steps/all/prompt?lang=` return `{text}`.
- Skip, restore and modules go through the existing catalog route (`routes/app_cmd.py`) as `plan skip`,
  `plan restore` and `plan modules`.

### 6.3 Desktop app

- **Redesign phase 1:**
  - Flow nests Summary only; `#/flow/plan` lands on the Summary.
  - The Next step card's primary button is Copy prompt for an `agent` step and stays the kit's button for the others.
  - From the Plan tab, Cost moves to a Summary figure. Update docs becomes "Copy prompt: update the docs" in the card's
    menu. Reset goes to the `⋯` menu as two destructive entries, with today's preview and dialog.
- **Redesign phase 2:** the Next step card becomes the step list. Module chips sit above it. Each row shows the state
  mark, the title, Copy prompt or the kit's button, and `⋯` (Skip or Restore, Redo when done). "Hand everything to your
  agent" sits under the list. Copying shows a toast, and falls back to selecting the text as `sections/Guide.jsx:167`
  does.
- The look follows the redesign spec §4. Phase 2's plan draws it on the canvas first.

### 6.4 Wizard (TUI)

- The Next step menu puts "Copy the prompt" first and adds "Skip this step".
- Setup gains a modules screen after the profile, defaulting to all on.
- Launching an agent and autopilot leave in C3.

## 7. Order of delivery

- **C1** is the backend: the domain model, `plan.py`'s modules and skip, the prompts, the CLI, the HTTP reads, the
  wizard's menu, and the user docs. It ships alone, before any renderer change.
- **C2** moves the shared headless helpers out of `plan.py`. No behaviour changes.
- **The app's part (§6.3)** is planned inside redesign phase 1 and phase 2, not in C1.
- **C3** comes after phase 1, once no screen starts an agent.
- **Worktrees:** a pasted prompt runs in place, in the person's cam-docs. The `in_tree` layout of `plan.prompt()`
  (`lib/plan.py:653`) only served parallel runs; C3 removes it. The `isolation` setting stays readable and does
  nothing after C3. `integrate` units of old projects stay as `upkeep` steps; none are created after C3.

## 8. What C3 removes

C3 deletes the launch machinery once phase 1 has taken it off the screen. Its plan carries the list from the 2026-12-04
inventory:

- **Delete:** `takeover.py`, `terminals.py`, `session_run.py`, `harness/scheduler.py`, `harness/integrate.py`,
  `harness/handoff.py`, `harness/awake.py`; the renderer's `Canvas.jsx`, `Terms.jsx`, `canvas.js`, `terminals.js`; and
  `@xterm/*` and `@xyflow/react`.
- **Shrink:** `plan.py`, `agents.py`, `sessions.py`, `wizard.py`, `mcp.py`, `machine.py`, the runs and terminals
  routes, and `serve.py`'s `__all__`.
- **Keep:** the worktree helpers `camaron change` uses, `.cw/`, runners, runs, events, KPIs, the ledger, evals and A/B.
- **C2 comes first.** It moves `_run_agent`, `_agents`, `_runner` and `_show` out of `plan.py`, because Ask with AI,
  wiki generation, evals and `pr propose` use them.
- **Old names stay** (AGENTS.md §2.3):
  - `camaron autopilot` prints and copies the loop prompt.
  - `camaron run --only X` does the same for step X.
  - Old flags are accepted and ignored with a notice.
  - `config sessions` is still accepted.
  - MCP `run_node` keeps its name.
- **Leftover unit worktrees are never deleted.** `camaron doctor` lists any with unmerged work and the git command that
  merges it.

## 9. Backward compatibility

| Old form | New reading |
|---|---|
| `workspace.yaml` with no `project.modules` | every module on: today's plan |
| a unit `dropped` with no `SKIPPED` note | today's rules, including `sync()` reviving per-repo ones |
| a unit `doing` | step state `doing`; its prompt carries the RESUME block |
| a unit `blocked` "awaiting approval" | step state `approval` |
| plugin unit types with no `module` | module `extras` |
| `plan.yaml` fields `runner`, `redo`, `refine`, `provisional`, `soft`, `epoch`, `profile` | read as today |
| `camaron plan drop`, `camaron prompt`, `camaron plan next` | unchanged |

Every new field is optional, and every new command is additive. C1 bumps `VERSIONS["kit"]` to the next minor.

## 10. Tests (written first)

- **Domain, pure:**
  - steps from a plan dict for every state;
  - modules filter;
  - skip and restore;
  - `waits_on`;
  - the order;
  - `progress`.
- **Plan:**
  - `sync()` with modules off and back on;
  - `SKIPPED` survives `sync()` on a per-repo unit;
  - a pre-change `dropped` unit keeps today's behaviour;
  - the off-input block in `prompt()`.
- **Prompts:** the loop prompt's fixed text in es and en; the new ending.
- **CLI:**
  - `next` text output;
  - `next --json` shape;
  - `next --prompt` without a clipboard tool, which prints and does not fail;
  - `plan skip|restore|modules`;
  - the snapshot in `tests/snapshots/cli.json`.
- **HTTP:** `GET app/steps` and the prompt routes, token-gated, in `tests/snapshots/routes.json`.
- **Skip rules:** a `done` unit refuses; dependents are listed; a module toggle leaves `SKIPPED` alone.
- **Old projects:** a fixture made by kit 4.96 (a `doing` unit, a redo, a plugin type, no `modules`) opens and lists
  its steps.
- **Renderer** (phases 1–2): Copy prompt calls the clipboard with the route's text; the list renders each state.

## 11. Approaches

| Approach | Trade-off | Chosen |
|---|---|---|
| **A. Steps over the existing units, prompts only, modules in `workspace.yaml`** | Reuses `plan.py`'s state, prompts and drop semantics; removes the launch machinery | yes |
| B. Keep launching agents, add Copy prompt beside it | Smallest change, but keeps the tab and about 2,800 lines the user wants gone | no: the user chose prompts only |
| C. Modules as `disable` entries in the project's `.camarones/pipeline.yaml` | No new key, but writes a hand-edited, validated file from the app | no: `workspace.yaml` is already written by the kit |

## 12. Left to the builder

- Module names in the UI and their order, within §3.
- The exact text of the CLI's table and of the new prompt ending, within §5.2 and §6.1.
- Where `steps.py`'s use case lives (`lib/app/steps.py` is the default) and which command module holds `next`.
- Whether `plan modules` asks before turning off a module with units in progress.

## 13. Calls made after the builder check (2026-12-04)

A fresh reader planned from this document and raised eight points. None needed the user; each is settled above.

1. Who marks a step `doing`: the agent, with `plan start` (PLAYBOOK step 2), named again in the loop prompt (§5.3).
2. Worktrees: a pasted prompt runs in place; `integrate` units stay for old projects only (§7).
3. Kit steps are never run by the loop. `command` and `person` merge into one kind, `kit` (§4.1).
4. Skip against modules and dynamic units; skip refuses `done` units (§4.2).
5. A skipped unit counts as done for hard dependencies too, as `dropped` does today; skip lists them (§4.2).
6. `update` is not a step; its prompt works through the same commands (§5.4).
7. C1 is backend only and ships first; the app's part is planned with redesign phases 1 and 2 (§7).
8. `--lang` defaults to the machine's `lang` setting (§6.1).
