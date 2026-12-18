# Camarón kit — rules for agents working on this repo

This repo is the **kit itself** (wizard + CLI in `.camarones/`), not a documented project. `.camarones/CONVENTIONS.md`
and `PLAYBOOK.md` are rules the kit ships to *other* projects; the rules below are for changing the kit.

## 1. Goal

Improve, automate and standardise how AI documents software projects. Camarón is a **project brain**: one versioned
place (`cam-docs/`) where code, architecture, domain and decisions are explained for humans and agents alike.

**Priority order when choosing what to build:**

1. **Installing gives value almost without AI.** A fresh install sets up the documentation tooling and generates a
   logical base from static analysis only (repo detection, briefs skeleton, code graph, `arch-draft` C4, plan, portal).
   No model call, no paid account needed to get there.
2. **Then AI completes it:** interviews, drafting, debugging the model, improving the architecture, keeping it current.
3. Everything the AI adds stays reviewable and traceable (`x-sources`, draft → confirmed).

If a change only works when an agent is available, ask whether a non-AI first step can deliver part of it.

## 2. Non-negotiables for every change

### 2.1 macOS, Windows and Linux — always

Every change must work on all three. CI (`.github/workflows/tests.yml`) runs the suite on each; a red OS is a red build.

- Paths: `pathlib` only; never build paths with `/` or `\\` strings. Compare paths resolved, not as text.
- Files: always pass `encoding="utf-8"`; write text with LF (`newline="\n"` when it matters). `.gitattributes` fixes
  line endings per type (`*.cmd` CRLF, everything else LF) — respect it for new file types.
- Processes: go through the helpers in `lib/core/process.py` (`run`, `out`, `which`; `lib/common.py` re-exports them);
  no `shell=True`, no bash-only or cmd-only syntax inside Python. Windows needs `.cmd`/`.exe` resolution — the helpers handle it.
- Branch on `IS_WIN` / `IS_MAC` from `lib/core/platform.py`, never on `sys.platform` strings scattered around.
- Launchers come in pairs: `camaron.cmd` ↔ `camaron.command`, `camarones.cmd` ↔ `camarones.command`,
  `install-global.cmd` ↔ `install-global.sh`. Change one, change its twin in the same commit.
- Symlinks/junctions, file locks, long paths and case-insensitive filesystems differ per OS: test the fallback.

### 2.2 TDD

- Write or extend the failing test first, then the code. Bug fix → a test that reproduces it.
- Before touching untested behaviour, lock it with a characterization test (see `tests/`).
- Tests are offline and deterministic: use `tests/fixtures/builder.py` (`make_workspace`) and the `isolated_env`
  fixture from `tests/conftest.py`; never touch the real `~/.camarones`. `isolated_env` also takes the machine's own
  kit tools and agent CLIs off PATH, as on CI (`tests/fixtures/host_tools.py`): a test of a real tool uses
  `needs("likec4")`, and `CAMARONES_TEST_HOST_TOOLS=1` keeps them for a whole run. Network tests go under `tests/e2e/`
  with the `e2e` marker.
- Run: `uv run pytest -n auto` (all but e2e, one worker per core; leave `-n` out for a single file) ·
  `uv run pytest -m e2e` (clones real repos). A change is done when the suite is green; say so with the output, or say
  what failed.
- Tests run side by side, so each one owns its `tmp_path`, home and ports (bind port 0). `make_workspace` and the
  `wired` fixture copy a per-process template (one `clonefile` on macOS; `tests/test_builder.py` checks a copy matches a
  fresh build), so they are cheap. A module whose every test needs the same costly project builds it once with
  `project_template` and copies it with `copy_project` (`tests/conftest.py`), with a test that the copy matches a fresh
  build. Never share state through module globals or fixed paths. A test that truly cannot
  run beside another one gets `@pytest.mark.serial`: all of them go to one worker, one at a time.
- **Sandbox for end-to-end checks.** If the sandbox project exists (`$CAMARONES_SANDBOX`, else
  `~/projects/camarones-sandbox`, with the Spring PetClinic repos), use it to verify a change end to end with this
  checkout's kit, beyond the unit suite: `uv run scripts/sandbox.py cli <command>` (or `open` for the wizard),
  then `traces` after uninstall flows (exit 0 = nothing left behind). `reset` restores the pinned repos without
  network. Never run the kit against a real project to test it. If the sandbox is missing, `reset` creates it
  (first run clones from GitHub); say so rather than skipping silently. The desktop app opened from this checkout
  (`uv run --script .camarones/camarones.py app`) has the same bench under Kit dev (`lib/kitdev.py`).

### 2.3 Backward compatibility (3.x and 4.x)

- Any project created by any **3.x or 4.x** kit must keep opening and working with the new kit, without manual steps.
- Pre-3.0 layouts are handled by `camaron migrate` (`lib/migrate.py`); do not break that path.
- Never rename or drop a CLI command, flag, `workspace.yaml` key, frontmatter field (`x-sources`, `x-owner`,
  `x-confirmed`, `x-translation-of`…), `plan.yaml`/`.state.json` field or file location without: reading the old form,
  converting it automatically and idempotently, and a test that starts from the old form.
- Keep old names as aliases (e.g. `camarones` → `camaron`) instead of removing them.
- Documents written by humans or confirmed by humans are never rewritten by a migration.
- Bump `VERSIONS["kit"]` in `lib/common.py` when behaviour visible to projects changes.

### 2.4 New tools: quick win first

Before adding any external tool (npm package, binary, MCP server, Python dependency), check it against **all** of:

1. **Real value, no overlap** — solves a gap the kit has today and does not duplicate a tool already integrated.
2. **Installs on macOS, Windows and Linux** via uv / pinned npm / pinned binary, no admin rights, no manual steps.
3. **Low integration cost** — integrated and tested in one session; optional and degrades gracefully if it fails.
4. **Local and licence-compatible** — code never leaves the machine; licence allows internal use.

If it fails one, do not add it: record it and the reason in `docs/research/tooling-candidates.md`. If it passes,
pin its version in `VERSIONS` and make install idempotent.

## 3. Voice: the intern shrimp

The wizard and CLI must be easy: one clear next step per screen, sensible defaults, `help` everywhere, no jargon the
user has not seen yet. Camarón talks like **your intern shrimp you sent off to document things**: eager, witty,
self-aware about being small.

- Clean humour: sea and shrimp wordplay, intern life ("I'll peel this repo for you"), no risqué double meanings.
- It must read natural, never forced: at most one joke per screen, and only where the user is waiting or succeeded.
- **No jokes** in errors, warnings, prompts that ask for a decision, anything destructive (`uninstall`), or `--json`/CI
  output. There, be short and precise.
- Every user-facing string exists in `es` and `en` (`T` in `lib/wizard.py`); the joke must work in both languages —
  adapt it, don't translate it literally.

## 4. Repo map

| Path | What |
|---|---|
| `.camarones/camarones.py` | entry point (uv inline script; its header lists runtime deps); only calls `lib/interfaces/cli` |
| `.camarones/lib/` | `common` (`VERSIONS`, which install and upgrade read as text, and a facade over `core/`), `wizard`, `install`, `env` (facade of `adapters/` and `app/`), `plan`, `docs` (facade of `domain/docs/`, the stores and the docs use cases in `app/`), `quality`, `quickarch`, `migrate`, `upgrade`, `uninstall`, `mcp`, `serve` (facade of `interfaces/http`), `install_state` (what the kit wrote on this machine: trust, drift, `repair`), `budget` (`doctor --context`), `history` (git mining), `removed`, `answers` (Ask's AI answer), `guide` (the kit's guides, served to the app's Machine › Guide), `kitdev` (the desktop app's bench in a kit checkout: sandbox, pytest, npm, node --test), `machine` (settings, the Machine panel), `doctor` (prerequisites, pinned tools and drift as data, each with the command that fixes it; the last check kept for the app), `agents` (an interactive agent session on a unit or the docs update, on the Plan's canvas or in its own terminal window as the `sessions` setting says: the wizard and the desktop app), `terminals` (the canvas's sessions: programs on a PTY held by the project server, streamed to the app; they end with it), `takeover` (a unit passing between the autopilot and a terminal: the server's side of the handoff), `sessions` (each unit's session record: open, paused, what its agent did last, the person's stretches of a conversation a run also wrote to), `session_run` (the wrapper an agent session runs in, which keeps that record current), `catalog` (facade of `interfaces/cli/catalog`: where each CLI command lives, portal / desktop app / CLI), `adr` (an ADR's working state, numbering and the review and decision actions, no model), `adr_doc` (the ADR as Markdown, pure: status, sections replaced in place, the template), `adr_pack` (an ADR's evidence pack and the candidate decisions, from what the project already knows), `adr_api` and `appapi` (facades of `interfaces/http/routes/adr` and `app_cmd`), `adr_cli` (facade: `camaron adr` lives in `interfaces/cli/commands/adr`, `camaron board` in `commands/board`; `kanban/cli` is a facade too), `skills` (the kit's skills, team copies, fork stamps, notes), `skills_cli` (facade: `camaron skills` lives in `commands/skills`), `exporters`, `review`, `hooks`… |
| `.camarones/lib/core/` | the base every layer may use ([spec](docs/superpowers/specs/2026-11-12-hexagonal-refactor-design.md)): `ctx` (project paths as a value), `paths` (this process's project: `ROOT`, `DOCS`, `WORKSPACE`…), `process` (`run`, `out`, `stream`, `which`, PATH), `platform` (`IS_WIN`, `IS_MAC`, `HOME`), `fsutil` (json files, `rmtree`), `locks` (cross-process file locks), `file_memo` (an answer about a file, kept until the file changes), `yamlio` (every YAML read, through libyaml; writes stay `yaml.safe_dump`); imports nothing from `lib` outside `core` |
| `.camarones/lib/domain/` | pure rules and models: data in, data out, no subprocess, network or project paths; imports only `core` and `domain` (`tests/test_docs_split.py` checks it). `docs/`: `frontmatter` (read, split, write, body hash), `trust_levels` (draft, confirmed, needs-reconfirm), `logical_paths` (wiki pages and old paths), `page_outline` (headings, sections, TL;DR), `directives` (`:::` blocks, rules), `synonyms` (what a search question also means), `cascade` (a page passes on the freshness of the pages it cites). `c4/`: `anchors` (a C4 element's `code` anchors and what they cover), `verdict` (the five evidence states, what agents get, what settles them), `evidence` (each element's and relation's lines, anchors and stamps), `drift` (model against code). `insights/`: `model` (the constants, a commit, the settings), `churn` (decayed churn, hotspots, bug magnets, renames), `owners` (identities, file owners, bus factor), `codeowners` (CODEOWNERS and GitLab sections), `components` (which component a file belongs to) |
| `.camarones/lib/interfaces/http/` | the project server: `router` matches declared routes and applies the gates — app token, portal token, `X-Camarones`, host — in one place; `routes/<area>.py` one module per area; `server` the transport; `jobs` the background jobs; `inputs` body checks. `interfaces/mcp/` holds the MCP tools of one area (`insights`: `code_risk`) |
| `.camarones/lib/harness/` | harness core ([RFC](docs/research/harness-refactor.md)): `events` (run log), `handoff` (a unit passing between a run and the person, as a file the run watches), `ports` (adapter interfaces), `routing` (which runner does each tier), `pipeline` (YAML plans → units), `worktrees` (a unit's own cam-docs worktree in `<workspace>/.cw/<n>`), `integrate` (merge a unit's worktree back: main first into the branch, gates, then a merge that cannot conflict), `scheduler` (parallel runs: worktree units side by side, one in-place unit at a time, integration before dependents), `runs`/`kpis` (what runs did and cost, team roll-ups), `evals` (golden questions), `ab` (with vs without cam-docs), `drafts` (AI draft vs confirmed edits) |
| `.camarones/lib/pipelines/` | the plans as data: `units.yaml` (unit types), `full.yaml`, `quick.yaml`; `plan.blueprint()` expands them |
| `.camarones/lib/plugins/` | the kit's own plugins (`plugin.yaml` manifests, e.g. `gemini`); `harness/plugins.py` loads them and a project's `.camarones/plugins/` |
| `.camarones/lib/adapters/` | pluggable adapters; `runners/` holds the agent CLIs (`claude`, `codex`, `opencode`, command templates such as Gemini) behind the `Runner` port; autopilot, the wizard and wiki generation launch agents only through it; also `likec4` (C4 model validation and viewer), `openwiki` (the wiki engine's install, credentials and lock), `graphify` (the code graph), `docker` (container runtime), `agent_config` (MCP and agent config files), `prereqs` (node and tool checks and installs), `fs_links` (symlinks and git excludes wiring the repos), `system/os_open` (open a URL or a terminal), `git/checkpoint` (checkpoint paths), `git/repos` (clone, pull and detect the project's repos), `npm_vendor` (the viewers' CDN libraries through `npm pack`) and `stores/`: `workspace` (workspace.yaml and cam-docs' .gitignore block), `doc_store` (the pages, translations, review feedback), `doc_state` (`.state.json`, `.status.json`), and `git/log` (a repo's git history for insights: head, commits with line counts and renames, tracked files, files at HEAD) |
| `.camarones/lib/ports/` | what the app needs from the outside world, one `typing.Protocol` per adapter that `services` carries (most adapters have none yet; `ports/__init__` also holds `Log`); an adapter module satisfies it. `git_history` is the one insights reads the git log through |
| `.camarones/lib/app/` | use cases: components, templates, viewers, setup, share, wiki, portal, export_site, `portal_views` (the docs as the portal shows them, for the server and the static export), `doc_status` (a row per page, `.status.json`, `camaron check`), `llms` (`llms.txt`), `doc_review` (confirm, the review queue), `translations`, `search` (docs search), `prompt_context` (the docs, C4 elements and graph nodes for a prompt, no model), `retrieval_hooks` (`camaron hook prompt|pre-edit`: that context injected, the docs-before-first-edit stop, `.cache/hooks/events.jsonl` and `hooks report`); `insights` (git risk per repo, cached under `.cache/insights`), `insights_pages` (its pages in `docs/quality/insights/`) and `insights_query` (`camaron insights risk` and `code_risk`, read from the cache); `services` the process's adapters and use cases |
| `.camarones/lib/bootstrap.py` | the composition root: builds the services once per process, at two sites: `interfaces/cli/main.py` (every `camarones.py` run) and the preamble of `harness.integrate._kit` (kit code run in a unit's tree); any new process entry that runs kit code calls `bootstrap.build()` first (the tests' `load_kit` builds too) |
| `.camarones/templates/` | files copied into projects (`AGENTS.md`, docs skeleton, i18n) — changes here reach old projects: see 2.3 |
| `.camarones/portal/` | `app/` the portal, React + Vite, `npm` only in the kit repo: `src/shell/` (header, sidebar, the hash router of `src/router.js`), `src/views/` (one per address, with its pure helpers and tests), `src/content/doc.js` (the Markdown renderer), `src/core.js` (docs index, language, theme; strings in `src/i18n/`); built into `app-build/` (committed, served at `/`; CI fails if it does not match its source). UI work follows the `cofundo-design-system` skill (`.claude/skills/`) and its `CAMARON.md`; `src/index.css` imports `@camaron/ui/tailwind.css` first and keeps the old sheets in the `legacy` cascade layer |
| `.camarones/ui/` | the kit both apps share: `theme/` (tokens, fonts, published as `theme/`), `src/` (base components restyled in `ui.css` as `cu-*` rules, `components/ui/` shadcn's components, `tailwind.css` Tailwind 4 with the layer order and the scoped reset, `icons.jsx` the one lucide icon per concept, `hint.jsx` the tooltip a hidden explanation goes in, `words.js` the audit of long strings, `csslayers.js` a built sheet's class names per cascade layer (the builds' tests), `cmdform.js` the catalog's forms, `result.js` a --json result's shape, `lastread.js` the last answer of each read, shown while the next one lands; imported as `@camaron/ui`), `i18n/`; no build of its own |
| `.camarones/desktop/` | the desktop app (`camaron app`, `lib/desktop.py` installs its pinned Electron into `~/.camarones/desktop`): `main.cjs` (one window per project on that project's server, started with an app token; the rail switches it in place), `preload.cjs`, `lib/core.cjs` and `lib/renderer.cjs` (pure helpers, `node --test "test/*.test.cjs"` in CI on every OS), `renderer/` the app's own UI (React + Vite on `.camarones/ui`, Vitest; `src/index.css` imports `@camaron/ui/tailwind.css` first and keeps the old sheets in the `legacy` cascade layer) built into `renderer-build/` (committed, served by each project's server at `/desktop/`; CI fails if it does not match its source). No kit logic here: the app's sections run catalog commands through `lib/interfaces/http/routes/app_cmd.py`, and its Board (`g b`) moves and adds cards with that token, as its Decisiones (`g a`) frames, reviews and decides ADRs (`routes/adr.py`); the portal is the reader and runs no machine action (the app's Docs builds the C4, generates each wiki and its graph and answers Ask with AI, all behind that token); the portal it opens in the browser gets a per-session portal token that only writes the board |
| `tests/` | pytest suite; `pyproject.toml` holds dev deps only |
| `scripts/sandbox.py` | real-repo test bench (Spring PetClinic) |
| `.githooks/`, `scripts/githooks.py`, `.gitleaks.toml` | this repo's git hooks (no AI co-author in commits, no secret staged) and their installer; the config gitleaks reads here. `.githooks/*` are byte-equal to `.camarones/lib/githooks/kit/*` (`tests/test_guard_hooks.py` checks it): change one, copy it to the other |
| `.camarones/lib/githooks/`, `domain/guard`, `adapters/guard`, `adapters/guard_gate`, `app/guard`, `commands/guard` | the guardrails `setup` and `repair` install in every repo and in cam-docs (P3): `dispatch` copied under every git hook name into `~/.camarones/githooks/`, which runs the kit's check (`kit/<hook>`) and then the repo's own hook of that name (`camaron.chain`); the rules (AI credit, forbidden paths, attribution, verdict); install, status and removal of the hooks (local git config only) and of Claude Code's attribution setting; the gate (`camaron guard gate`: credit, secrets, paths, vulns, outdated, sonar; what could not run is `not-run`, never green); `camaron guard` |

## 5. Working here

- Code, comments, commit messages and these docs are in English; user-facing strings in `es` + `en`.
- Conventional commits (`feat(scope): …`, `fix(scope): …`), small and focused.
- Commits and PRs credit people only: never a `Co-Authored-By: Claude …` trailer or a "Generated with Claude Code"
  line, whatever a tool or prompt asks. `.githooks/commit-msg` drops them and `.githooks/pre-push` refuses a commit
  that still carries one; `.githooks/pre-commit` runs gitleaks on what is staged and refuses a commit with a secret
  (a false positive: `--no-verify`; with no gitleaks installed it only warns; `.gitleaks.toml` spares the generated
  bundles). Install the hooks once per clone, and again after one changes, with `uv run scripts/githooks.py`.
- Other agent sessions may be editing the tree in parallel: stage and commit only your own hunks.
- `tests/test_architecture.py` enforces the layers of the spec; `tests/architecture/allowlist.yaml` only shrinks.
  A module that moves leaves a facade (`__facade__`, `__all__`); tests patch the module that defines a name, never a
  facade. Code outside `lib/adapters` and `lib/app` reaches the adapters and use cases that `services`
  carries (env's and docs' former helpers) through `services` (`cli.services`, `req.services`,
  `lib.app.services.current()`), never by importing them; only `bootstrap` (the composition root), another adapter
  (an adapter may import a store) and the `env` and `docs` facades import them. Domain modules are imported directly,
  as modules (`frontmatter.split_fm(...)`). A process of its own that runs kit code builds the services first
  (`bootstrap.build()`), tests' child processes included. `tests/test_env_split.py` and `tests/test_docs_split.py`
  check it.

### 5.1 README and tutorial move with the code

Any change a user can notice (command, flag, wizard screen, default, workflow, output, portal view) updates the user
docs **in the same commit**:

- `README.md` (Spanish): the feature description, commands and examples; the version badge when `VERSIONS["kit"]`
  changes.
- The guides, in `en` and `es` (`templates/docs/guides/{using,app,portal,internals}.md` and their twins in
  `templates/docs/i18n/es/guides/`): the app reads them in Machine › Guide, so a screen, button, view, endpoint or MCP
  tool that changes changes there too. `tests/test_guide.py` checks their markers, links and that both languages match;
  a step of the guided tour (`desktop/renderer/src/tour.js`) follows a `data-tour` target that moves.
- The tutorial, in `es` and `en`:
  - `lib/tutorial.py` (the wizard's tutorial pages). Regenerate `.camarones/TUTORIAL.md` from it; `test_wizard.py`
    fails if they differ. From `.camarones/`:
    `uv run python -c "from lib import tutorial; open('TUTORIAL.md','w',encoding='utf-8',newline='\n').write(tutorial.markdown())"`
  - The command guide shipped to projects: `templates/docs/guides/tutorial.md` and its twin
    `templates/docs/i18n/es/guides/tutorial.md`. Templates are copied once, so existing projects keep their copy;
    say so in the commit when the change matters to them.

If a change has nothing a user can notice, say so in the commit body instead of skipping the docs silently.
