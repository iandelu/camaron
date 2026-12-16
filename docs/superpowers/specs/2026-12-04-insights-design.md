# Insights: Camarón's own code-risk signals, replacing repowise — design

The user's request (2026-12-04): copy repowise's features into Camarón. Asked how far, they chose **replace it fully**:
agent context and team reports both, heavy items included, cheap slices first. Camarón calls this family **insights**.

Roadmap: `~/.claude/plans/quiero-compiar-la-funcionalidades-lively-umbrella.md` (track B). This spec holds no code.

**Status:** approved by the user on 2026-12-04; the amendment of 2026-12-15 (§16) approved the same day. Next: one plan
per slice, S1 first.

## 1. Intent

### 1.1 What repowise gives the user today

repowise 0.63.0 indexed the user's own project on 2026-12-03, with no model (`docs_mode: deterministic`). Its MCP
server is set up there, and its reports show what the user values:

| Signal | Where it shows in the reports | What Camarón has today |
|---|---|---|
| Churn hotspots, per component | estate, assessment, repo reports | `history.mine()`: a raw top 10 per repo, no recency |
| Bug magnets | estate | nothing |
| Bus factor, counted, never named | a count per component | `history.py` names top authors; no bus factor |
| Import cycles | repo reports, "Repo hygiene" | graphify's `GRAPH_REPORT.md`, never shown |
| Blast radius, where to start | estate | nothing |
| Test reach, line coverage | assessment | `health.py` reads coverage per repo only |
| Dead code | repo reports, "Do these first" | nothing |
| Code health: CCN, duplication, fix first | repo reports | `health.py` reads Sonar where it exists |
| Contracts, dangling calls, seams | estate | `quickarch.py` finds calls between repos by name only |
| Execution flows | MCP `get_execution_flows` | nothing |
| Compared with a quarter ago | assessment (no snapshot yet) | `health.history()` keeps coverage only |

### 1.2 What this changes

1. **`camaron insights`** measures these signals from git, graphify's graph and the source files. It uses no model
   and no network.
2. **Team reports** become pages under `docs/quality/insights/`, read in the portal and the app's Docs.
3. **Agents get risk where they work:** a "Risk:" block in the prompt hook and five MCP tools.
4. **repowise retires** once S8 matches it. Removing it from a project is the user's step.

### 1.3 Goals, non-goals, anti-goals

- **Goals:** every signal in §1.1, from Camarón, offline, on the three OSes. An agent learns that a file is risky
  before it edits it. A team reads its reports in the portal, beside its docs.
- **Non-goals:**
  - repowise's model features: answers, concept pages, refactoring code. Camarón has Ask and its own wiki.
  - Vector search, AI provenance, a web UI of its own, a PR bot.
  - Gating. P2's `camaron change gate` owns that, and it reads S2's signals when it is built.
  - `camaron history` stays as it is. It is the "who to ask" page, and it names people on purpose.
- **Anti-goals:**
  - A page that names, ranks or scores people.
  - A page that changes when the code did not: no timestamps, a stable order.
  - A signal that blocks an agent or a commit.
  - Code leaving the machine, or a tool a team must install for the basics to work.

## 2. Constraints

- AGENTS.md §2.1 (three OSes), §2.2 (TDD), §2.3 (backward compatibility), §2.4 (new tools), §5.1 (docs move with
  the code). The layer rules in `tests/test_architecture.py`, the 600-line limit, and an allowlist that only shrinks.
- **AGPL.** repowise is AGPL-3.0. We rebuild behaviour from its outputs and its reports' "Method" lines. Nobody reads,
  ports or quotes its source. This spec defines every formula itself.
- **D1.** The freeze is lifted for this track on the user's word (2026-12-04). It ships pages, CLI, MCP and hooks;
  it adds no app screen.
- **Speed.** The prompt hook has a 1 s budget, so it reads a small index and never computes. A full `risk` run on
  a large workspace stays under 20 s cold, since repos run in parallel.

## 3. The measures

| Measure | Slice | What it finds | Reads | External tool |
|---|---|---|---|---|
| `risk` | S1 | churn, hotspots, bug magnets, owners, bus factor, declared owners | git log, CODEOWNERS, `catalog-info.yaml` | none |
| — | S2 | change risk, the hook and MCP | the other measures | none |
| `structure` | S3 | import cycles, blast radius, dependency path, centrality, where to start, propagation cost | graphify's graph, LikeC4 model | none |
| `tests` | S4 | test reach, line coverage per file | graph, coverage reports | none |
| `dead` | S4 | unreachable files, unused exports | graph, `entrypoints.yaml` | none |
| `health` | S5 | complexity, nesting, length, duplication, health 1–10, fix first | source files | lizard, optional |
| `contracts` | S6 | HTTP, topic and data contracts, dangling calls, riskiest seams | source files, migrations | none |
| `flows` | S7 | execution flows from entry points | graph | none |
| `trend` | S8 | events against an older snapshot | snapshots | none |

A measure whose input is missing says so and names the command that provides it. With no graph, `structure` says
"No code graph yet: run `camaron graph`."

### 3.1 Git risk (S1)

- **Window.** Commits whose author time falls in the `months` (default 6) before the repo's newest commit. The window
  ends at that commit, not today, so a pinned repo gives the same answer every day. Merges are left out. The window
  ends at that commit's committer time, because a rebase keeps an old author time. An author time after it counts as
  age 0.
- **Reading the log.** One `git -c core.quotepath=off log -z --no-merges --numstat -M --format=…` per repo, with
  author time as a UTC epoch. Paths never go on the command line.
- **Renames.** Within the window a file's history follows its renames, and it counts under its newest path.
- **Identity.** A person is their mailmap-aware email (`%aE`), lowercased. Names appear only in `--json` and MCP.
  repowise once counted one person as three (0.54), so two more merges follow:
  - emails that share one mailmap-aware name (`%aN`) of two words or more, compared without case, accents or extra
    spaces;
  - the groups listed in `insights.aliases` (§4).
- **Bots.** An author whose name ends in `[bot]`, or whose name or email is in `insights.bots`, adds churn but never
  owns a file. Bots never lower a bus factor. An owner's share counts human lines only: a bot's lines leave both sides
  of the share.
- **Code files.** Files present at the newest commit whose extension is in the kit's code list, minus the
  `insights.exclude` globs (§4). Test files count, and each result marks them as tests.
- **Churn.** Each commit that touches a file adds `2^(−age/90)`, with age in days before the newest commit. Lines
  added and deleted are shown, but they do not rank: a reformat would inflate them.
- **Hotspot.** A production code file in the top 5 % of its repo's code files by churn, with at least 3 commits in
  the window and 1 in its last 90 days. Test files are never hotspots. A repo with fewer than 10 commits in the
  window reads "too little history". (2026-12-15: it was the top quarter, tests included. That flagged too
  many files on a real service.)
- **Bug-fix commit.** A subject whose conventional type is `fix` or `hotfix`, or that holds the word fix, fixes, fixed,
  bug, bugfix or hotfix, in any case. `insights.fix_words` (§4) adds words, such as a team's ticket prefix.
- **Bug magnet.** A code file touched by 3 or more bug-fix commits in the window. Magnets rank by churn counted over
  bug-fix commits only. A page lists at most five per repo, and gives the repo's total.
- **Owner.** A file's primary owner is the person with the most lines added and deleted on it in the
  `ownership_months` (default 24) before the newest commit. The file is owned when that person holds at least half
  those lines.
- **Component.** A repo with more than one build module (Maven, Gradle or npm workspace) has one component per module,
  as `codemap.split()` names it. A repo with one module has one component per first package below the common root of
  its production files. It needs no graph. It counts every module and package. repowise groups files by its graph and
  leaves some out, so its counts are lower.
- **Bus factor.** Per component: sort its owners by how many owned files they hold. The bus factor is the fewest
  owners that together hold more than half the owned files.
- **Declared owners.** CODEOWNERS (at the root, `.github/` or `docs/`) and `catalog-info.yaml`'s `spec.owner`. The
  measure reports the components no rule covers, and the hotspots no rule covers. It does not map teams to people.

### 3.2 Change risk (S2)

- **Input:** a list of `repo:path` files, or each repo's changes. A repo's changes are its working tree (staged,
  unstaged and untracked files) against the merge base with a base ref. The base is, first found: `--base` for every
  repo, the open `camaron change` record's base for that repo, the repo's upstream, `origin/HEAD`.
- **Signals per file:** hotspot, bug magnet, single owner (component bus factor 1), low test reach (S4), low health
  (S5), blast radius over 10 files (S3), touches a contract (S6). Each signal has a weight, 1 by default.
- **Score:** each signal counts once per change, as in the coding-workflow spec §3.4. Its reason line names the files
  that raised it. The weights live in `lib/domain/insights/change_risk.py` as data; each later slice adds its terms.
- **Levels:** 0–2 low, 3–5 medium, 6 and above high. These match the levels of the coding-workflow spec §3.4.
- **The `hotspot` signal** of the coding-workflow spec §3.4 becomes `insights_query.signals(files)["hotspot"]`. When P2
  builds `change assess`, it reads that function. S2 builds no `assess`.

### 3.3 Structure (S3)

- **File graph.** File-to-file edges from graphify's `graph.json`, over the relations `codemap.DEP_RELATIONS` already
  counts. Those include `references`, which is how Java uses a class from its own package. graphify's file-edge
  reading in `codemap` moves behind the `CodeIndexer` port.
- **Import cycles.** Strongly connected sets of two or more files over `imports` and `imports_from` edges only. A page
  lists each set with its size. The domain gets its own iterative Tarjan; `kanban/deps.sccs` cannot be imported from
  `domain/`.
- **Blast radius.** The files that depend on a file, walking edges backwards up to 3 hops, nearest first.
- **Dependency path.** The shortest path between two files, or "no path".
- **Centrality.** PageRank over the file graph, damping 0.85, 50 iterations or until it settles.
- **Where to start.** Per repo, the ten most central production files that no page cites in `x-sources`. Repos are
  ordered by how many services a change to them reaches.
- **Propagation cost.** Per repo, the average share of files each file reaches, forwards, over all hops.
- **Service.** A build module, named `repo` or `repo/module`; a repo with one build file is one service. This is
  how repowise counts services.
- **System level.** Over the edges between services (§3.6): the services a change to a service reaches, up to 3 hops.
- **Stale graphs.** A graph older than the repo's HEAD is still used. The page says "graph from `<date>`, `<n>`
  commits behind", and `--rebuild-graphs` rebuilds them first.

### 3.4 Tests and dead code (S4)

- **Test reach.** A production file is reached when a test file imports it, a test is named for it (`FooTest` →
  `Foo`, `foo.spec.ts` → `foo.ts`), or a test reaches it within 3 hops of `calls`. Reported per repo and component.
- **Line coverage.** Per file, from JaCoCo, lcov and Cobertura reports. Insights reuses `health.py`'s readers, which
  learn to return files as well as totals. It searches wider than `health.REPORT_GLOBS`, adding module and aggregate
  reports such as `<module>/target/site/jacoco-aggregate/jacoco.xml`. `health.py`'s own search and totals stay as
  they are. The repo's figure weights files by lines.
- **Entry points.** A kit data file, `lib/insights/entrypoints.yaml`, lists what makes code reachable with no caller:
  framework annotations (Spring, JAX-RS, CDI, Quarkus, JUnit), `main` methods, `META-INF/services`,
  `spring.factories`, Angular modules and routes. A project adds its own under `insights.entrypoints` (§4).
- **Source files only.** Dead code reads code files. Resources, build and config files never count as dead:
  `src/*/resources/**`, `*.xml`, `*.yml`, `*.yaml`, `*.properties` and `*.json`. repowise flagged config that a tool
  loads by name (0.54).
- **Tests do not keep code alive.** JUnit's annotations make test files entry points, so a test file is never dead.
  An edge from a test file does not make a production file reachable.
- **Unreachable file.** A production code file with no incoming edge from another production file, that is not an
  entry point. A file that only tests reach is listed apart, as "reached only by tests".
- **Unused export.** A public class or function with no incoming edge from another production file.
- **Confidence.**
  - High: the symbol's simple name appears nowhere else in the repo, as code or text.
  - Medium: the name appears only in strings or config.
  - Low: the file matches an entry-point pattern loosely, such as a name ending in `Config`.
  - Pages list high confidence only. `--json` and MCP give every tier.
- **False positives** are marked as §3.9 says. `camaron insights dismiss <finding> --why "<reason>"` is the short form
  of `mark <finding> false-positive`.
- **Spike first.** One task measures false positives on the sandbox and on a copy of a real service. The target is
  at most one high-confidence false positive per repo. If it misses, high confidence is narrowed until it holds.
  The spike also checks that a class named only in a resources file stays at medium confidence.

### 3.5 Code health (S5)

- **Per function:** cyclomatic complexity (CCN), nesting depth, length in non-blank lines, and parameter count.
- **Duplication.** The share of a file's lines inside a run of 6 or more normalised lines that also appears elsewhere in
  the repo. Normalising strips whitespace and comments. The kit hashes line windows itself; no tool needed.
- **Where function figures come from:** lizard, when installed. It is an optional tool with a pinned version, checked
  against §2.4 in the spike. Without it the measure says "not measured" and gives the command that installs it.
- **Sonar stays out.** Its API gives figures per file, never per function, and reading it needs the network. A team's
  Sonar figures stay where `health.py` shows them today.
- **Health, 1 to 10, per file.** Start at 10 and subtract, floored at 1:
  - 0.5 for each function with CCN over 10, plus 0.1 per point above 20, at most 4 in all;
  - 0.5 for each function nested deeper than 4, at most 1;
  - 0.3 for each function over 80 lines, at most 1.5;
  - 3 × the duplicated share;
  - 1 for a file over 500 lines.
  - The page's "How" block states this formula.
- **Fix first.** Production files ranked by `(10 − health) × (1 + churn percentile) × (1 + fan-in)`, top five per repo.
  The repo page also says how many of its 20 lowest-health files had a bug fix in the window, against the baseline.
- **Spike first.** It checks lizard against §2.4 and times the whole measure on a large repo.

### 3.6 Contracts, dangling calls and seams (S6)

- **Providers:** OpenAPI specs and Spring MVC endpoints (both read by `genblocks` today), JAX-RS endpoints (new),
  Kafka listeners with a literal topic, and JPA entities' tables.
- **Consumers:** RestTemplate, WebClient, Feign, MicroProfile `@RegisterRestClient`, Angular `HttpClient` calls with a
  literal path, Kafka sends with a literal topic, and Liquibase or Flyway changes to a table another repo maps.
- **Matching.** A contract id is `http::<METHOD>::<path>`, `topic::<name>` or `data::<table>`. Paths lose their host,
  and `{id}`, `:id` and `${…}` become `{}`. A consumer links to a provider in another repo with the same id.
- **Dangling call.** A consumer that matches no provider in the workspace, listed with its file and line.
- **Unread calls.** Files that call out through code no extractor reads are counted per repo, so the gap shows.
- **Seams.** Service pairs (§3.3) joined by a contract link, an internal package dependency (`inventory`) or a C4
  relation between the containers that anchor them.
  - Score: `confidence × reach × (1 + co-change)`. A contract link has confidence 1, a package dependency 1, a
    relation found by name 0.7.
  - Reach: the services a change to the depended-on side reaches, up to 3 hops.
  - Co-change: the share of the pair's commits that changed both sides on the same day with a shared ticket key.
    Pairs with a contract between them count co-change at half.
- **Spike first.** It runs the extractors on three real services, and reports what they miss.

### 3.7 Execution flows (S7)

- **Entry points:** HTTP handlers (from S6), message listeners, scheduled methods and `main`.
- **A flow** follows `calls` edges from an entry point, depth first, up to 8 calls deep. An interface call continues
  into each implementation the graph's `implements` edges name. Cycles stop at the repeated call.
- **Output:** a tree per entry point, and for a file the flows that pass through it.
- **Use:** agents drafting a `flow:*` unit can read the real call chain through MCP `code_flows`.
- **Spike first:** most `calls` edges are inferred, so the spike checks five flows by hand.

### 3.8 Trends (S8)

- **Snapshot.** A small summary per repo and per week: the ISO week of the repo's newest commit. A run writes its
  week's line, replacing a line for the same week that rests on older commits. The last 104 weeks are kept.
- Two people at the same commits write the same line, so the snapshots and the pages built from them stay the same
  bytes.
- **Events,** each comparing the newest snapshot with an older one:
  - a new hotspot or bug magnet;
  - a component whose bus factor dropped to 1;
  - a new import cycle or dangling call;
  - more high-confidence dead code;
  - a repo's average health down by 0.5 or more.
- **Two comparisons:** since the previous week's snapshot, and against the newest snapshot at least 13 weeks older
  ("Compared with a quarter ago"). With no such snapshot, the page says so.
- Snapshots are shared in cam-docs (§4), so the whole team reads one trend.

### 3.9 Findings as a worklist (S9)

repowise's report gives each item an id, a file and line, and a prompt, and the person marks it as they go (0.62).
Insights adopts that for every finding: hotspot, bug magnet, cycle, dead code, health, dangling call and seam.

- **Id.** `in_` and the first 10 hex digits of a SHA-1 over the finding's kind, repo, path and subject. The subject is
  the symbol, the sorted members of a cycle, or the contract id. Line numbers stay out, so an edit above a finding
  keeps its id.
- **A rename** gives a new id. The old finding counts as gone.
- **Ids start with S9.** Pages and `--json` from S1 to S8 list findings without ids; S9 adds them everywhere.
- **States,** one small file per marked finding: `cam-docs/.camarones/insights/marks/<id>.yaml`. Each holds the state,
  the reason, the commit time of the repo's newest commit, and the graph's commit for graph findings. No person's
  name. Two people marking different findings never clash in git; the same finding clashes as pages do (§5).
- **What `done` accepts.** Only findings that a code change can remove: cycles, dead code, code health and dangling
  calls. Hotspots, bug magnets, bus factor and seams come from history, so they take `ack`, `false-positive` or
  `snooze`. `mark <id> done` on them is refused, with that reason.

| State | Set by | Effect |
|---|---|---|
| open | the run | listed everywhere |
| done | `mark <id> done` | leaves "Do these first". A run whose input is newer than the mark and still finds it opens it again, marked "came back". |
| ack | `mark <id> ack --why` | kept on purpose: leaves "Do these first", stays in its section |
| false-positive | `mark <id> false-positive --why`, or `dismiss` | leaves pages and MCP; `--json` lists it, marked |
| snoozed | `mark <id> snooze [--days 14]` | leaves "Do these first" until the repo's newest commit is that many days past the marked one |

- **"Newer input"** means the repo's newest commit for a history or source finding, and the graph's commit for a graph
  finding. A graph that is still older than the mark keeps the finding at "done" and says "graph behind".
- **Snoozes run on the commit clock,** never on today's date. Two people at the same commits still write the same
  bytes.
- **Gone findings.** A run drops the mark of every finding it measured and no longer finds. A run with `--repo` or
  `--only` drops only marks inside what it measured. False positives are kept, in case the finding comes back.
- **`camaron insights findings --since-last`** compares with the previous run on this machine, which the cache keeps.
  It lists what is new, what is gone and what came back.
- **Prompts,** in the shape of track C's "Copy prompt":
  - `camaron insights prompt <id>` says what the finding is, its file and line, and why it matters (the measure's
    "How" line). It then says what done means, and ends with the `mark <id> done` command.
  - `camaron insights prompt --all` is the loop. Run `camaron insights findings --json`, fix the first open item of
    "Do these first" that accepts `done`, mark it, and run again. Stop after five items, or when none is left.
- **Pages** show each item's id beside it, so a person can mark it. A repo page counts its acknowledged, snoozed and
  false-positive findings in one line.

### 3.10 Why a file is shaped this way (S10)

repowise's `why <path>` leads with the decisions in force, then git history and the comments that state a reason
(0.61). Camarón already holds the decisions; it lacks the query by file.

- **`camaron why <repo:path> [--json]`** answers in four parts, with no model:
  1. **Decisions,** found two ways:
     - **Directly:** `c4_lookup.decision_pages()` lists each ADR's code sources. An ADR counts when one of them covers
       the file, by `anchors.covers()`: the file itself, a folder holding it, or a glob that matches it.
     - **Through C4:** the C4 elements whose `code` anchors cover the file, each passed to
       `c4_lookup.decisions_about(fqn)` with no limit. That function takes an element, not a file.
     - **Order,** by `adr_doc.status_of`: accepted first, as "in force". Proposed and unknown follow as "not in force".
       Superseded, rejected and deprecated close the list as history. An ADR found both ways is listed once.
  2. **Pages:** the pages whose `x-sources` cite it, each with its trust (draft, confirmed, needs-reconfirm).
  3. **Commits:** the last 10 commits that touched it, following renames, as date, short hash and subject. Commits
     whose subject or body gives a reason come first. Reason words: because, so that, to avoid, instead of, porque,
     para que, para evitar, en vez de.
  4. **Comments:** at most five comment lines in the file that hold `NOTE:`, `WHY:`, `HACK`, `WORKAROUND`, because or
     porque, with their line numbers.
- **No names.** Authors appear only in `--json`, as for the other measures.
- **Agents, with no new MCP tool:** `code_risk` gains `decisions` (the ids and titles in force) and `cited_by` (the
  pages) for each file. The prompt hook's "Risk:" block adds "governed by ADR-0007" for a file with a decision in
  force. It skips a decision the C4 block of `prompt_context` already served.
- **The index.** `risk-index.json` gains the ids in force per file. `camaron insights` computes them, so the hook
  still never computes.

### 3.11 Corrections learned from agents' commands (S11)

repowise's `corrections` reads local agent transcripts for commands an agent keeps getting wrong. It keeps them in a
block of AGENTS.md. This is not a code-risk measure: it has its own command and modules (§7).

- **`camaron corrections [--days 30] [--min-count 2] [--write | --remove] [--json]`.** It only reports, unless
  `--write` is given. Setup never runs it.
- **What it reads:** Claude Code's transcripts for the workspace root and every folder below it. Nothing leaves the
  machine. Codex and other agents can come later.
  - `sessions.claude_dir()` maps one folder. S11 scans `~/.claude/projects/` for every folder whose name starts with
    the workspace root's, and keeps the lines whose `cwd` lies inside the workspace.
  - `harness/transcripts.py` reads only tokens and time. S11 needs a new reader of `tool_use` and `tool_result`
    blocks; `adapters/runners/claude.py` already reads `is_error`.
- **A fumble:** a Bash call whose result is an error (`is_error`, "Exit code N"). Within the next three Bash calls of
  the same session, a call to the same program must then succeed with different text. The program is the first word
  after any leading `cd … &&` and `NAME=value` parts.
- **A correction:** a failed and working pair seen in at least `--min-count` sessions. At most ten, ranked by sessions.
- **The block.** `--write` keeps them in cam-docs' AGENTS.md, between `<!-- camarones:corrections:start -->` and
  `<!-- camarones:corrections:end -->`. It sits outside the kit's own block, so `refresh_block` on upgrade keeps it.
  `--remove` takes it out.
- **One line each:** "`mvn -pl orders test` fails here (exit 1); `./mvnw -pl orders-api test` works. Seen in 3
  sessions."
- **Safety:**
  - A command that may hold a secret is dropped: `token`, `password`, `secret`, `Authorization`, `-H`, `-u x:y`,
    `key=`, or a URL with a user.
  - When gitleaks is installed, the block passes its scan before it is written.
  - Home paths become `~`, and commands over 200 characters are dropped. Command output is never quoted.
- **The team decides.** The block reaches others only when someone commits cam-docs. `--write` prints what changed.

## 4. Where the data lives

| What | Where | Shared |
|---|---|---|
| Per-repo results | `cam-docs/.camarones/.cache/insights/<repo>.json` | no (git-ignored) |
| Stamp of each result | inside it: format version, HEAD, window, graph file's size and mtime, tool versions | no |
| The hook's index | `.cache/insights/risk-index.json`: per file, its flags and decisions in force; under 200 KB on a large workspace | no |
| Snapshots | `cam-docs/.camarones/insights/snapshots/<repo>.jsonl`, one line per week, the last 104 | yes |
| Findings' marks | `cam-docs/.camarones/insights/marks/<id>.yaml`, one per marked finding (§3.9) | yes |
| Settings | `workspace.yaml` → `insights:` | yes |
| Pages | `docs/quality/insights/` and their translations | yes |
| Corrections | a managed block of cam-docs' `AGENTS.md`, only after `corrections --write` (§3.11) | yes, once committed |

- **A cached result is reused** while its stamp matches. A run that finds nothing changed rewrites nothing.
- **`insights:` keys,** all optional: `months` (6), `ownership_months` (24), `exclude` (globs), `fix_words`,
  `entrypoints`, and `health` (`auto` or `off`). The amendment adds `aliases` (lists of emails that are one person)
  and `bots` (names or emails).
- **A pull that clashes** on a snapshot file takes the team's side, as for the pages.

## 5. Pages

- **`docs/quality/insights/index.md`, the estate.**
  - A table with one row per repo: indexed commit, commits in the window, hotspots, bug magnets, components with bus
    factor 1, test reach, average health, dead files and cycles.
  - Then the sections "Where to start", "Contracts and dangling calls", "Riskiest seams" and "Compared with a quarter
    ago".
- **`docs/quality/insights/<repo>.md`, one per repo.**
  - "Do these first": at most three open items, the top of fix first, dead code and cycles, each with its id (§3.9).
  - Then one section per measure: hotspots, bug magnets, ownership, code health, dead code, test reach, import cycles,
    entry points and trend.
- **Each slice adds its sections.** A section whose measure has not run says "Not measured yet" and gives the command.
- **No people.** Ownership reads as counts and shares: "3 of 5 components rest on one person". Only `--json` and
  MCP name owners, because git log already shows them.
- **Stable.** No timestamps, a fixed order and fixed number formats. Two people at the same commits write the same
  bytes.
- **Frontmatter:** `type: quality`, `tags: [insights]`, `x-generated: true`, `x-owner: ai`.
- **Rewrites** follow CONVENTIONS.md §7: a page marked `x-owner: human`, or holding any `x-confirmed`, is never
  rewritten whole. The run says so and names the field to remove to let the page refresh.
- **Translations** are written the way `history.write` writes them, for each language in `project.translations`.
- **Kept out of agent retrieval.** Pages tagged `insights` leave the prompt hook's pages, MCP `search_docs` and
  `ask`, and `llms.txt`. Agents get risk from the index instead (§6.3). The portal's search still finds them.
- **Kept out of review.** Being `x-generated`, they skip the skeleton check. `doc_review.review_queue()` leaves out
  pages tagged `insights`; other generated pages keep today's place in the queue.
- **A pull that clashes** on an insights page takes the team's side. The person runs `camaron insights` again.

A repo page, sketched:

```
# Insights: orders-api
> **TL;DR:** 12 of 240 code files are hotspots. 3 of 5 components rest on one person. Start with `applyDiscounts`.

main @ 1a2b3c4d · 60 commits in the 6 months to 2026-11-20 · graph from 2026-11-24, 12 commits behind

## Do these first
1. Code health: break up `applyDiscounts` (CCN 45, 120 lines) — `src/…/PricingStrategy.java:88`
2. Dead code: nothing reaches `src/…/LegacyPriceCheck.java` (20 lines)
3. Import cycle between 2 files — `Order.java` · `Customer.java`

## Hotspots
| File | Commits | Lines changed |
...
```

## 6. Surfaces

### 6.1 CLI

| Command | What | Slice |
|---|---|---|
| `camaron insights [--repo X] [--only <measures>] [--rebuild-graphs] [--json]` | measure, write the cache and the pages, print a summary | S1 |
| `camaron insights risk [<repo:path>…] [--json]` | per-file risk, or the repo's riskiest files | S1 |
| `camaron insights change [--base REF] [--files <repo:path>,…] [--json]` | score a change, with its reasons | S2 |
| `camaron insights impact <repo:path> [--to <repo:path>] [--json]` | blast radius, or the path between two files | S3 |
| `camaron insights findings [--kind cycles\|dead\|health\|dangling\|seams] [--repo X] [--json]` | open findings | S3 |
| `camaron insights findings --since-last` | new, gone and came back since this machine's previous run | S9 |
| `camaron insights mark <id> done\|ack\|false-positive\|snooze [--why "<reason>"] [--days N] [--json]` | change a finding's state | S9 |
| `camaron insights dismiss <id> --why "<reason>"` | short form of `mark <id> false-positive` | S9 |
| `camaron insights prompt <id>\|--all` | the prompt that hands one finding, or the loop, to the person's agent | S9 |
| `camaron why <repo:path> [--json]` | decisions, pages, commits and comments behind a file | S10 |
| `camaron corrections [--days N] [--min-count N] [--write\|--remove] [--json]` | commands agents keep getting wrong | S11 |
| `camaron insights flows <entry\|repo:path> [--json]` | execution flows | S7 |
| `camaron insights events [--json]` | trend events | S8 |

- `repo:path` matches exactly first. It falls back to a case-insensitive match only when the exact one finds nothing.
- The catalog (`interfaces/cli/catalog`) marks every subcommand for the app, so the desktop app can run them with no
  new screen.

### 6.2 MCP

Five tools, in a new package `lib/interfaces/mcp/`, module `insights.py`; both it and `lib/mcp.py` are in the
interfaces layer (`layers.yaml`). `mcp.py` is 510 lines, so it only merges this module's
`TOOLS` and `HANDLERS`.

| Tool | Arguments | Answers |
|---|---|---|
| `code_risk` | `files` or `repo` | per file: hotspot, bug fixes, owner share and name, component bus factor, test reach, health; from S10, `decisions` and `cited_by` |
| `code_change_risk` | `base` or `files` | the score, the level and the reasons |
| `code_impact` | `target`, optional `to` | blast radius, or the dependency path |
| `code_findings` | `repo`, optional `kind` | open findings, every confidence tier; from S9, each with its id and state |
| `code_flows` | `entry` or `file` | flows from an entry point, or through a file |

repowise tools Camarón already answers: `get_context` → `ask` and the prompt hook; `get_architecture` and
`get_conformance` → `architecture` and `camaron arch-verify`; `get_symbol` and `search_codebase` → `repo_graph`;
`get_why` → the ADRs, `camaron why` and `code_risk`'s `decisions`; `get_overview` and `list_repos` → `list_docs`.

- **Marking stays in the CLI.** Agents run `camaron insights mark`, so no MCP tool writes.
- **Budget.** The kit's 16 tools take about 1,320 tokens today (`budget.tokens()` over `mcp.TOOLS`).
  - Each insights tool's schema (its name, description and inputs) stays under 120 tokens. Answers do not count, so
    S10's new fields in `code_risk` do not either. The server's total stays under 2,000.
  - A test over `mcp.TOOLS` fails above either limit. `camaron doctor --context` keeps its own budget and only warns,
    as today.
  - repowise cut its standing cost in Claude Code from about 1,870 to 657 tokens (0.61). A lean schema pays on every
    turn.

### 6.3 Hooks

- **Prompt hook.** `prompt_context` adds a "Risk:" block for the files it already matched (named paths, graph nodes,
  cited sources). It lists at most five, one line each, inside the existing 6,000-character cap. It reads
  `risk-index.json` only. From S10 a line can end in "governed by ADR-0007" (§3.10).
  - `_render` fills the cap in part order and cuts the first part that does not fit. The "Risk:" part goes right
    after the header, before the page excerpts, so a long page cuts its own text first.
- **Pre-edit stop.** When the stop fires on a hotspot or bug magnet, its message adds one line saying so.
- **"Consulted the docs".** `DOCS_TOOLS` matches `mcp__camarones__`. The `code_*` tools must not count, or an agent
  could skip the stop by asking for risk. `retrieval_hooks` excludes them by name.

### 6.4 Setup, the plan and the app

- **Setup** runs `camaron insights` once at the end of the static base, skipping `health` (S5), the slow measure.
  This follows AGENTS.md §1: value with no AI, at install.
- **The plan** gets no new unit. A step for insights can come later, through track C's modules.
- **The app** shows the pages in Docs and runs the commands through the catalog. A Quality figure for insights is a
  later redesign amendment, not this spec.

## 7. Code layout

| Layer | Modules |
|---|---|
| domain | `domain/insights/`: `churn`, `owners`, `components` (`codemap.split` and `is_test` move here; `codemap` re-exports them), `codeowners`, `change_risk`, `graph`, `reach`, `dead_code`, `health_score`, `contracts`, `seams`, `flows`, `events`, `findings` (ids and states, S9), `why` (ordering and reason words, S10); `domain/corrections.py` (S11) |
| ports | `ports/git_history.py` (new), `ports/code_indexer.py` (gains file edges), `ports/complexity.py` (new, S5) |
| adapters | `adapters/git/log.py`, `adapters/complexity.py` (lizard), `adapters/analysis/contracts.py` (the extractors) |
| app | `app/insights.py` (run, cache, stamps), `app/insights_pages.py` (pages, en and es), `app/insights_query.py` (the hook's and MCP's reads), `app/insights_findings.py` (states, since-last, prompts), `app/why.py`, `app/corrections.py` |
| interfaces | `interfaces/cli/commands/insights.py` (also `why` and `corrections`), `interfaces/mcp/insights.py` |
| data | `lib/insights/entrypoints.yaml` |

- Commands and app modules reach adapters through `services`. They never import `history`, `codemap`, `quickarch`,
  `radar`, `schemas` or `inventory`.
- Domain modules import only `core` and `domain`. No module joins an import cycle, and none passes 600 lines.

## 8. Slices

| Slice | Holds | Depends on | Spike | Parity target | Size |
|---|---|---|---|---|---|
| S1 | §3.1, the run, cache, pages, `insights` and `insights risk`, `code_risk`, setup's call | — | no | three real services: repowise's hotspots and bus factors, within the plan's tolerances; sandbox: bug magnets on petclinic-rest | ~10 |
| S2 | §3.2, §6.3, `insights change`, `code_change_risk` | S1 | no | `repowise risk` on 5 sandbox commits: the same riskiest file in 4 of 5 | ~6 |
| S3 | §3.3, `insights impact` and `findings --kind cycles`, `code_impact` | S1 | no | each cycle repowise finds on a real service lies inside one of ours; 5 blast-radius samples | ~7 |
| S4 | §3.4, `code_findings` | S3, S9 | yes | two real services: the test reach, the dead class and the line coverage repowise reports | 1 + 8 |
| S5 | §3.5 | S1 | yes | the two highest CCNs repowise reports, within ± 3; rank agreement on the 20 lowest-health files | 1 + 7 |
| S6 | §3.6 | S3 | yes | the estate's dangling consumers by file and line; the data links from a service to its schema repo; 7 of the top 10 seams | 1 + 10 |
| S7 | §3.7, `insights flows`, `code_flows` | S3, S6 | yes | petclinic's `OwnerRestController` flows against repowise's | 1 + 6 |
| S8 | §3.8, `insights events` | S1–S7 | no | `repowise events` on two sandbox snapshots | ~4 |
| S9 | §3.9: ids, states, `mark`, `dismiss`, `prompt`, `findings --since-last` | S3 | no | none: a fixture whose findings move lines, get renamed, come back and are snoozed | ~5 |
| S10 | §3.10: `camaron why`, the direct ADR lookup, `code_risk`'s `decisions` and `cited_by`, the hook's line | S1 | no | none: the sandbox has no ADRs; a fixture with ADRs citing a file, a folder and a C4 element | ~6 |
| S11 | §3.11: `camaron corrections` and its block | — | no | none: fixture transcripts with fumbles, secrets and a foreign `cwd` | ~5 |

- **Order:** S1, then S2, S3 and S10 side by side, then S9, then S4, S5 and S6, then S7, then S8. S11 depends on
  nothing and can go at any time. Each slice ships alone and leaves main working.
- **Each slice** bumps `VERSIONS["kit"]` once. It updates the README (es), the en and es guides (`using`,
  `internals`), `help_text.py`, and the tutorial when a command is new.
- **S1 also** updates `docs/research/tooling-candidates.md`: row A4 (repowise) and a new row rejecting `knip`, which
  fails check 3 because it needs each repo's `node_modules`.
- **Track B runs in its own worktree,** in parallel with tracks A and C. They touch different code, except
  `help_text.py`, the guides and the kit version, which merge in order.

## 9. Parity with repowise

- **The oracle.** repowise stays installed until S8 matches. It writes `.repowise/` into each repo, so it runs only on a
  copy of the sandbox, never on the sandbox itself or a real project.
- **The reference.** The user's reports of 2026-12-03 are read, never regenerated. That project's graphs sit behind
  HEAD, so S3 to S7 compare on the sandbox first.
- **How a slice passes.** Its plan's last task runs both tools and records the numbers in the plan's ledger. The check
  is manual: CI has no repowise. A miss outside the tolerance is a fix task, or a noted, accepted difference.
- **Retiring repowise** is the user's step, after S8: its MCP entry in `~/.claude.json`, the `.repowise/`
  folders and `repowise-reports/`. Camarón never touches them.

## 10. Backward compatibility

| Old form | New reading |
|---|---|
| a project with no `insights:` key | the defaults of §4 |
| a project with no graph | `risk` works; the graph measures say how to build it |
| `camaron history`, `docs/overview/history.md` | unchanged |
| `codemap.split`, `codemap.is_test` | re-exported from `domain/insights/components` |
| `health.py`'s coverage readers | same totals; they also return files |
| a pre-existing `docs/quality/insights/` page marked `x-owner: human` | never rewritten |

Every new command, key, file and MCP tool is additive.

## 11. Tests (written first)

- **Domain, pure, one module each:** churn with dated commits, renames, the hotspot floors, bug-fix subjects,
  ownership and bus factor, CODEOWNERS rules, the change score, Tarjan, PageRank, blast radius, reach, dead-code
  tiers, the health formula, path normalising and matching, the seam score, flows with cycles, events.
- **Git adapter:** a fixture repo built with dated commits (`tests/test_history.py` has the helpers) holding a non-ASCII
  path, a rename, a merge and a path with spaces.
- **Pages:** the same input writes the same bytes twice; no person's name or email appears; `x-owner: human` is
  kept; the es twin carries `x-translation-of`.
- **Retrieval:** an insights page never enters `prompt_context`, `search_docs`, `ask` or `llms.txt`.
- **Hooks:** the "Risk:" block stays within the cap; `code_*` calls do not count as consulting the docs.
- **CLI and MCP:** the snapshot in `tests/snapshots/cli.json`; each MCP tool's schema and an answer on a fixture.
- **Old projects:** a 4.96 fixture with no `insights:` key and no graph runs `insights` and writes its pages.
- **Architecture:** `tests/test_architecture.py` passes, and the allowlist does not grow.
- **Amendment of 2026-12-15:**
  - Identity: two emails under one two-word name merge; a one-word name does not; `insights.aliases` merges the rest.
    A `[bot]` author adds churn and owns nothing.
  - Dead code: a resources file is never dead; a production file that only tests reach is listed apart.
  - Findings: an id survives a line shift; a rename gives a new id; done then found again reads "came back"; a snooze
    ends on the commit clock; the same commits write the same bytes.
  - `why`: decisions in force first, history last; reason commits first; no author outside `--json`.
  - Corrections: a fumble pair across two sessions is kept, one session is not. A secret-shaped command and a
    transcript whose `cwd` lies outside the workspace are dropped. `--write` twice gives the same file.
  - MCP budget: each insights schema under 120 tokens, the total under 2,000.

## 12. Approaches

| Approach | Trade-off | Chosen |
|---|---|---|
| **A. Rebuild natively over graphify's graph, git log and optional lizard, in slices** | Most work; one tool, offline, licence-clean, reusing the graph Camarón already builds | yes |
| B. Wrap repowise as an optional tool and turn its output into pages | Quick, but AGPL, writes `.repowise/` into repos, duplicates graphify, and keeps the tool the user wants gone | no |
| C. Lean on Sonar and coverage reports only | No new code, but only teams with Sonar get anything, and git risk, contracts and flows stay missing | no |

## 13. Left to the builder

- The code-extension list and the exact texts of pages, CLI tables and MCP answers, within §3 and §5.
- The JSON shape of the cache and the index, within §4.
- How the extractors of §3.6 are split across files, within the 600-line limit.
- The exact tolerances of each parity check, within §8, set in the slice's plan.

## 14. My calls, for the user to check

1. The window ends at each repo's newest commit, not today (§3.1).
2. Churn ranks by recency-weighted commits, not lines (§3.1).
3. Components come from `codemap.split()`, with a C4 roll-up when anchors exist (§3.1).
4. Dead-code pages list high confidence only; dismissals are shared in cam-docs, as marks since the amendment (§3.4,
   §3.9).
5. The health formula of §3.5 is ours, and the page states it.
6. Snapshots are weekly and shared in cam-docs (§3.8).
7. Setup runs insights at install, except code health (§6.4).
8. No app screen and no plan unit in this track (§6.4).
9. Two emails merge on a shared name only when it has two words or more (§3.1).
10. Edges from tests never make production code reachable (§3.4).
11. A finding's id leaves line numbers out, and snoozes run on the commit clock (§3.9).
12. The loop prompt stops after five findings (§3.9).
13. `why` adds no MCP tool; `code_risk` carries its decisions (§3.10).
14. Corrections write only with `--write`, read Claude Code only, and live outside the kit's block (§3.11).
15. MCP: under 120 tokens per insights tool, under 2,000 for the server (§6.2).

## 15. Calls made after the builder check (2026-12-04)

A fresh reader planned from this document and raised ten points. None needed the user; each is settled above.

1. A change's score counts each signal once, and its reason names the files (§3.2).
2. Sonar leaves code health: no per-function figures, and it needs the network (§3.5).
3. File edges use `codemap.DEP_RELATIONS`; import cycles use import edges only (§3.3).
4. A component is a build module, or a first package in a one-module repo (§3.1).
5. Snapshots are weekly and shared, so pages stay the same bytes (§3.8, §4).
6. An import cycle is a strongly connected set; graphify's report is no longer a target (§3.3, §8).
7. `insights change` reads each repo's working tree against a base found per repo (§3.2).
8. A service is a build module, as repowise counted them (§3.3).
9. Insights searches coverage reports wider than `health.py`, whose totals stay the same (§3.4).
10. The review queue leaves out pages tagged `insights`; confirmed pages are never rewritten whole (§5).

## 16. Amendment of 2026-12-15

The user asked what else Camarón can take from repowise. The study read repowise 0.63.0's help for its 60 commands,
the notes of its 80 releases and its reports on the user's project. Nobody read its source. The user chose these
additions:

| Change | Where | Why |
|---|---|---|
| Findings as a worklist: ids, states, prompts, since-last | §3.9, S9 | repowise's report and `mark` (0.62); `dismiss` alone gave no way to say "done" or "later" |
| `camaron why <repo:path>` | §3.10, S10 | repowise's `why` (0.61); `adr_pack` finds ADRs for a change but nothing answers per file |
| Corrections from agents' commands | §3.11, S11 | repowise's `corrections`; the kit already finds transcripts and keeps blocks in AGENTS.md |
| Identity merges and bots | §3.1 | repowise counted one person as three (0.54) |
| Source files only; tests keep nothing alive | §3.4 | repowise flagged config loaded by name, and tests as entry points (0.54) |
| An MCP budget | §6.2 | repowise cut its per-turn cost by two thirds (0.61); five more tools must stay lean |

- A separate spec covers repowise's `doc-drift` idea: `2026-12-15-doc-references-design.md`.
- Still out: model features, output compression (`distill`, `expand`, read hooks), hosted services, runtime evidence,
  AI attribution and `impacted-tests`.

### 16.1 Calls made after the amendment's builder check (2026-12-15)

A fresh reader planned from the amended parts and raised eight points, settled here in nine calls. None needed the user.

1. `done` applies to cycles, dead code, health and dangling calls only. History findings take ack, false-positive or
   snooze (§3.9).
2. "Came back" needs input newer than the mark: the newest commit, or the graph's commit for graph findings (§3.9).
3. Marks live one file per finding, so two people rarely clash; partial runs drop only what they measured (§3.9, §4).
4. `why` finds ADRs directly through `decision_pages()` and `anchors.covers()`, and through C4 elements with
   `decisions_about(fqn)`. That function takes an element, not a file, as the first draft said wrongly (§3.10).
5. Statuses come from `adr_doc.status_of`; "running" was a working-state chip, not a status (§3.10).
6. Owner shares count human lines only (§3.1).
7. The "Risk:" part comes right after the header, so long pages cut their own text first (§6.3).
8. The MCP caps measure schemas, not answers, and a test enforces them (§6.2). Ids appear from S9 on (§3.9).
9. S11 needs a new transcript reader and a scan of `~/.claude/projects/`; the first draft overstated what
   `harness/transcripts.py` reads (§3.11).
